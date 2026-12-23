"""Models and renders the products. Runs inside Blender; start it with build.py.

blender --background --factory-startup --python renders/scene.py -- OUT SAMPLES WIDTH HDRI_FOLDER name...
Writes OUT/<name>.png and OUT/<name>.ok when done. A product with a "scene" stands
in a real place (its HDRI is the background); the others get a see-through
background that build.py fills with gray.
"""
import json
import math
import random
import sys
import traceback
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from products import HDRIS, PRODUCTS  # noqa: E402

MM = 0.001
STEEL = WELD = PANEL = CELL = FRAME = PIPE = None
FEET = []  # foot plates of the product: centre, size, thickness and holes (mm)
CONTACTS = []  # points where the product meets its base, for the close-ups (mm)
RNG = random.Random(7)  # the same picture on every run
HALL = "empty_warehouse_01_2k.hdr"  # studio light for products without a scene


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

    # Spangle is strong in some places and faint in others.
    patches = n.new("ShaderNodeTexNoise")
    patches.inputs["Scale"].default_value = 3.5 / max(size, 0.5)
    link.new(where, patches.inputs["Vector"])
    strength = scaled(patches.outputs["Fac"], 0.25, 1.35, 0.35, 0.65)
    s = 0.03 * spangle
    spangle_value = math_node("MULTIPLY", scaled(crystals.outputs[0], -s, s), strength)
    # Runs where the zinc drained off the part: thin streaks that follow gravity.
    stretch = n.new("ShaderNodeMapping")
    stretch.inputs["Scale"].default_value = (90 / max(size, 0.5), 90 / max(size, 0.5), 4 / max(size, 0.5))
    link.new(where, stretch.inputs["Vector"])
    runs = n.new("ShaderNodeTexNoise")
    runs.inputs["Scale"].default_value = 1.0
    runs.inputs["Detail"].default_value = 2
    link.new(stretch.outputs[0], runs.inputs["Vector"])
    drip = n.new("ShaderNodeMapRange")
    drip.inputs["From Min"].default_value, drip.inputs["From Max"].default_value = 0.66, 0.74
    link.new(runs.outputs["Fac"], drip.inputs["Value"])
    drips = drip.outputs["Result"]
    # A few dull gray patches, as galvanized steel ages unevenly.
    dull_noise = n.new("ShaderNodeTexNoise")
    dull_noise.inputs["Scale"].default_value = 5 / max(size, 0.5)
    dull_noise.inputs["Detail"].default_value = 3
    link.new(where, dull_noise.inputs["Vector"])
    matte = n.new("ShaderNodeMapRange")
    matte.inputs["From Min"].default_value, matte.inputs["From Max"].default_value = 0.58, 0.72
    link.new(dull_noise.outputs["Fac"], matte.inputs["Value"])
    mattes = matte.outputs["Result"]

    value = math_node("ADD", spangle_value, scaled(clouds.outputs["Fac"], tone - 0.045, tone + 0.045, 0.3, 0.7))
    value = math_node("ADD", value, math_node("MULTIPLY", drips, 0.03))
    value = math_node("ADD", value, math_node("MULTIPLY", mattes, -0.035))
    value = math_node("ADD", value, scaled(info.outputs["Random"], -0.015, 0.015))
    colour = n.new("ShaderNodeCombineColor")
    link.new(math_node("MULTIPLY", value, 0.975), colour.inputs[0])
    link.new(value, colour.inputs[1])
    link.new(math_node("MULTIPLY", value, 1.02), colour.inputs[2])
    link.new(colour.outputs[0], bsdf.inputs["Base Color"])
    rough = math_node("ADD", math_node("MULTIPLY", scaled(crystals.outputs[1], -0.07 * spangle, 0.07 * spangle), strength), scaled(clouds.outputs["Fac"], 0.40 + dull, 0.56 + dull, 0.3, 0.7))
    rough = math_node("ADD", rough, math_node("MULTIPLY", drips, -0.10))
    rough = math_node("ADD", rough, math_node("MULTIPLY", mattes, 0.14))
    link.new(rough, bsdf.inputs["Roughness"])
    bump = n.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.12
    bump.inputs["Distance"].default_value = 0.0004
    link.new(math_node("ADD", fine.outputs["Fac"], math_node("MULTIPLY", drips, 0.6)), bump.inputs["Height"])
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


def extrude(outline, depth, matrix, holes=(), bevel=1.5, material=None, smooth=35):
    """Pushes a flat outline from z = 0 to z = depth, then places it. Edges are broken by `bevel`."""
    curve = bpy.data.curves.new("shape", "CURVE")
    curve.dimensions = "2D"
    curve.fill_mode = "BOTH"
    curve.extrude = (depth / 2 - bevel) * MM
    curve.bevel_depth = bevel * MM
    curve.bevel_depth = min(bevel, depth / 2.2) * MM
    curve.extrude = max(depth / 2 - min(bevel, depth / 2.2), 0) * MM
    curve.offset = -min(bevel, depth / 2.2) * MM
    curve.bevel_resolution = 2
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


def add_mesh(mesh, matrix, material, smooth=35, fix_normals=False):
    if fix_normals:  # meshes built from points: make every face point outwards
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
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
    return extrude(rect(w, h, t * 1.8), length, along(start, end, up), [rect(w - 2 * t, h - 2 * t, t * 0.8)], bevel=1.2)


def plate(w, h, t, matrix, holes=(), r=6):
    return extrude(rect(w, h, r), t, matrix, [circle(*hole) for hole in holes], bevel=1.5)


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
    return add_mesh(mesh, matrix, material or STEEL, smooth, fix_normals=True)


def around(centre, axis):
    """Leg directions for a weld round a member that leaves a surface along `axis`."""
    c, ax = Vector(centre), Vector(axis).normalized()

    def legs(a, b):
        u = ax.cross((b - a).normalized())
        u = (u if u.length > 1e-6 else ax.orthogonal()).normalized()
        if u.dot((a + b) / 2 - c) < 0:
            u = -u
        return u, ax

    return legs


def weld(points, size=6, closed=False, legs=None, ends=(True, True)):
    """Weld along a line of points.

    With `legs`, a fillet weld: a convex bead in the corner between two faces,
    with the ripples of a welding run and a slightly uneven width. legs is
    (u, v) or a function of the segment that returns them: u runs along the
    first face away from the corner, v along the second. Without legs, a round
    tack weld. `ends` says which ends of an open run taper off; an end that runs
    into another weld doesn't.
    """
    points = [Vector(p) for p in points]
    if closed:
        points.append(points[0])
    for a, b in zip(points, points[1:]):
        if (b - a).length < 1:
            continue
        if legs is None:
            bead(a, b, size)
        else:
            u, v = legs(a, b) if callable(legs) else (Vector(legs[0]).normalized(), Vector(legs[1]).normalized())
            fillet(a, b, u, v, size, taper=(False, False) if closed else ends)


def fillet(a, b, u, v, size, taper=(True, True)):
    d = (b - a).normalized()
    # Ends that don't taper reach a little past the corner to meet the next weld.
    a = a if taper[0] else a - d * size * 0.45
    b = b if taper[1] else b + d * size * 0.45
    length = (b - a).length
    leg, pitch, across = size * 0.85, size * 0.55, 9
    mid = (u + v).normalized()
    phase = [RNG.uniform(0, 2 * math.pi) for _ in range(3)]
    count = max(4, int(length / (size * 0.16)))
    verts, faces, ring = [], [], across + 2
    for k in range(count + 1):
        s = length * k / count
        wobble = 1 + 0.08 * math.sin(s / (size * 2.7) + phase[0]) + 0.05 * math.sin(s / (size * 1.1) + phase[1])
        gap = min(s if taper[0] else 1e9, length - s if taper[1] else 1e9)
        end = 0.3 + 0.7 * min(1.0, gap / (size * 0.9)) ** 0.5
        base = a + d * s
        for i in range(across + 1):
            t = i / across
            # Ripples bend into crescents, as the puddle solidifies behind the arc.
            ripple = 0.5 - 0.5 * math.cos(2 * math.pi * (s - 0.4 * size * math.sin(math.pi * t)) / pitch + phase[2])
            width = leg * wobble * end
            bulge = size * (0.15 + 0.07 * ripple) * end * wobble * math.sin(math.pi * t)
            sink = -v * 0.4 if i == 0 else (-u * 0.4 if i == across else Vector())
            verts.append((base + u * width * (1 - t) + v * width * t + mid * bulge + sink) * MM)
        verts.append((base - mid * size * 0.35) * MM)
    for k in range(count):
        for i in range(ring):
            j = (i + 1) % ring
            faces.append((k * ring + i, k * ring + j, (k + 1) * ring + j, (k + 1) * ring + i))
    faces.append(tuple(reversed(range(ring))))
    faces.append(tuple(count * ring + i for i in range(ring)))
    mesh = bpy.data.meshes.new("weld")
    mesh.from_pydata(verts, [], faces)
    add_mesh(mesh, Matrix.Identity(4), WELD, 70, fix_normals=True)


def bead(a, b, size):
    """A short round tack weld."""
    length, ring = (b - a).length, 10
    count = max(2, int(length / (size * 0.22)))
    verts, faces = [], []
    for k in range(count + 1):
        s = k / count * length
        end = 0.45 + 0.55 * min(1.0, min(s, length - s) / (size * 0.6)) ** 0.5
        r = size * 0.62 * end * (1 + 0.06 * abs(math.sin(math.pi * s / (size * 0.6))))
        for i in range(ring):
            t = 2 * math.pi * i / ring
            verts.append((r * math.cos(t) * MM, r * math.sin(t) * MM, s * MM))
    for k in range(count):
        for i in range(ring):
            j = (i + 1) % ring
            faces.append((k * ring + i, k * ring + j, (k + 1) * ring + j, (k + 1) * ring + i))
    faces.append(tuple(reversed(range(ring))))
    faces.append(tuple(count * ring + i for i in range(ring)))
    mesh = bpy.data.meshes.new("tack")
    mesh.from_pydata(verts, [], faces)
    up = (0, 0, 1) if abs((b - a).normalized().z) < 0.9 else (1, 0, 0)
    add_mesh(mesh, along(a, b, up), WELD, 60, fix_normals=True)


def weld_box(x, y, z, w, h, size=6, axis=(0, 0, 1)):
    """Fillet weld round a w × h tube that leaves a plate at height z along `axis`."""
    corners = [(x - w / 2, y - h / 2, z), (x + w / 2, y - h / 2, z), (x + w / 2, y + h / 2, z), (x - w / 2, y + h / 2, z)]
    weld(corners, size, True, around((x, y, z), axis))


def hex_nut(af, high, bore):
    """Hexagon nut: flats `af` apart, 30° chamfer on both faces, round bore."""
    sides, per_side = 6, 8
    corner = af / math.sqrt(3)
    outline = []
    for k in range(sides):
        a0, a1 = math.radians(60 * k), math.radians(60 * (k + 1))
        p0 = Vector((corner * math.cos(a0), corner * math.sin(a0)))
        p1 = Vector((corner * math.cos(a1), corner * math.sin(a1)))
        outline += [p0.lerp(p1, i / per_side) for i in range(per_side)]
    face_circle = af / 2 * 0.95
    levels = sorted({0.0, high} | {f * high for f in (0.02, 0.04, 0.06, 0.09, 0.91, 0.94, 0.96, 0.98)})
    verts, faces, n = [], [], len(outline)
    for z in levels:
        reach = face_circle + min(z, high - z) * math.tan(math.radians(60))
        for p in outline:
            r = min(p.length, reach)
            verts.append((p.x / p.length * r * MM, p.y / p.length * r * MM, z * MM))
    for z in (0.0, high):
        for p in outline:
            verts.append((p.x / p.length * bore / 2 * MM, p.y / p.length * bore / 2 * MM, z * MM))
    rings = len(levels)
    quad = lambda r0, r1, i: (r0 * n + i, r0 * n + (i + 1) % n, r1 * n + (i + 1) % n, r1 * n + i)
    for r in range(rings - 1):
        faces += [quad(r, r + 1, i) for i in range(n)]
    bottom, top = rings, rings + 1
    faces += [quad(bottom, 0, i) for i in range(n)]
    faces += [quad(rings - 1, top, i) for i in range(n)]
    faces += [quad(top, bottom, i) for i in range(n)]
    mesh = bpy.data.meshes.new("nut")
    mesh.from_pydata(verts, [], faces)
    return mesh


def nut(x, y, z, d, up=True):
    """Hexagon nut with its own washer, on (up) or under a plate face at height z."""
    flat, high, washer = d * 1.55, d * 0.82, d * 0.14
    turn = (x * 7 + y * 3) % 60
    base = z if up else z - washer
    extrude(circle(0, 0, d * 1.95), washer, at(x, y, base), [circle(0, 0, d * 1.05)], bevel=0.5)
    place = at(x, y, z + washer if up else z - washer - high, rz=turn)
    add_mesh(hex_nut(flat, high, d * 0.92), place, STEEL, 35, fix_normals=True)


def thread(length, d, pitch):
    """Helical thread from z = 0 to `length`, made with a Screw modifier."""
    r, root = d / 2, d / 2 - pitch * 0.6
    mesh = bpy.data.meshes.new("tooth")
    tooth = [(root, 0), (r, pitch * 0.4), (r, pitch * 0.6), (root, pitch)]
    mesh.from_pydata([(x * MM, 0, z * MM) for x, z in tooth], [(0, 1), (1, 2), (2, 3)], [])
    obj = bpy.data.objects.new("thread", mesh)
    bpy.context.collection.objects.link(obj)
    screw = obj.modifiers.new("screw", "SCREW")
    screw.axis = "Z"
    screw.angle = 2 * math.pi
    screw.steps = screw.render_steps = 36
    screw.screw_offset = pitch * MM
    screw.iterations = max(1, int(length / pitch) - 1)
    screw.use_merge_vertices = True
    screw.merge_threshold = 0.00001
    screw.use_normal_calculate = True
    out = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(obj)
    return out


def bolt(x, y, z, length, d, thread_length, pitch):
    """Round bar threaded at both ends, with 45° chamfered tips."""
    r, root = d / 2, d / 2 - pitch * 0.6
    c = d * 0.12
    lathe([(r - c, 0), (root, c), (root, thread_length), (r, thread_length + pitch),
           (r, length - thread_length - pitch), (root, length - thread_length), (root, length - c), (r - c, length)],
          at(x, y, z), 48, smooth=25)
    for start, flip in ((0, False), (length, True)):
        mesh = thread(thread_length, d, pitch)
        for v in mesh.vertices:
            depth = v.co.z / MM  # distance from the tip
            reach = (r - c + depth) * MM
            radial = Vector((v.co.x, v.co.y))
            if radial.length > reach:  # the chamfer cuts the first turn
                radial = radial.normalized() * max(reach, root * MM)
                v.co.x, v.co.y = radial
        place = at(x, y, z + start, rx=180) if flip else at(x, y, z)
        add_mesh(mesh, place, STEEL, 50)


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
    up = Vector((0, 0, 1))
    for s in (side, -side):
        way = s.normalized()
        weld([foot + s, foot + s + out * (w - 3)], 5, legs=(way, up), ends=(False, True))
        weld([foot + s, foot + s + up * (h - 4)], 5, legs=(way, out), ends=(False, True))


def foot_plate(x, y, size, tube_w, tube_h, holes=18):
    w, h, t = size
    inset = 32
    spots = [(sx * (w / 2 - inset), sy * (h / 2 - inset), holes) for sx in (-1, 1) for sy in (-1, 1)]
    plate(w, h, t, at(x, y, 0), spots)
    FEET.append({"x": x, "y": y, "w": w, "h": h, "t": t, "holes": spots})
    weld_box(x, y, t, tube_w, tube_h)


# Ground ---------------------------------------------------------------------
# In a real place each foot plate stands on a concrete pier and is held down by
# four anchor bolts; the pier shows its age a little and the ground around it
# takes dust, fine cracks or grass, and a narrow dark line where they meet.

class Graph:
    """Small helper for building shader node trees."""

    def __init__(self, tree):
        self.n, self.link = tree.nodes, tree.links

    def put(self, socket, value):
        if isinstance(value, bpy.types.NodeSocket):
            self.link.new(value, socket)
        else:
            socket.default_value = value

    def new(self, kind, **inputs):
        node = self.n.new(kind)
        for key, value in inputs.items():
            self.put(node.inputs[key], value)
        return node

    def math(self, op, a, b=0.0):
        node = self.n.new("ShaderNodeMath")
        node.operation = op
        self.put(node.inputs[0], a)
        self.put(node.inputs[1], b)
        return node.outputs[0]

    def ramp(self, value, start, stop, low=0.0, high=1.0, smooth=False):
        node = self.n.new("ShaderNodeMapRange")
        if smooth:
            node.interpolation_type = "SMOOTHSTEP"
        for key, v in (("Value", value), ("From Min", start), ("From Max", stop), ("To Min", low), ("To Max", high)):
            self.put(node.inputs[key], v)
        return node.outputs["Result"]

    def noise(self, vector, scale, detail=2.0):
        return self.new("ShaderNodeTexNoise", Vector=vector, Scale=scale, Detail=detail).outputs["Fac"]

    def mix(self, factor, a, b):
        node = self.n.new("ShaderNodeMix")
        node.data_type = "RGBA"
        self.put(node.inputs[0], factor)
        self.put(node.inputs[6], a)
        self.put(node.inputs[7], b)
        return node.outputs[2]

    def rgb(self, r, g, b):
        node = self.n.new("ShaderNodeCombineColor")
        for i, v in enumerate((r, g, b)):
            self.put(node.inputs[i], v)
        return node.outputs[0]

    def where(self):
        """Object coordinates, shifted per object so no two parts look alike."""
        info = self.n.new("ShaderNodeObjectInfo")
        shift = self.n.new("ShaderNodeVectorMath")
        shift.operation = "ADD"
        self.link.new(self.n.new("ShaderNodeTexCoord").outputs["Object"], shift.inputs[0])
        self.link.new(self.math("MULTIPLY", info.outputs["Random"], 30), shift.inputs[1])
        return shift.outputs[0]


def concrete(name, tone, dirt):
    """Cast concrete: patchy gray, worn lighter on the edges, soiled at the foot,
    darker where something sits close against it."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    g = Graph(mat.node_tree)
    bsdf = g.n["Principled BSDF"]
    where = g.where()
    value = g.math("ADD", tone, g.ramp(g.noise(where, 3.5, 3), 0.3, 0.7, -0.05, 0.05))
    value = g.math("ADD", value, g.ramp(g.noise(where, 160, 2), 0.3, 0.7, -0.02, 0.02))
    colour = g.rgb(value, g.math("MULTIPLY", value, 0.985), g.math("MULTIPLY", value, 0.955))
    # Edges: where the rounded normal turns away from the flat one.
    bevel = g.new("ShaderNodeBevel", Radius=0.010)
    bevel.samples = 8
    flat = g.n.new("ShaderNodeNewGeometry")
    dot = g.n.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    g.link.new(bevel.outputs[0], dot.inputs[0])
    g.link.new(flat.outputs["Normal"], dot.inputs[1])
    edge = g.ramp(dot.outputs["Value"], 0.995, 0.94)
    wear = g.math("MULTIPLY", edge, g.ramp(g.noise(where, 40, 4), 0.42, 0.6))
    colour = g.mix(wear, colour, g.rgb(g.math("ADD", value, 0.07), g.math("ADD", value, 0.065), g.math("ADD", value, 0.055)))
    # Soil splashed up the foot, uneven.
    height = g.n.new("ShaderNodeSeparateXYZ")
    g.link.new(flat.outputs["Position"], height.inputs[0])
    low = g.math("MULTIPLY", g.ramp(height.outputs["Z"], 0.0, 0.075, 1.0, 0.0, True), g.ramp(g.noise(where, 14, 5), 0.3, 0.72, 0.25, 0.95))
    colour = g.mix(low, colour, dirt)
    # Contact darkening close to other surfaces.
    shade = g.new("ShaderNodeAmbientOcclusion", Distance=0.03)
    shade.samples = 16
    dark = g.ramp(shade.outputs["AO"], 0.0, 1.0, 0.22, 1.0)
    scale = g.n.new("ShaderNodeVectorMath")
    scale.operation = "SCALE"
    g.link.new(colour, scale.inputs[0])
    g.link.new(dark, scale.inputs["Scale"])
    g.link.new(scale.outputs[0], bsdf.inputs["Base Color"])
    g.put(bsdf.inputs["Roughness"], g.math("ADD", 0.86, g.math("MULTIPLY", low, -0.05)))
    g.put(bsdf.inputs["Specular IOR Level"], 0.35)
    pits = g.new("ShaderNodeTexVoronoi", Vector=where, Scale=260)
    bump = g.new("ShaderNodeBump", Strength=0.35, Distance=0.0012,
                 Height=g.math("ADD", g.noise(where, 90, 4), g.ramp(pits.outputs["Distance"], 0.0, 0.08, -0.6, 0.0)))
    g.link.new(bevel.outputs[0], bump.inputs["Normal"])
    g.link.new(bump.outputs[0], bsdf.inputs["Normal"])
    return mat


def grime(name, half, spread, dust, amount, cracks):
    """A see-through decal round the foot of a pier: dust fading outwards, a few
    fine cracks, and a narrow dark line right at the pier."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    g = Graph(mat.node_tree)
    out = g.n["Material Output"]
    g.n.remove(g.n["Principled BSDF"])
    where = g.new("ShaderNodeTexCoord").outputs["Object"]
    xyz = g.n.new("ShaderNodeSeparateXYZ")
    g.link.new(where, xyz.inputs[0])
    away = g.math("MAXIMUM", g.math("SUBTRACT", g.math("ABSOLUTE", xyz.outputs["X"]), half[0]),
                  g.math("SUBTRACT", g.math("ABSOLUTE", xyz.outputs["Y"]), half[1]))
    seam = g.math("MULTIPLY", g.ramp(away, 0.0, 0.008, 1.0, 0.0, True), 0.8)
    dusty = g.math("MULTIPLY", g.ramp(away, 0.0, spread, 1.0, 0.0, True), g.ramp(g.noise(where, 16, 4), 0.3, 0.75))
    dusty = g.math("MULTIPLY", dusty, amount)
    bent = g.n.new("ShaderNodeMix")
    bent.data_type = "VECTOR"
    g.put(bent.inputs[0], 0.08)
    g.link.new(where, bent.inputs[4])
    g.link.new(g.new("ShaderNodeTexNoise", Vector=where, Scale=7).outputs["Color"], bent.inputs[5])
    cell = g.new("ShaderNodeTexVoronoi", Vector=bent.outputs[1], Scale=3.2)
    cell.feature = "DISTANCE_TO_EDGE"
    line = g.ramp(cell.outputs["Distance"], 0.0, 0.0035, 1.0, 0.0)
    near = g.math("MULTIPLY", g.ramp(away, 0.03, spread * 1.4, 1.0, 0.0), g.ramp(g.noise(where, 4, 2), 0.58, 0.66))
    crack = g.math("MULTIPLY", g.math("MULTIPLY", line, near), cracks * 0.45)

    def diffuse(colour):
        node = g.n.new("ShaderNodeBsdfDiffuse")
        node.inputs["Color"].default_value = (*colour, 1)
        return node.outputs[0]

    shader = g.n.new("ShaderNodeBsdfTransparent").outputs[0]
    for factor, colour in ((dusty, dust), (crack, (0.10, 0.095, 0.088)), (seam, (0.025, 0.024, 0.022))):
        mix = g.n.new("ShaderNodeMixShader")
        g.put(mix.inputs[0], factor)
        g.link.new(shader, mix.inputs[1])
        g.link.new(diffuse(colour), mix.inputs[2])
        shader = mix.outputs[0]
    g.link.new(shader, out.inputs["Surface"])
    return mat


def grass_material():
    mat = bpy.data.materials.new("grass")
    mat.use_nodes = True
    g = Graph(mat.node_tree)
    bsdf = g.n["Principled BSDF"]
    spot = g.n.new("ShaderNodeNewGeometry").outputs["Position"]
    colour = g.mix(g.ramp(g.noise(spot, 9, 3), 0.3, 0.7), (0.075, 0.082, 0.032, 1), (0.165, 0.145, 0.072, 1))
    g.link.new(colour, bsdf.inputs["Base Color"])
    g.put(bsdf.inputs["Roughness"], 0.6)
    g.put(bsdf.inputs["Subsurface Weight"], 0.0)
    g.put(bsdf.inputs["Transmission Weight"], 0.15)
    return mat


def grass(cx, cy, hx, hy, count, material):
    """Blades of grass round a rectangle, most of them close to it (all in mm)."""
    verts, faces = [], []
    for _ in range(count):
        side, k = RNG.random() * 4, RNG.uniform(-1, 1)
        if side < 1:
            px, py, nx, ny = k * hx, hy, 0, 1
        elif side < 2:
            px, py, nx, ny = k * hx, -hy, 0, -1
        elif side < 3:
            px, py, nx, ny = hx, k * hy, 1, 0
        else:
            px, py, nx, ny = -hx, k * hy, -1, 0
        gap = RNG.random() ** 2.2 * 120 - 4
        bx, by = px + nx * gap, py + ny * gap
        tall = RNG.uniform(30, 115) * (1.0 - min(gap, 100) / 220)
        wide = RNG.uniform(2.2, 4.2)
        yaw = RNG.uniform(0, 2 * math.pi)
        lean = RNG.uniform(0.15, 0.6)
        tx, ty = math.cos(yaw), math.sin(yaw)
        sx, sy = -ty * wide / 2, tx * wide / 2
        o = len(verts)
        mid = tall * 0.55
        verts += [(bx - sx, by - sy, -2), (bx + sx, by + sy, -2),
                  (bx - sx * 0.7 + tx * lean * mid * 0.4, by - sy * 0.7 + ty * lean * mid * 0.4, mid),
                  (bx + sx * 0.7 + tx * lean * mid * 0.4, by + sy * 0.7 + ty * lean * mid * 0.4, mid),
                  (bx + tx * lean * tall, by + ty * lean * tall, tall * (1 - lean * 0.25))]
        faces += [(o, o + 1, o + 3, o + 2), (o + 2, o + 3, o + 4)]
    mesh = bpy.data.meshes.new("grass")
    mesh.from_pydata([(x * MM + cx * MM, y * MM + cy * MM, z * MM) for x, y, z in verts], [], faces)
    obj = add_mesh(mesh, Matrix.Identity(4), material, 180)
    obj["no_fit"] = True
    return obj


def stud(x, y, z0, z1, d, pitch, threaded):
    """Anchor bolt from inside the concrete (z0) to its chamfered tip (z1), threaded at the top."""
    r, root = d / 2, d / 2 - pitch * 0.6
    c = d * 0.12
    lathe([(root, 0), (root, z1 - z0 - c), (r - c, z1 - z0)], at(x, y, z0), 48, smooth=25)
    mesh = thread(threaded, d, pitch)
    for v in mesh.vertices:
        reach = (r - c + v.co.z / MM) * MM
        radial = Vector((v.co.x, v.co.y))
        if radial.length > reach:
            radial = radial.normalized() * max(reach, root * MM)
            v.co.x, v.co.y = radial
    add_mesh(mesh, at(x, y, z1, rx=180), STEEL, 50)


def decal(cx, cy, w, h, spread, material):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(cx * MM, cy * MM, 0.0004))
    obj = bpy.context.object
    # Size the mesh itself, so the shader's object coordinates are in metres.
    obj.data.transform(Matrix.Diagonal(((w + 2 * spread) * MM, (h + 2 * spread) * MM, 1, 1)))
    obj.data.materials.append(material)
    obj.visible_shadow = False
    obj["no_fit"] = True
    return obj


def ground_up(setting):
    """Stands the product on concrete: a pier under each foot plate, or a pad."""
    kind = setting.get("ground", "concrete")
    grassy = kind == "grass"
    dust = tuple(setting.get("dust", (0.085, 0.07, 0.05) if grassy else (0.30, 0.285, 0.26)))
    dirt = tuple(setting.get("dirt", (0.075, 0.062, 0.045) if grassy else (0.17, 0.16, 0.145)))
    pier_concrete = concrete("pier", setting.get("concrete", 0.19), (*dirt, 1))
    lift = setting.get("pier", setting.get("pad", 0))
    for obj in list(bpy.context.scene.objects):
        obj.location.z += lift * MM
    blades = grass_material() if grassy else None
    spread = 110
    if "pad" in setting:  # a lean-concrete pad the whole product stands on
        size = setting["pad_size"]
        extrude(rect(size, size, 20), lift + 60, at(0, 0, -60), bevel=8, material=pier_concrete)
        decal(0, 0, size, size, spread * 2, grime("pad grime", (size / 2 * MM, size / 2 * MM), spread * 2 * MM, dust, 0.8, 0.9))
        return
    for foot in FEET:
        x, y, w, h, t = foot["x"], foot["y"], foot["w"], foot["h"], foot["t"]
        size = max(w, h) + 2 * setting.get("pier_margin", 80)
        extrude(rect(size, size, 12), lift + 80, at(x, y, -80), bevel=9, material=pier_concrete)
        decal(x, y, size, size, spread, grime("grime", (size / 2 * MM, size / 2 * MM), spread * MM, dust,
                                              setting.get("dusty", 0.9 if grassy else 0.7), 0.0 if grassy else 1.0))
        if grassy:
            grass(x, y, size / 2, size / 2, 900, blades)
        for dx, dy, hole in foot["holes"]:
            d = 30 if hole >= 32 else 24 if hole >= 26 else 16
            pitch = {16: 2.0, 24: 3.0, 30: 3.5}[d]
            top = lift + t
            show = t + d * 0.14 + d * 0.82 + 2.5 * pitch + d * 0.12  # 2–3 turns above the nut
            stud(x + dx, y + dy, lift - 70, top + show - t, d, pitch, show + 6)
            nut(x + dx, y + dy, top, d)
        CONTACTS.append((x, y, lift))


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
    # Panels over the whole frame, in columns centred on it.
    w, h, thick = p["panel"]
    slope = Vector((0, cos, math.sin(math.radians(p["tilt_degrees"]))))
    middle = (lowest + highest) / 2
    centre = Vector((0, middle, surface(middle) + half)) + normal * (rafter[0] / 2 + ph + 2)
    for i in range(p["panel_columns"]):
        x = -(p["panel_columns"] * (w + 20) - 20) / 2 + w / 2 + i * (w + 20)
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
                      (x, y + beam[0] / 2, top), (x, y - beam[0] / 2, top)], 6, True, around((x, y, top - beam[1] / 2), (-s, 0, 0)))
        else:
            for s in (-1, 1):
                tube((s * half, y, plate_t), (s * half, y, top - beam[1]), *col, up=(0, 1, 0))
                weld_box(s * half, y, top - beam[1], col[0], col[1], axis=(0, 0, -1))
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
        weld([(x, y + s * t / 2, z), (x + direction * (w - 3), y + s * t / 2, z)], 5, legs=((0, s, 0), (0, 0, -1)), ends=(False, True))
        weld([(x, y + s * t / 2, z), (x, y + s * t / 2, z - h + 4)], 5, legs=((0, s, 0), (direction, 0, 0)), ends=(False, True))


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
            weld([(xx - w / 2, yy, leg), (xx + w / 2, yy, leg), (xx + w / 2, yy, leg + h), (xx - w / 2, yy, leg + h)],
                 6, True, around((xx, yy, leg + h / 2), (0, -e, 0)))
    # Two cross members at the height of the frame: the middle stays open.
    cw, ch, ct = p["cross_member"]
    for x in (-length / 6, length / 6):
        inner = width / 2 - w
        zc = leg + h - ch / 2
        tube((x, -inner, zc), (x, inner, zc), cw, ch, ct)
        for e in (-1, 1):
            weld([(x - cw / 2, e * inner, leg + h - ch), (x + cw / 2, e * inner, leg + h - ch), (x + cw / 2, e * inner, leg + h),
                  (x - cw / 2, e * inner, leg + h)], 6, True, around((x, e * inner, zc), (0, -e, 0)))
    g = p["gusset"]
    for x in (-length / 2 + w / 2 + 60, 0, length / 2 - w / 2 - 60):
        for s in (-1, 1):
            y = s * (width / 2 - w / 2)
            foot_plate(x, y, base, w, w)
            tube((x, y, base[2]), (x, y, leg), w, w, t, up=(0, 1, 0))
            weld_box(x, y, leg, w, w, axis=(0, 0, -1))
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
                weld([(x + e * mw / 2, y - 38, leg + h), (x + e * mw / 2, y + 38, leg + h)], 5, legs=((e, 0, 0), (0, 0, 1)))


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
        CONTACTS.append((x, y, 0))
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
    spots = [(sx * spot, sy * spot, hole) for sx in (-1, 1) for sy in (-1, 1)]
    plate(w, h, t, at(0, 0, 0), spots, r=8)
    FEET.append({"x": 0, "y": 0, "w": w, "h": h, "t": t, "holes": spots})
    ch, cb, web, flange, root = p["column"]
    # H-section: the flanges face ±y.
    half, inner = ch / 2, ch / 2 - flange
    quarter = [(web / 2 + root * (1 - math.cos(a)), inner - root * (1 - math.sin(a))) for a in [math.radians(90 * i / 6) for i in range(7)]]
    right = [(cb / 2, half), (cb / 2, inner)] + [(x, y) for x, y in quarter[::-1]]
    right += [(x, -y) for x, y in right[::-1]]
    outline = right + [(-x, -y) for x, y in right]
    extrude(outline[::-1], p["column_height"], at(0, 0, t), bevel=0.8)
    up = (0, 0, 1)
    for s in (-1, 1):
        weld([(-cb / 2, s * half, t), (cb / 2, s * half, t)], 9, legs=((0, s, 0), up), ends=(False, False))
        weld([(-cb / 2, s * inner, t), (-web / 2 - root, s * inner, t)], 8, legs=((0, -s, 0), up), ends=(False, False))
        weld([(cb / 2, s * inner, t), (web / 2 + root, s * inner, t)], 8, legs=((0, -s, 0), up), ends=(False, False))
        weld([(s * web / 2, -inner + root, t), (s * web / 2, inner - root, t)], 8, legs=((s, 0, 0), up), ends=(False, False))
        for e in (-1, 1):
            weld([(e * cb / 2, s * inner, t), (e * cb / 2, s * half, t)], 8, legs=((e, 0, 0), up), ends=(False, False))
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


def studio(view, width, samples, hdri):
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    corners = [o.matrix_world @ Vector(c) for o in scene.objects for c in o.bound_box]
    low = Vector([min(c[i] for c in corners) for i in range(3)])
    high = Vector([max(c[i] for c in corners) for i in range(3)])
    centre, r = (low + high) / 2, (high - low).length / 2

    # A floor that only takes the shadow; build.py puts the gray behind it.
    bpy.ops.mesh.primitive_plane_add(size=r * 30, location=(centre.x, centre.y, 0))
    floor = bpy.context.object
    floor.is_shadow_catcher = True

    # A neutral industrial interior (Poly Haven, CC0) with its color taken down so
    # the zinc stays gray. Reflections see the hall as it is; diffuse light sees a
    # softened version, so shadows stay soft as in a studio. Two soft lights add
    # shape.
    world = bpy.data.worlds.new("hall")
    scene.world = world
    world.use_nodes = True
    n, link = world.node_tree.nodes, world.node_tree.links
    back = n["Background"]
    place = n.new("ShaderNodeTexCoord")
    turn = n.new("ShaderNodeMapping")
    turn.inputs["Rotation"].default_value = (0, 0, math.radians(view.get("hdri_turn", 120)))
    picture = n.new("ShaderNodeTexEnvironment")
    picture.image = bpy.data.images.load(hdri)
    grey = n.new("ShaderNodeHueSaturation")
    grey.inputs["Saturation"].default_value = 0.25
    link.new(place.outputs["Generated"], turn.inputs["Vector"])
    link.new(turn.outputs[0], picture.inputs["Vector"])
    link.new(picture.outputs["Color"], grey.inputs["Color"])
    soft = n.new("ShaderNodeMix")
    soft.data_type = "RGBA"
    soft.inputs["Factor"].default_value = 0.12
    soft.inputs["A"].default_value = (0.42, 0.42, 0.42, 1)
    link.new(grey.outputs["Color"], soft.inputs["B"])
    path = n.new("ShaderNodeLightPath")
    pick = n.new("ShaderNodeMix")
    pick.data_type = "RGBA"
    link.new(path.outputs["Is Glossy Ray"], pick.inputs["Factor"])
    link.new(soft.outputs["Result"], pick.inputs["A"])
    link.new(grey.outputs["Color"], pick.inputs["B"])
    link.new(pick.outputs["Result"], back.inputs["Color"])
    back.inputs["Strength"].default_value = 1.0

    azimuth, elevation = math.radians(view["azimuth"]), math.radians(view["elevation"])
    look = Vector((math.cos(azimuth) * math.cos(elevation), math.sin(azimuth) * math.cos(elevation), math.sin(elevation)))
    right = Vector((0, 0, 1)).cross(look).normalized()
    up = Vector((0, 0, 1))
    softbox("key", look * 0.5 - right * 1.0 + up * 1.2, r * 3.2, (r * 2.6, r * 2.6), 95 * r * r, centre, (1, 0.99, 0.975))
    softbox("fill", look * 0.8 + right * 1.1 + up * 0.4, r * 3.6, (r * 3, r * 2.4), 25 * r * r, centre, (0.98, 0.99, 1))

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

    # Slight depth of field, focused on the middle of the product: the f-number
    # gives a blur of about 0.15 % of the frame width at the nearest and farthest points.
    camera.dof.use_dof = True
    distance = (middle - obj.location).length
    camera.dof.focus_distance = distance
    reach = max((q - middle).dot((middle - obj.location).normalized()) for q in points)
    f, blur = camera.lens / 1000, camera.sensor_width / 1000 * 0.0015
    camera.dof.aperture_fstop = max(1.4, f * f * reach / (blur * (distance - f) * (distance - reach)))

    cycles(samples, transparent=True)


def cycles(samples, transparent):
    scene = bpy.context.scene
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
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.005
    scene.cycles.seed = 1
    scene.render.film_transparent = transparent
    scene.view_settings.view_transform = "AgX"
    for look_name in ("AgX - Medium High Contrast", "Medium High Contrast"):
        try:
            scene.view_settings.look = look_name
            break
        except TypeError:
            continue
    scene.view_settings.exposure = 0.0
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA" if transparent else "RGB"
    scene.render.image_settings.color_depth = "16"


def outdoor(setting, width, samples, folder):
    """The product on the ground of a real place, seen from eye height."""
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    points = [o.matrix_world @ Vector(c) for o in scene.objects
              if o.type in {"MESH", "CURVE"} and not o.get("no_fit") for c in o.bound_box]
    low = Vector([min(c[i] for c in points) for i in range(3)])
    high = Vector([max(c[i] for c in points) for i in range(3)])
    middle = (low + high) / 2
    reach = (high - low).length / 2

    # The ground takes the shadows and shows the place behind them.
    bpy.ops.mesh.primitive_plane_add(size=reach * 80, location=(middle.x, middle.y, 0))
    floor = bpy.context.object
    floor.is_shadow_catcher = True

    # Camera: on the given side, at eye height, aimed at the middle of the
    # product, and moved back until the product fills the frame with a margin.
    camera = bpy.data.cameras.new("camera")
    camera.lens = setting["lens"]
    camera.clip_end = reach * 400
    obj = bpy.data.objects.new("camera", camera)
    scene.collection.objects.link(obj)
    scene.camera = obj
    scene.render.resolution_x, scene.render.resolution_y = width, round(width * 5 / 8)
    scene.render.resolution_percentage = 100
    side = math.radians(setting["azimuth"])
    out = Vector((math.cos(side), math.sin(side), 0))
    from bpy_extras.object_utils import world_to_camera_view

    # `drop` aims a little below the middle, tilting the camera down so the
    # horizon (and what stands on it) leaves the top of the frame.
    aim = middle - Vector((0, 0, setting.get("drop", 0) * MM))

    def place(distance):
        obj.location = Vector((middle.x, middle.y, 0)) + out * distance + Vector((0, 0, setting["eye"] * MM))
        obj.rotation_euler = (aim - obj.location).to_track_quat("-Z", "Y").to_euler()
        bpy.context.view_layer.update()
        seen = [world_to_camera_view(scene, obj, q) for q in points]
        return max(max(abs(v.x - 0.5), abs(v.y - 0.5)) for v in seen) * 2 * setting.get("margin", 1.12)

    near, far = reach, reach * 40
    for _ in range(40):
        mid = (near + far) / 2
        near, far = (mid, far) if place(mid) > 1 else (near, mid)
    place(far)

    # Slight depth of field, focused on the middle of the product; the place
    # behind goes a little soft.
    camera.dof.use_dof = True
    distance = (middle - obj.location).length
    camera.dof.focus_distance = distance
    depth = max((q - middle).dot((middle - obj.location).normalized()) for q in points)
    f, blur = camera.lens / 1000, camera.sensor_width / 1000 * 0.0015
    camera.dof.aperture_fstop = max(2.0, f * f * depth / (blur * (distance - f) * (distance - depth)))

    # The place: background and light. Turned so the checked part of the
    # panorama is behind the product; colors a little muted.
    info = HDRIS[setting["hdri"]]
    world = bpy.data.worlds.new(setting["hdri"])
    scene.world = world
    world.use_nodes = True
    n, link = world.node_tree.nodes, world.node_tree.links
    back = n["Background"]
    coords = n.new("ShaderNodeTexCoord")
    turn = n.new("ShaderNodeMapping")
    looking = math.degrees(math.atan2(-out.y, -out.x))
    first, last = info["faces"]
    centre = (first + ((last - first) % 360) / 2) % 360  # the span may cross 0°
    # A world direction at azimuth a shows the panorama column 180 - a - turn.
    turn.inputs["Rotation"].default_value = (0, 0, math.radians(180 - centre - looking))
    picture = n.new("ShaderNodeTexEnvironment")
    picture.image = bpy.data.images.load(str(Path(folder) / Path(info["file"]).name))
    calm = n.new("ShaderNodeHueSaturation")
    calm.inputs["Saturation"].default_value = 0.8
    link.new(coords.outputs["Generated"], turn.inputs["Vector"])
    link.new(turn.outputs[0], picture.inputs["Vector"])
    link.new(picture.outputs["Color"], calm.inputs["Color"])
    link.new(calm.outputs["Color"], back.inputs["Color"])
    back.inputs["Strength"].default_value = setting.get("strength", 1.0)
    scene["camera_height_mm"] = setting["eye"]

    cycles(samples, transparent=False)
    scene.view_settings.exposure = setting.get("exposure", 0.0)


def main():
    global STEEL, WELD, PANEL, CELL, FRAME, PIPE
    out, samples, width, folder, *names = sys.argv[sys.argv.index("--") + 1:]
    for name in names:
        product = PRODUCTS[name]
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.preferences.addon_enable(module="cycles")
        size = product["size"]
        # Daylight is far brighter than the studio: take the zinc down so it
        # stays a dull mid-gray, and the panel glass shows its dark cells.
        k = product.get("scene", {}).get("zinc", 1.0)
        STEEL = galvanized("zinc", size, 0.33 * k)
        WELD = galvanized("zinc on welds", size, 0.30 * k, 0.4)
        PIPE = galvanized("pipe", size, 0.22 * k, 0.4, 0.12)
        FRAME = plain("panel frame", (0.42, 0.44, 0.46), 0.4, 0.9)
        PANEL = plain("panel", (0.16, 0.17, 0.18), 0.35)
        CELL = plain("cell", (0.014, 0.019, 0.028), 0.30 if k == 1.0 else 0.08)
        FEET.clear()
        CONTACTS.clear()
        BUILD[name](product["parameters"])
        if "scene" in product:
            ground_up(product["scene"])
            lift = product["scene"].get("pier", product["scene"].get("pad", 0))
            if "pad" in product["scene"]:  # the cage was lifted with the pad
                CONTACTS[:] = [(x, y, z + lift) for x, y, z in CONTACTS]
            outdoor(product["scene"], int(width), int(samples), folder)
            # Where the product meets its base, in the picture, for the close-ups.
            from bpy_extras.object_utils import world_to_camera_view
            scene = bpy.context.scene
            seen = [world_to_camera_view(scene, scene.camera, Vector(c) * MM) for c in CONTACTS]
            (Path(out) / f"{name}.contacts.json").write_text(
                json.dumps([[v.x, 1 - v.y, v.z] for v in seen]), encoding="utf-8")
        else:
            studio(product["view"], int(width), int(samples), str(Path(folder) / Path(HALL).name))
        bpy.context.scene.render.filepath = str(Path(out) / f"{name}.png")
        bpy.ops.render.render(write_still=True)
        (Path(out) / f"{name}.ok").write_text(bpy.app.version_string)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        # The Store version of Blender hides its console, so leave the error in a file.
        (Path(sys.argv[sys.argv.index("--") + 1]) / "error.txt").write_text(traceback.format_exc(), encoding="utf-8")
        sys.exit(1)
