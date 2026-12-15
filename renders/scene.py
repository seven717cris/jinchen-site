"""Models and renders the products. Runs inside Blender; start it with build.py.

blender --background --factory-startup --python renders/scene.py -- OUT SAMPLES WIDTH name...
Writes OUT/<name>.png with a see-through background and OUT/<name>.ok when done.
"""
import math
import sys
import traceback
from pathlib import Path

import bpy
from mathutils import Euler, Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from products import PRODUCTS  # noqa: E402

MM = 0.001
STEEL = WELD = PANEL = CELL = None


# Materials ------------------------------------------------------------------

def galvanized(name, size, tone=0.33, spangle=1.0, dull=0.0):
    """Hot-dip galvanized steel: dull mid-grey zinc with faint crystals.

    size is the length of the whole product in metres: small parts are seen from
    close by, so their crystals show; on large frames they blur into patches.
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    n, link = mat.node_tree.nodes, mat.node_tree.links
    bsdf = n["Principled BSDF"]
    bsdf.inputs["Metallic"].default_value = 0.72
    bsdf.inputs["Specular IOR Level"].default_value = 0.4

    def math_node(kind, a, b):
        node = n.new("ShaderNodeMath")
        node.operation = kind
        for socket, value in zip(node.inputs, (a, b)):
            if isinstance(value, (int, float)):
                socket.default_value = value
            else:
                link.new(value, socket)
        return node.outputs[0]

    def scaled(source, low, high, start=0.0, stop=1.0):
        node = n.new("ShaderNodeMapRange")
        for key, value in (("From Min", start), ("From Max", stop), ("To Min", low), ("To Max", high)):
            node.inputs[key].default_value = value
        link.new(source, node.inputs["Value"])
        return node.outputs["Result"]

    # Every part gets its own piece of the pattern.
    place, info = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeObjectInfo")
    shift = n.new("ShaderNodeVectorMath")
    shift.operation = "ADD"
    link.new(place.outputs["Object"], shift.inputs[0])
    link.new(math_node("MULTIPLY", info.outputs["Random"], 40), shift.inputs[1])
    where = shift.outputs[0]

    crystal = min(0.020, 0.009 + size * 0.005)  # metres across
    bend = n.new("ShaderNodeTexNoise")
    bend.inputs["Scale"].default_value = 1.6 / crystal
    link.new(where, bend.inputs["Vector"])
    mix = n.new("ShaderNodeMix")
    mix.data_type = "VECTOR"
    mix.inputs["Factor"].default_value = crystal * 0.9
    link.new(where, mix.inputs[4])
    link.new(bend.outputs["Color"], mix.inputs[5])
    cells = n.new("ShaderNodeTexVoronoi")
    cells.inputs["Scale"].default_value = 1 / crystal
    link.new(mix.outputs[1], cells.inputs["Vector"])
    crystals = n.new("ShaderNodeSeparateColor")
    link.new(cells.outputs["Color"], crystals.inputs[0])
    clouds = n.new("ShaderNodeTexNoise")
    clouds.inputs["Scale"].default_value = 9 / max(size, 0.6)
    clouds.inputs["Detail"].default_value = 5
    link.new(where, clouds.inputs["Vector"])
    fine = n.new("ShaderNodeTexNoise")
    fine.inputs["Scale"].default_value = 260
    link.new(where, fine.inputs["Vector"])

    s = 0.027 * spangle
    value = math_node("ADD", scaled(crystals.outputs[0], -s, s), scaled(clouds.outputs["Fac"], tone - 0.045, tone + 0.045, 0.3, 0.7))
    value = math_node("ADD", value, scaled(info.outputs["Random"], -0.015, 0.015))
    colour = n.new("ShaderNodeCombineColor")
    link.new(math_node("MULTIPLY", value, 0.975), colour.inputs[0])
    link.new(value, colour.inputs[1])
    link.new(math_node("MULTIPLY", value, 1.02), colour.inputs[2])
    link.new(colour.outputs[0], bsdf.inputs["Base Color"])
    rough = math_node("ADD", scaled(crystals.outputs[1], -0.07 * spangle, 0.07 * spangle), scaled(clouds.outputs["Fac"], 0.42 + dull, 0.58 + dull, 0.3, 0.7))
    link.new(rough, bsdf.inputs["Roughness"])
    bump = n.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.12
    bump.inputs["Distance"].default_value = 0.0004
    link.new(fine.outputs["Fac"], bump.inputs["Height"])
    link.new(bump.outputs[0], bsdf.inputs["Normal"])
    return mat


def plain(name, colour, roughness, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*colour, 1)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


# Shapes (all lengths in mm) -------------------------------------------------

def rect(w, h, r=0.0, steps=6):
    """Outline of a w × h rectangle around 0,0 with corner radius r."""
    if r <= 0:
        return [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    out = []
    for cx, cy, start in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)):
        for i in range(steps + 1):
            a = math.radians(start + 90 * i / steps)
            out.append((cx * (w / 2 - r) + r * math.cos(a), cy * (h / 2 - r) + r * math.sin(a)))
    return out


def circle(x, y, d, steps=64):
    return [
        (x + d / 2 * math.cos(2 * math.pi * i / steps), y + d / 2 * math.sin(2 * math.pi * i / steps))
        for i in range(steps)
    ]


def extrude(outline, depth, matrix, holes=(), bevel=0.8, material=None, smooth=35):
    """Pushes a flat outline from z = 0 to z = depth, then places it. Edges are broken by `bevel`."""
    curve = bpy.data.curves.new("shape", "CURVE")
    curve.dimensions = "2D"
    curve.fill_mode = "BOTH"
    curve.extrude = (depth / 2 - bevel) * MM
    curve.bevel_depth = bevel * MM
    curve.bevel_resolution = 1
    curve.offset = -bevel * MM
    for loop in (outline, *holes):
        spline = curve.splines.new("POLY")
        spline.points.add(len(loop) - 1)
        for point, (x, y) in zip(spline.points, loop):
            point.co = (x * MM, y * MM, 0, 1)
        spline.use_cyclic_u = True
    temp = bpy.data.objects.new("shape", curve)
    bpy.context.collection.objects.link(temp)
    mesh = bpy.data.meshes.new_from_object(temp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(temp)
    mesh.transform(Matrix.Translation((0, 0, depth / 2 * MM)))
    return add_mesh(mesh, matrix, material or STEEL, smooth)


def add_mesh(mesh, matrix, material, smooth=35):
    mesh.materials.clear()
    mesh.materials.append(material)
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.set_sharp_from_angle(angle=math.radians(smooth))
    obj = bpy.data.objects.new("part", mesh)
    bpy.context.collection.objects.link(obj)
    obj.matrix_world = matrix
    return obj


def at(x=0.0, y=0.0, z=0.0, rx=0.0, ry=0.0, rz=0.0):
    turn = Euler([math.radians(a) for a in (rx, ry, rz)]).to_matrix().to_4x4()
    return Matrix.Translation((x * MM, y * MM, z * MM)) @ turn


def along(start, end, up=(0, 0, 1)):
    """Places a shape so that its z runs from start to end and its y points to `up`."""
    a, b = Vector(start), Vector(end)
    z = (b - a).normalized()
    x = Vector(up).cross(z).normalized()
    y = z.cross(x)
    turn = Matrix((x, y, z)).transposed().to_4x4()
    return Matrix.Translation(a * MM) @ turn


def tube(start, end, w, h, t, up=(0, 0, 1)):
    """Rectangular hollow section; h is measured towards `up`."""
    length = (Vector(end) - Vector(start)).length
    return extrude(rect(w, h, t * 1.8), length, along(start, end, up), [rect(w - 2 * t, h - 2 * t, t * 0.8)])


def plate(w, h, t, matrix, holes=(), r=6):
    return extrude(rect(w, h, r), t, matrix, [circle(*hole) for hole in holes], bevel=1)


def lathe(profile, matrix, steps=56, material=None, smooth=35):
    """Turns a (radius, z) outline around z."""
    verts, faces = [], []
    for r, z in profile:
        for i in range(steps):
            a = 2 * math.pi * i / steps
            verts.append((r * math.cos(a) * MM, r * math.sin(a) * MM, z * MM))
    for k in range(len(profile) - 1):
        for i in range(steps):
            j = (i + 1) % steps
            faces.append((k * steps + i, k * steps + j, (k + 1) * steps + j, (k + 1) * steps + i))
    faces.append(tuple(reversed(range(steps))))
    faces.append(tuple((len(profile) - 1) * steps + i for i in range(steps)))
    mesh = bpy.data.meshes.new("turned")
    mesh.from_pydata(verts, [], faces)
    return add_mesh(mesh, matrix, material or STEEL, smooth)


def weld(points, size=6, closed=False):
    """A fillet weld along a line of points: a bead with the ripples of a welding run."""
    points = [Vector(p) for p in points]
    if closed:
        points.append(points[0])
    ring = 10
    for a, b in zip(points, points[1:]):
        length = (b - a).length
        if length < 1:
            continue
        step = size * 0.22
        count = max(2, int(length / step))
        verts, faces = [], []
        for k in range(count + 1):
            s = k / count * length
            ripple = 1 + 0.05 * abs(math.sin(math.pi * s / (size * 0.7)))
            r = size * 0.62 * ripple
            for i in range(ring):
                t = 2 * math.pi * i / ring
                verts.append((r * math.cos(t) * MM, r * math.sin(t) * MM, s * MM))
        for k in range(count):
            for i in range(ring):
                j = (i + 1) % ring
                faces.append((k * ring + i, k * ring + j, (k + 1) * ring + j, (k + 1) * ring + i))
        faces.append(tuple(reversed(range(ring))))
        faces.append(tuple(count * ring + i for i in range(ring)))
        mesh = bpy.data.meshes.new("weld")
        mesh.from_pydata(verts, [], faces)
        up = (0, 0, 1) if abs((b - a).normalized().z) < 0.9 else (1, 0, 0)
        add_mesh(mesh, along(a, b, up), WELD, 60)


def weld_box(x, y, z, w, h, size=6):
    """Weld around a w × h tube standing at x, y on height z."""
    weld([(x - w / 2, y - h / 2, z), (x + w / 2, y - h / 2, z), (x + w / 2, y + h / 2, z), (x - w / 2, y + h / 2, z)], size, True)


def nut(x, y, z, d, up=True):
    """Hexagon nut with a washer, on (up) or under a plate face at height z."""
    flat, high, washer = d * 1.55, d * 0.82, d * 0.14
    six = [(flat / math.sqrt(3) * math.cos(math.radians(60 * i)), flat / math.sqrt(3) * math.sin(math.radians(60 * i))) for i in range(6)]
    turn = (x * 7 + y * 3) % 60
    base = z if up else z - washer
    extrude(circle(0, 0, d * 1.95), washer, at(x, y, base), [circle(0, 0, d)], bevel=0.5)
    extrude(six, high, at(x, y, z + washer if up else z - washer - high, rz=turn), [circle(0, 0, d * 0.9)], bevel=1.6)


def bolt(x, y, z, length, d, thread, pitch):
    """Round bar with threads at both ends."""
    r, root = d / 2, d / 2 - pitch * 0.55
    profile = [(root - 1.5, 0)]

    def threads(start, end):
        s = start
        while s < end:
            profile.extend([(root, s), (r, s + pitch * 0.42), (r, s + pitch * 0.58)])
            s += pitch
        profile.append((root, s))

    threads(2, thread)
    profile.extend([(r, thread + 6), (r, length - thread - 6)])
    threads(length - thread, length - 4)
    profile.append((root - 1.5, length))
    lathe(profile, at(x, y, z), 48, smooth=25)


def gusset(corner, along_dir, w, h, t):
    """Triangular plate standing in a corner: w along `along_dir` (degrees), h upwards."""
    x, y, z = corner
    outline = [(0, 0), (w, 0), (w, t * 1.2), (t * 1.6, h), (0, h)]
    # Outline x goes outwards, outline y goes up; the thickness is centred.
    turn = Matrix.Rotation(math.radians(along_dir), 4, "Z") @ Matrix.Rotation(math.radians(90), 4, "X")
    centre = Matrix.Translation((0, 0, -t / 2 * MM))
    extrude(outline, t, Matrix.Translation((x * MM, y * MM, z * MM)) @ turn @ centre)
    out = Vector((math.cos(math.radians(along_dir)), math.sin(math.radians(along_dir)), 0))
    side = Vector((-out.y, out.x, 0)) * t / 2
    foot = Vector(corner)
    for s in (side, -side):
        weld([foot + s + out * 2, foot + s + out * (w - 2)], 5)
        weld([foot + s + Vector((0, 0, 2)), foot + s + Vector((0, 0, h - 2))], 5)


def foot_plate(x, y, size, tube_w, tube_h, holes=18):
    w, h, t = size
    inset = 32
    spots = [(sx * (w / 2 - inset), sy * (h / 2 - inset), holes) for sx in (-1, 1) for sy in (-1, 1)]
    plate(w, h, t, at(x, y, 0), spots)
    weld_box(x, y, t, tube_w, tube_h)


# Products -------------------------------------------------------------------

def solar_ground_mount(p):
    tan = math.tan(math.radians(p["tilt_degrees"]))
    depth, post, rafter = p["depth"], p["post"], p["rafter"]
    front, plate_t = p["front_post_height"], p["base_plate"][2]
    y_front, y_back = -depth / 2, depth / 2
    over = 420
    surface = lambda y: front + (y - y_front) * tan  # underside of the rafter
    cos = math.cos(math.radians(p["tilt_degrees"]))
    half = rafter[0] / 2 / cos
    span = (p["frames"] - 1) * p["frame_spacing"]
    normal = Vector((0, -math.sin(math.radians(p["tilt_degrees"])), cos))
    for i in range(p["frames"]):
        x = -span / 2 + i * p["frame_spacing"]
        for y in (y_front, y_back):
            foot_plate(x, y, p["base_plate"], post[0], post[1])
            top = surface(y) + 6
            tube((x, y, plate_t), (x, y, top), *post, up=(0, 1, 0))
            # Cleat plates that hold the rafter on the post.
            for side in (-1, 1):
                extrude(rect(130, 190, 8), 8, at(x + side * (post[0] / 2) - (8 if side < 0 else 0), y, top - 15, rx=90, rz=90),
                        [circle(dx, 55, 18, 24) for dx in (-35, 35)] + [circle(dx, -55, 18, 24) for dx in (-35, 35)])
        a, b = y_front - over, y_back + over
        tube((x, a, surface(a) + half), (x, b, surface(b) + half), rafter[1], rafter[0], rafter[2], up=(0, 0, 1))
        # Brace from the foot of the back post to the rafter.
        yb = y_back - post[1] / 2 - 4
        ym = y_front + depth * 0.38
        tube((x, yb, 420), (x, ym, surface(ym) - 2), p["brace"][0], p["brace"][1], p["brace"][2], up=(0, 1, 0.6))
        weld([(x - 30, yb + 3, 380), (x + 30, yb + 3, 380)], 5)
    # Purlins: lipped channels lying on the rafters.
    ph, pw, lip, t = p["purlin"]
    c = [(0, 0), (pw, 0), (pw, lip), (pw - t, lip), (pw - t, t), (t, t), (t, ph - t), (pw - t, ph - t), (pw - t, ph - lip), (pw, ph - lip), (pw, ph), (0, ph)]
    c = [(px - pw / 2, py) for px, py in c]
    x0, x1 = -span / 2 - 550, span / 2 + 550
    lowest, highest = y_front - over + 130, y_back + over - 130
    for k in range(p["purlins"]):
        y = lowest + (highest - lowest) * k / (p["purlins"] - 1)
        base = Vector((0, y, surface(y) + half)) + normal * (rafter[0] / 2)
        extrude(c, x1 - x0, along((x0, base.y, base.z), (x1, base.y, base.z), normal), bevel=0.6)
        for i in range(p["frames"]):
            x = -span / 2 + i * p["frame_spacing"]
            angle_cleat(x, base, normal, pw)
    # Panels on one side only, so the steel stays in view.
    w, h, thick = p["panel"]
    slope = Vector((0, cos, math.sin(math.radians(p["tilt_degrees"]))))
    middle = (lowest + highest) / 2
    centre = Vector((0, middle, surface(middle) + half)) + normal * (rafter[0] / 2 + ph + 2)
    for i in range(p["panel_columns"]):
        x = x0 + 60 + w / 2 + i * (w + 20)
        for row in (-0.5, 0.5):
            c0 = Vector((x, 0, 0)) + centre + slope * row * (h * 0.92 + 20)
            solar_panel(c0, slope, normal, w, h * 0.92, thick)


def angle_cleat(x, base, normal, pw):
    """Small plate that bolts a purlin to the rafter below it."""
    spot = Vector((x, base.y, base.z))
    down = along(spot + Vector((-45, 0, 0)), spot + Vector((45, 0, 0)), normal)
    extrude([(-pw / 2 - 8, 0), (-pw / 2 - 1, 0), (-pw / 2 - 1, 80), (-pw / 2 - 8, 80)], 90, down, bevel=0.6)


def solar_panel(centre, slope, normal, w, h, t):
    x = Vector((1, 0, 0))
    turn = Matrix((x, slope, normal)).transposed().to_4x4()
    place = Matrix.Translation(centre * MM) @ turn
    extrude(rect(w, h), t, place, [rect(w - 24, h - 24)], bevel=0.8, material=FRAME)
    extrude(rect(w - 24, h - 24), t - 8, place @ Matrix.Translation((0, 0, 4 * MM)), bevel=0.2, material=PANEL)
    columns, rows = 6, 10
    cw, ch = (w - 50) / columns, (h - 50) / rows
    for i in range(columns):
        for j in range(rows):
            cx, cy = -w / 2 + 25 + cw * (i + 0.5), -h / 2 + 25 + ch * (j + 0.5)
            extrude(rect(cw - 5, ch - 5, 8, 2), 0.8, place @ at(cx, cy, t - 4), bevel=0.1, material=CELL)


def pipe_supports(p):
    col, beam = p["column"], p["beam"]
    top, half = p["beam_top"], p["width"] / 2
    plate_t = p["base_plate"][2]
    for y, kind in ((-p["frame_spacing"] / 2, "h"), (p["frame_spacing"] / 2, "portal")):
        if kind == "h":
            height = top + p["h_column_above_beam"]
            for s in (-1, 1):
                tube((s * half, y, plate_t), (s * half, y, height), *col, up=(0, 1, 0))
                plate(col[0] + 6, col[1] + 6, 6, at(s * half, y, height))
            inner = half - col[0] / 2
            tube((-inner, y, top - beam[1] / 2), (inner, y, top - beam[1] / 2), *beam)
            for s in (-1, 1):
                x = s * inner
                weld([(x, y - beam[0] / 2, top - beam[1]), (x, y + beam[0] / 2, top - beam[1]),
                      (x, y + beam[0] / 2, top), (x, y - beam[0] / 2, top)], 6, True)
        else:
            for s in (-1, 1):
                tube((s * half, y, plate_t), (s * half, y, top - beam[1]), *col, up=(0, 1, 0))
                weld_box(s * half, y, top - beam[1], col[0], col[1])
            end = half + col[0] / 2 + 90
            tube((-end, y, top - beam[1] / 2), (end, y, top - beam[1] / 2), *beam)
            for s in (-1, 1):
                plate(beam[0] + 6, beam[1] + 6, 6, at(s * end - (6 if s < 0 else 0), y, top - beam[1] / 2, ry=90))
        # Corner plates under the beam.
        g = p["gusset"]
        for s in (-1, 1):
            corner = (s * (half - col[0] / 2), y, top - beam[1])
            knee(corner, -s, g)
        for s in (-1, 1):
            foot_plate(s * half, y, p["base_plate"], col[0], col[1])
            for a in (90, -90):
                gusset((s * half, y + (col[1] / 2 if a > 0 else -col[1] / 2), plate_t), a, 60, 90, 8)
    # Pipes with saddles and U-bolts.
    reach = p["frame_spacing"] / 2 + p["pipe_overhang"]
    for x, d in p["pipes"]:
        z = top + 10 + d / 2
        extrude(circle(0, 0, d, 96), reach * 2, along((x, -reach, z), (x, reach, z)), [circle(0, 0, d - 14, 96)], bevel=1, material=PIPE)
        for y in (-p["frame_spacing"] / 2, p["frame_spacing"] / 2):
            plate(d * 0.9, 80, 10, at(x, y, top), r=3)
            u_bolt(x, y, z, d, top - beam[1])


def knee(corner, direction, g):
    """Triangular plate in the corner under a beam."""
    x, y, z = corner
    w, h, t = g
    outline = [(0, 0), (w, 0), (w, -14), (14, -h), (0, -h)]
    if direction < 0:
        outline = [(-a, b) for a, b in outline][::-1]
    extrude(outline, t, at(x, y + t / 2, z, rx=90))
    for s in (-1, 1):
        weld([(x + direction * 3, y + s * t / 2, z), (x + direction * (w - 3), y + s * t / 2, z)], 5)
        weld([(x, y + s * t / 2, z - 3), (x, y + s * t / 2, z - h + 3)], 5)


def u_bolt(x, y, z, d, under):
    r, bar = d / 2 + 8, 14
    curve = bpy.data.curves.new("ubolt", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = bar / 2 * MM
    curve.bevel_resolution = 5
    points = [(-r, under - 45 - z)] + [(r * math.cos(math.pi - math.pi * i / 32), r * math.sin(math.pi * i / 32)) for i in range(33)] + [(r, under - 45 - z)]
    spline = curve.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for point, (px, pz) in zip(spline.points, points):
        point.co = ((x + px) * MM, y * MM, (z + pz) * MM, 1)
    spline.use_smooth = True
    curve.use_fill_caps = True
    curve.materials.append(STEEL)
    obj = bpy.data.objects.new("ubolt", curve)
    bpy.context.collection.objects.link(obj)
    for s in (-1, 1):
        nut(x + s * r, y, under, bar, up=False)


def rooftop_support(p):
    length, width, leg = p["length"], p["width"], p["leg_height"]
    w, h, t = p["tube"]
    base = p["base_plate"]
    z = leg + h / 2
    for s in (-1, 1):
        y = s * (width / 2 - w / 2)
        tube((-length / 2, y, z), (length / 2, y, z), w, h, t)
        x = s * (length / 2 - w / 2)
        inner = width / 2 - w
        # The end tubes stand between the long ones, set back to leave room for a cap.
        tube((x - s * 8, -inner, z), (x - s * 8, inner, z), w, h, t)
        for e in (-1, 1):
            plate(w + 4, h + 4, 5, at(e * length / 2 - (5 if e < 0 else 0), y, z, ry=90))
            yy = e * inner
            xx = x - s * 8
            weld([(xx - w / 2, yy, leg + h), (xx + w / 2, yy, leg + h)], 6)
            for q in (-1, 1):
                weld([(xx + q * w / 2, yy, leg + 4), (xx + q * w / 2, yy, leg + h - 4)], 6)
    # Two cross members at the height of the frame: the middle stays open.
    cw, ch, ct = p["cross_member"]
    for x in (-length / 6, length / 6):
        inner = width / 2 - w
        zc = leg + h - ch / 2
        tube((x, -inner, zc), (x, inner, zc), cw, ch, ct)
        for e in (-1, 1):
            weld([(x - cw / 2, e * inner, leg + h), (x + cw / 2, e * inner, leg + h)], 6)
            for q in (-1, 1):
                weld([(x + q * cw / 2, e * inner, leg + h - ch), (x + q * cw / 2, e * inner, leg + h)], 6)
    g = p["gusset"]
    for x in (-length / 2 + w / 2 + 60, 0, length / 2 - w / 2 - 60):
        for s in (-1, 1):
            y = s * (width / 2 - w / 2)
            foot_plate(x, y, base, w, w)
            tube((x, y, base[2]), (x, y, leg), w, w, t, up=(0, 1, 0))
            weld_box(x, y, leg, w, w)
            for q in (-1, 1):
                if q * x <= 0 or abs(x) < 1:  # at the ends only on the inner side
                    knee((x + q * w / 2, y, leg), q, g)
    # Drilled plates that the equipment is bolted to.
    mw, mh, mt = p["mounting_plate"]
    for x in (-length / 2 + 330, length / 2 - 330):
        for s in (-1, 1):
            y = s * (width / 2 - w / 2)
            plate(mw, mh - 6, mt, at(x, y, leg + h), [(-45, 0, 18), (45, 0, 18)], r=4)
            for e in (-1, 1):
                weld([(x + e * mw / 2, y - 38, leg + h), (x + e * mw / 2, y + 38, leg + h)], 5)


def anchor_cage(p):
    d, length, n = p["bolt_diameter"], p["bolt_length"], p["bolts"]
    t, r = p["ring_thickness"], p["bolt_circle"] / 2
    low, high = 75, length - 130
    spots = [(r * math.cos(2 * math.pi * (i + 0.5) / n), r * math.sin(2 * math.pi * (i + 0.5) / n)) for i in range(n)]
    for z in (low, high):
        extrude(circle(0, 0, p["ring_outer"], 160), t, at(0, 0, z),
                [circle(0, 0, p["ring_inner"], 140)] + [circle(x, y, d + 3, 40) for x, y in spots], bevel=1)
    for x, y in spots:
        bolt(x, y, 0, length, d, p["thread_length"], p["thread_pitch"])
        for z in (low, high):
            nut(x, y, z + t, d)
            nut(x, y, z, d, up=False)
    bar = p["tie_bar"]
    for share in p["tie_rings"]:
        z = low + (high - low) * share
        ring = r - d / 2 - bar / 2 + 1
        bpy.ops.mesh.primitive_torus_add(major_radius=ring * MM, minor_radius=bar / 2 * MM, major_segments=160, minor_segments=16, location=(0, 0, z * MM))
        obj = bpy.context.object
        obj.data.materials.append(STEEL)
        obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
        for x, y in spots:
            k = ring / r
            for s in (-1, 1):
                a = Vector((x * k * 1.02, y * k * 1.02, z + s * bar * 0.45))
                tangent = Vector((-y, x, 0)).normalized() * 10
                weld([a - tangent, a + tangent], 5)


def base_plate(p):
    w, h, t = p["plate"]
    spot, hole = p["holes"]
    plate(w, h, t, at(0, 0, 0), [(sx * spot, sy * spot, hole) for sx in (-1, 1) for sy in (-1, 1)], r=8)
    ch, cb, web, flange, root = p["column"]
    # H-section: the flanges face ±y.
    half, inner = ch / 2, ch / 2 - flange
    quarter = [(web / 2 + root * (1 - math.cos(a)), inner - root * (1 - math.sin(a))) for a in [math.radians(90 * i / 6) for i in range(7)]]
    right = [(cb / 2, half), (cb / 2, inner)] + [(x, y) for x, y in quarter[::-1]]
    right += [(x, -y) for x, y in right[::-1]]
    outline = right + [(-x, -y) for x, y in right]
    extrude(outline[::-1], p["column_height"], at(0, 0, t), bevel=0.8)
    for s in (-1, 1):
        weld([(-cb / 2, s * half, t), (cb / 2, s * half, t)], 9)
        weld([(-cb / 2, s * inner, t), (-web / 2 - 4, s * inner, t)], 8)
        weld([(cb / 2, s * inner, t), (web / 2 + 4, s * inner, t)], 8)
        weld([(s * web / 2, -inner, t), (s * web / 2, inner, t)], 8)
        for e in (-1, 1):
            weld([(e * cb / 2, s * inner, t), (e * cb / 2, s * half, t)], 8)
    sh, st, off = p["stiffener_height"], p["stiffener_thickness"], p["flange_stiffener_offset"]
    for s in (-1, 1):
        for x in (-off, off):
            gusset((x, s * half, t), 90 * s, h / 2 - half - 12, sh, st)
        gusset((s * web / 2, 0, t), 0 if s > 0 else 180, w / 2 - web / 2 - 12, sh, st)


BUILD = {
    "solar-ground-mount": solar_ground_mount,
    "pipe-supports-racks": pipe_supports,
    "rooftop-equipment-supports": rooftop_support,
    "anchor-bolt-cages": anchor_cage,
    "base-embedded-plates": base_plate,
}


# Studio ---------------------------------------------------------------------

def softbox(name, direction, distance, size, power, centre, tint=(1, 1, 1)):
    light = bpy.data.lights.new(name, "AREA")
    light.shape = "RECTANGLE"
    light.size, light.size_y = size
    light.energy = power
    light.color = tint
    obj = bpy.data.objects.new(name, light)
    bpy.context.collection.objects.link(obj)
    place = Vector(direction).normalized() * distance
    obj.location = centre + place
    obj.rotation_euler = (-place).to_track_quat("-Z", "Y").to_euler()


def studio(view, width, samples):
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    corners = [o.matrix_world @ Vector(c) for o in scene.objects for c in o.bound_box]
    low = Vector([min(c[i] for c in corners) for i in range(3)])
    high = Vector([max(c[i] for c in corners) for i in range(3)])
    centre, r = (low + high) / 2, (high - low).length / 2

    # A floor that only takes the shadow; build.py puts the grey behind it.
    bpy.ops.mesh.primitive_plane_add(size=r * 30, location=(centre.x, centre.y, 0))
    floor = bpy.context.object
    floor.is_shadow_catcher = True

    world = bpy.data.worlds.new("studio")
    scene.world = world
    world.use_nodes = True
    n, link = world.node_tree.nodes, world.node_tree.links
    back = n["Background"]
    place = n.new("ShaderNodeTexCoord")
    split = n.new("ShaderNodeSeparateXYZ")
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.42, (0.10, 0.102, 0.105, 1)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.85, (0.46, 0.47, 0.48, 1)
    half = n.new("ShaderNodeMapRange")
    half.inputs["From Min"].default_value = -1
    link.new(place.outputs["Generated"], split.inputs[0])
    link.new(split.outputs["Z"], half.inputs["Value"])
    link.new(half.outputs["Result"], ramp.inputs[0])
    link.new(ramp.outputs[0], back.inputs["Color"])
    back.inputs["Strength"].default_value = 0.55

    azimuth, elevation = math.radians(view["azimuth"]), math.radians(view["elevation"])
    look = Vector((math.cos(azimuth) * math.cos(elevation), math.sin(azimuth) * math.cos(elevation), math.sin(elevation)))
    right = Vector((0, 0, 1)).cross(look).normalized()
    up = Vector((0, 0, 1))
    k = r * r
    softbox("key", look * 0.5 - right * 1.0 + up * 1.1, r * 3.2, (r * 2.4, r * 2.4), 150 * k, centre, (1, 0.985, 0.965))
    softbox("fill", look * 0.7 + right * 1.2 + up * 0.35, r * 3.6, (r * 3, r * 2.4), 30 * k, centre, (0.96, 0.98, 1))
    softbox("rim", -look + right * 0.7 + up * 1.0, r * 3.2, (r * 2.4, r * 1.2), 80 * k, centre)

    camera = bpy.data.cameras.new("camera")
    camera.lens = view["lens"]
    obj = bpy.data.objects.new("camera", camera)
    scene.collection.objects.link(obj)
    scene.camera = obj
    obj.location = centre + look * r * 6
    obj.rotation_euler = look.to_track_quat("Z", "Y").to_euler()
    camera.clip_end = r * 100
    scene.render.resolution_x, scene.render.resolution_y = width, round(width * 5 / 8)
    scene.render.resolution_percentage = 100
    bpy.context.view_layer.update()
    # Fit the real points, not the box around them, and leave a margin.
    points = []
    graph = bpy.context.evaluated_depsgraph_get()
    for o in scene.objects:
        if o.type in {"MESH", "CURVE"} and o is not floor:
            points += [o.matrix_world @ Vector(c) for c in o.bound_box]
    middle = sum(points, Vector()) / len(points)
    margin = 1.13
    flat = [c for q in points for c in (middle + (q - middle) * margin)]
    obj.location, _ = obj.camera_fit_coords(graph, flat)

    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
        except TypeError:
            continue
        if any(d.type == kind for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == kind
            scene.cycles.device = "GPU"
            break
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.seed = 1
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "AgX"
    for look_name in ("AgX - Medium High Contrast", "Medium High Contrast"):
        try:
            scene.view_settings.look = look_name
            break
        except TypeError:
            continue
    scene.view_settings.exposure = 0.0
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "16"


def main():
    global STEEL, WELD, PANEL, CELL, FRAME, PIPE
    out, samples, width, *names = sys.argv[sys.argv.index("--") + 1:]
    for name in names:
        product = PRODUCTS[name]
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.preferences.addon_enable(module="cycles")
        size = product["size"]
        STEEL = galvanized("zinc", size)
        WELD = galvanized("zinc on welds", size, 0.30, 0.4)
        PIPE = galvanized("pipe", size, 0.22, 0.4, 0.12)
        FRAME = plain("panel frame", (0.42, 0.44, 0.46), 0.4, 0.9)
        PANEL = plain("panel", (0.16, 0.17, 0.18), 0.35)
        CELL = plain("cell", (0.016, 0.020, 0.026), 0.30)
        BUILD[name](product["parameters"])
        studio(product["view"], int(width), int(samples))
        bpy.context.scene.render.filepath = str(Path(out) / f"{name}.png")
        bpy.ops.render.render(write_still=True)
        (Path(out) / f"{name}.ok").write_text(bpy.app.version_string)


try:
    main()
except Exception:
    # The Store version of Blender hides its console, so leave the error in a file.
    (Path(sys.argv[sys.argv.index("--") + 1]) / "error.txt").write_text(traceback.format_exc(), encoding="utf-8")
    sys.exit(1)
