"""Project the homepage model's ideal (unbevelled) edges through its studio camera.

The linework and the WebP share one set of dimensions. Solid / hidden portions
come from a depth test against that same model. No measurements are published.
"""
import math
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def draw(scene, part, folder):
    camera = scene.camera
    view = camera.matrix_world.inverted()
    toward = camera.matrix_world.to_3x3() @ Vector((0, 0, 1))
    scale = 1200 / camera.data.ortho_scale
    groups = {k: [] for k in ("axes", "hidden", "solid", "fine", "guides", "tick")}

    # Ignore the weld beads and the shadow catcher for the drawing.
    vertices, polygons = [], []
    for obj in scene.objects:
        if obj.type != "MESH" or obj.is_shadow_catcher or obj.active_material.name == "Weld":
            continue
        offset = len(vertices)
        vertices.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
        polygons.extend([offset + i for i in p.vertices] for p in obj.data.polygons)
    tree = BVHTree.FromPolygons(vertices, polygons)

    def xy(point):
        p = view @ (Vector(point) * .001)
        return f"{round(600 + p.x * scale, 1):g} {round(510 - p.y * scale, 1):g}"

    def occluded(point):
        start = point * .001 + toward * .8
        distance = tree.ray_cast(start, -toward, .7985)[3]
        return distance is not None

    def segment(begin, end, kind="solid", hidden=True):
        a, b = Vector(begin), Vector(end)
        if kind in ("guides", "axes", "tick"):
            groups[kind].append(f"M{xy(a)} {xy(b)}")
            return
        n = max(1, math.ceil((b - a).length / 1.8))
        start = a
        behind = occluded(a.lerp(b, .5 / n))
        for i in range(1, n + 1):
            if i < n and (state := occluded(a.lerp(b, (i + .5) / n))) == behind:
                continue
            stop = a.lerp(b, i / n)
            if not behind or hidden:
                groups["hidden" if behind else kind].append(f"M{xy(start)} {xy(stop)}")
            start, behind = stop, not behind

    def prism(bottom, top, small=False):
        for ring in (bottom, top):
            for a, b in zip(ring, ring[1:] + ring[:1]):
                segment(a, b, "fine" if small else "solid", not small)
        for a, b in zip(bottom, top):
            segment(a, b, "fine" if small else "solid", not small)

    def upright(outline, start, end, small=False):
        prism([(x, y, start) for x, y in outline], [(x, y, end) for x, y in outline], small)

    def dimension(a, b, move):
        a, b, move = Vector(a), Vector(b), Vector(move)
        along, out = (b - a).normalized(), move.normalized()
        for p in (a, b):
            segment(p + out * 5, p + move + out * 15, "guides")
            cross = (along - out) * 4
            segment(p + move - cross, p + move + cross, "tick")
        segment(a + move - along * 8, b + move + along * 8, "guides")

    w, h, t = part["plate"]
    X, Y = w / 2, h / 2
    upright([(-X, -Y), (X, -Y), (X, Y), (-X, Y)], 0, t)
    depth, width, web, flange, root = part["column"]
    top = part["column_height"] + t
    b, a, e = depth / 2, width / 2, web / 2
    c = b - flange
    side = [(a, b), (a, c), (e + root, c), (e, c - root),
            (e, -c + root), (e + root, -c), (a, -c), (a, -b)]
    upright(side + [(-x, -y) for x, y in side], t, top)
    thick = part["stiffener_thickness"]
    height = part["stiffener_height"]
    off = part["flange_stiffener_offset"]
    for s in (-1, 1):
        for x, y, dx, dy, length in ((off, s * b, 0, s, Y - b - 12),
                                     (-off, s * b, 0, s, Y - b - 12),
                                     (s * e, 0, s, 0, X - e - 12)):
            shape = [(0, 0), (length, 0), (length, thick * 1.2), (thick * 1.6, height), (0, height)]
            prism(*[[(x + u * dx - dy * d, y + u * dy + dx * d, t + z)
                     for u, z in shape] for d in (-thick / 2, thick / 2)])

    spot = part["holes"][0]
    for x in (-spot, spot):
        for y in (-spot, spot):
            segment((x, y, -20), (x, y, 113), "axes")
            segment((x - 47, y, t), (x + 47, y, t), "axes")
            segment((x, y - 47, t), (x, y + 47, t), "axes")
            if occluded(Vector((x, y, t + 72))):
                continue
            for z, r in ((t, 29.25), (t + 4.2, 29.25), (t + 29, 22.1),
                         (t + 29, 15), (t + 34, 15), (t + 38, 15), (t + 41, 12)):
                cx, cy = xy((x, y, z)).split()
                rx = r * scale * .001
                ry = rx * toward.z
                groups["fine"].append(f"M{float(cx) - rx:.1f} {cy}a{rx:.1f} {ry:.1f} 0 1 0 "
                                      f"{rx * 2:.1f} 0a{rx:.1f} {ry:.1f} 0 1 0 {-rx * 2:.1f} 0")
            angles = [math.radians((x * 7 + y * 3) % 60 + i * 60) for i in range(6)]
            radius = 46.5 / math.sqrt(3)
            upright([(x + math.cos(u) * radius, y + math.sin(u) * radius) for u in angles],
                    t + 6, t + 27, small=True)

    segment((0, 0, -28), (0, 0, top + 66), "axes")
    segment((-X - 66, 0, t), (X + 66, 0, t), "axes")
    segment((0, -Y - 66, t), (0, Y + 66, t), "axes")
    dimension((-X, -Y, 0), (X, -Y, 0), (0, -45, 0))
    dimension((X, -Y, 0), (X, Y, 0), (47, 0, 0))
    dimension((-X, -Y, 0), (-X, -Y, top), (0, -48, 0))
    dimension((-a, -b, top), (a, -b, top), (0, -80, 0))
    dimension((a, -b, top), (a, b, top), (80, 0, 0))
    dimension((a, b, top), (a, b, t), (235, 0, 0))

    attrs = {
        "hidden": 'stroke-width="1.25" opacity=".41" stroke-dasharray="7 6"',
        "axes": 'stroke-width="1.1" opacity=".63" stroke-dasharray="17 5 2 5"',
        "guides": 'stroke-width="1.25" opacity=".78"',
        "tick": 'stroke-width="2.5"',
        "fine": 'stroke-width="1.75"',
        "solid": 'stroke-width="2.35"',
    }
    paths = [f'<path {attrs[k]} d="{"".join(g)}"/>' for k, g in groups.items()]
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 1020" fill="none" '
           'stroke="#284c91" stroke-linecap="round" stroke-linejoin="round">\n'
           + "\n".join(paths) + '\n</svg>\n')
    (folder / "column.svg").write_text(svg, encoding="utf-8")
