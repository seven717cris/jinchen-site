"""Line drawings for the six kinds of parts on /what-we-make/.

Run: python3 docs/illustrations/part_types.py
Writes public/drawings/types/*.svg. Generic shapes of our own: no sizes, no
figures, no customer's or other company's design, and nothing that people
could stand or walk on (AGENTS.md red line 2). The page captions them
"Illustration, not to scale".
"""
import math
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "public" / "drawings" / "types"
W, H, MARGIN = 800, 500, 48

INK, ZINC = "#16202A", "#8A949C"
TOP, SIDE, FRONT, HOLE, PANEL = "#F7F8F9", "#E6EAED", "#D9DFE3", "#B9C2C9", "#CBD5DC"
C30 = math.cos(math.radians(30))


def iso(p):
    """x runs right and down, z left and down, y up."""
    x, y, z = p
    return ((x - z) * C30, -y + (x + z) * 0.5)


class Drawing:
    """Faces in painter's order (add the far ones first), fitted to the frame at the end."""

    def __init__(self, title, desc):
        self.title, self.desc, self.items = title, desc, []

    def face(self, pts, fill, sw=2.0):
        self.items.append(("polygon", [iso(p) for p in pts], fill, sw, ""))

    def line(self, pts, sw=1.4, colour=INK, dash=""):
        self.items.append(("polyline", [iso(p) for p in pts], "none", sw, dash, colour))

    def box(self, a, b, sw=2.0, fills=(TOP, SIDE, FRONT)):
        """Axis-aligned box: the top, right (+x) and front (+z) faces."""
        (x0, y0, z0), (x1, y1, z1) = a, b
        self.face([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], fills[2], sw)
        self.face([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], fills[1], sw)
        self.face([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], fills[0], sw)

    def prism_x(self, outline, x0, x1, fill_end=SIDE, sw=2.0):
        """A (z, y) outline drawn out along x: visible sides, then the near end."""
        self._prism(outline, lambda a, b, c: (c, b, a), x0, x1, fill_end, sw)

    def prism_z(self, outline, z0, z1, fill_end=FRONT, sw=2.0):
        """An (x, y) outline drawn out along z."""
        self._prism(outline, lambda a, b, c: (a, b, c), z0, z1, fill_end, sw)

    def _prism(self, outline, place, c0, c1, fill_end, sw):
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(outline, outline[1:] + outline[:1]))
        pts = outline if area > 0 else outline[::-1]
        side = FRONT if fill_end == SIDE else SIDE
        for (a0, b0), (a1, b1) in zip(pts, pts[1:] + pts[:1]):
            na, nb = b1 - b0, -(a1 - a0)  # outward normal
            if na + nb > 1e-6:
                self.face([place(a0, b0, c0), place(a1, b1, c0), place(a1, b1, c1), place(a0, b0, c1)],
                          TOP if nb > abs(na) * 0.3 else side, sw)
        self.face([place(a, b, c1) for a, b in pts], fill_end, sw)

    def disc(self, plane, c, r, fill=HOLE, sw=1.5):
        pts = []
        for i in range(40):
            a, b = r * math.cos(i * math.pi / 20), r * math.sin(i * math.pi / 20)
            x, y, z = c
            pts.append({"y": (x + a, y, z + b), "x": (x, y + b, z + a), "z": (x + a, y + b, z)}[plane])
        self.face(pts, fill, sw)

    def rod(self, x, z, y0, y1, r, thread=0):
        """Upright round bar, with thread marks over the top `thread` units."""
        sx, _ = iso((x, 0, z))
        w = r * 1.22
        top, bot = iso((x, y1, z))[1], iso((x, y0, z))[1]
        self.items.append(("polygon", [(sx - w, top), (sx + w, top), (sx + w, bot), (sx - w, bot)], SIDE, 1.6, ""))
        self.disc("y", (x, y1, z), r, TOP, 1.4)
        y = top + 6
        while y < top + thread:
            self.items.append(("polyline", [(sx - w, y), (sx + w, y + 4)], "none", 1.0, "", INK))
            y += 7

    def nut(self, x, y, z, r=13, h=11):
        pts = [(x + r * math.cos(k * math.pi / 3), z + r * math.sin(k * math.pi / 3)) for k in range(6)]
        for (xa, za), (xb, zb) in zip(pts, pts[1:] + pts[:1]):
            if (xa + xb - 2 * x) + (za + zb - 2 * z) > 1e-6:
                self.face([(xa, y, za), (xb, y, zb), (xb, y + h, zb), (xa, y + h, za)], SIDE, 1.4)
        self.face([(a, y + h, b) for a, b in pts], TOP, 1.4)

    def render(self):
        xs = [x for it in self.items for x, _ in it[1]]
        ys = [y for it in self.items for _, y in it[1]]
        k = min((W - 2 * MARGIN) / (max(xs) - min(xs)), (H - 2 * MARGIN) / (max(ys) - min(ys)))
        dx = W / 2 - k * (max(xs) + min(xs)) / 2
        dy = H / 2 - k * (max(ys) + min(ys)) / 2
        out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
               f'role="img" aria-labelledby="t d"><title id="t">{self.title}</title><desc id="d">{self.desc}</desc>'
               '<g stroke-linejoin="round" stroke-linecap="round">']
        for it in self.items:
            tag, pts, fill, sw, dash = it[:5]
            colour = it[5] if len(it) > 5 else INK
            p = " ".join(f"{x * k + dx:.1f},{y * k + dy:.1f}" for x, y in pts)
            d = f' stroke-dasharray="{dash}"' if dash else ""
            out.append(f'<{tag} points="{p}" fill="{fill}" stroke="{colour}" stroke-width="{sw}"{d}/>')
        return "".join(out) + "</g></svg>\n"


def beam(p, q, h):
    """(a, y) outline of a straight bar from p to q with depth h."""
    n = math.hypot(q[0] - p[0], q[1] - p[1])
    ox, oy = -(q[1] - p[1]) / n * h / 2, (q[0] - p[0]) / n * h / 2
    return [(p[0] - ox, p[1] - oy), (q[0] - ox, q[1] - oy), (q[0] + ox, q[1] + oy), (p[0] + ox, p[1] + oy)]


def solar():
    s = Drawing("Solar ground-mount structure",
                "Two post frames with sloping rafters and braces, joined by purlins that carry a row of solar panels.")
    # The slope falls towards the viewer along z; frames stand at two places along x.
    z0, z1, y0, y1 = 0, 300, 250, 130  # rafter ends (back, front) and heights
    at = lambda z: y0 + (y1 - y0) * (z - z0) / (z1 - z0)
    for x in (60, 400):
        s.box((x, 0, 50), (x + 18, at(59) - 8, 68))                        # back post
        s.prism_x(beam((62, 70), (165, at(165) - 6), 12), x + 3, x + 15)     # brace
        s.box((x, 0, 232), (x + 18, at(241) - 8, 250))                     # front post
        s.prism_x(beam((z0, y0), (z1, y1), 18), x, x + 18)                 # rafter
    lift = 9
    for z in (30, 110, 190, 270):
        s.box((0, at(z) + lift, z - 7), (480, at(z) + lift + 14, z + 7))   # purlins
    # Panels lie on the purlins and cover the back of the row only.
    up = lift + 18
    for i in range(3):
        xa, xb, za, zb = 4 + i * 96, 94 + i * 96, 14, 286
        s.face([(xa, at(za) + up, za), (xb, at(za) + up, za), (xb, at(zb) + up, zb), (xa, at(zb) + up, zb)], PANEL, 1.8)
        for k in (1, 2, 3, 4, 5):
            z = za + (zb - za) * k / 6
            s.line([(xa, at(z) + up, z), (xb, at(z) + up, z)], 0.8, ZINC)
        s.line([((xa + xb) / 2, at(za) + up, za), ((xa + xb) / 2, at(zb) + up, zb)], 0.8, ZINC)
    return s


def pipe_rack():
    s = Drawing("Pipe rack", "Two portal frames with a lower cross beam, carrying three pipes on top.")
    for x in (40, 360):
        s.box((x, 0, 0), (x + 24, 250, 24))            # far column
        s.box((x + 3, 120, 24), (x + 21, 140, 196))    # lower cross beam
        s.box((x, 0, 196), (x + 24, 250, 220))         # near column
        s.box((x, 250, -14), (x + 24, 276, 234))       # top beam
    for z, r in ((36, 22), (104, 28), (176, 18)):
        c = [(z + r * math.cos(a * math.pi / 18), 276 + r + r * math.sin(a * math.pi / 18)) for a in range(36)]
        # Silhouette of the pipe, then its open near end.
        t = math.radians(135)
        hi, lo = (z + r * math.cos(t), 276 + r + r * math.sin(t)), (z - r * math.cos(t), 276 + r - r * math.sin(t))
        arc = [(z + r * math.cos(t - a * math.pi / 18), 276 + r + r * math.sin(t - a * math.pi / 18)) for a in range(19)]
        s.face([(440, b, a) for a, b in [hi, lo]] + [(-30, b, a) for a, b in arc[::-1]], TOP)
        s.face([(440, b, a) for a, b in c], SIDE, 1.8)
        s.face([(440, 276 + r + (b - 276 - r) * 0.78, z + (a - z) * 0.78) for a, b in c], HOLE, 1.2)
    return s


def rooftop():
    s = Drawing("Rooftop equipment support",
                "A low base frame on short legs and pads, filled by an equipment unit drawn with a fan and louvres.")
    for x, z in ((0, 0), (296, 0), (0, 176), (296, 176)):
        s.box((x - 14, 0, z - 14), (x + 38, 7, z + 38), 1.8)
        s.box((x, 7, z), (x + 24, 62, z + 24))
    s.box((0, 62, 0), (320, 86, 24))
    s.box((0, 62, 24), (24, 86, 176))
    s.box((296, 62, 24), (320, 86, 176))
    s.box((0, 62, 176), (320, 86, 200))
    # The unit takes up the whole frame: nothing is left to stand on.
    s.box((10, 86, 10), (310, 226, 190), 1.8, (TOP, "#EEF1F3", "#E4E9EC"))
    for r in (58, 40, 14):
        s.disc("y", (90, 226, 100), r, SIDE if r == 58 else TOP if r == 40 else HOLE, 1.3)
        s.disc("y", (228, 226, 100), r, SIDE if r == 58 else TOP if r == 40 else HOLE, 1.3)
    for y in range(112, 206, 13):
        s.line([(40, y, 190), (280, y, 190)], 1.1, ZINC)
    return s


def anchor_cage():
    s = Drawing("Anchor bolt cage with template",
                "Four anchor bolts held upright by a lower ring plate and an upper template with a centre opening, with nuts on the threaded ends.")
    a, pos = 210, (34, 176)
    order = sorted(((x, z) for x in pos for z in pos), key=lambda p: p[0] + p[1])

    def plate(y, hole):
        s.box((0, y, 0), (a, y + 12, a))
        s.disc("y", (a / 2, y + 12, a / 2), hole, HOLE)

    for x, z in order:
        s.rod(x, z, -46, 0, 8)
        s.nut(x, -20, z, 14, 11)
    plate(0, 46)
    for x, z in order:
        s.nut(x, 12, z, 14, 11)
        s.rod(x, z, 23, 250, 8)
    plate(250, 46)
    for x, z in order:
        s.rod(x, z, 262, 336, 8, 60)
        s.nut(x, 262, z, 15, 13)
        s.rod(x, z, 275, 336, 8, 58)
    return s


def plates():
    s = Drawing("Column base plate and embedded plate",
                "A drilled base plate with welded stiffener plates, and an embedded plate with headed studs on its underside.")
    # Embedded plate, behind and to the right
    ox, oz = 330, -90
    for x, z in sorted(((x, z) for x in (36, 154) for z in (34, 116)), key=lambda p: p[0] + p[1]):
        s.disc("y", (ox + x, -96, oz + z), 16, FRONT)
        s.rod(ox + x, oz + z, -92, 0, 8)
    s.box((ox, 0, oz), (ox + 190, 16, oz + 150))
    # Base plate with a cross of stiffeners
    s.box((0, 0, 0), (250, 20, 250))
    for x in (34, 216):
        for z in (34, 216):
            s.disc("y", (x, 20, z), 14)
    s.prism_x([(125, 20), (32, 20), (32, 34), (100, 104), (125, 104)], 119, 131)
    s.prism_z([(125, 20), (32, 20), (32, 34), (100, 104), (125, 104)], 119, 131)
    s.prism_z([(125, 20), (218, 20), (218, 34), (150, 104), (125, 104)], 119, 131)
    s.prism_x([(125, 20), (218, 20), (218, 34), (150, 104), (125, 104)], 119, 131)
    return s


def custom():
    s = Drawing("Custom welded fabrication",
                "A welded saddle: a drilled base plate, two upright side plates with round holes, a tube between them and gussets.")
    s.box((0, 0, 0), (340, 18, 200))
    for x in (26, 314):
        for z in (26, 174):
            s.disc("y", (x, 18, z), 11)
    side = [(40, 18), (160, 18), (160, 150), (130, 196), (70, 196), (40, 150)]
    s.prism_x(side, 66, 82)                                   # far side plate
    s.prism_z([(82, 18), (128, 18), (82, 96)], 94, 106)       # its gusset
    # Cross tube between the plates
    r, zc, yc = 26, 100, 138
    t = math.radians(135)
    hi, lo = [(zc + d * r * math.cos(t), yc + d * r * math.sin(t)) for d in (1, -1)]
    s.face([(244, hi[1], hi[0]), (244, lo[1], lo[0]), (82, lo[1], lo[0]), (82, hi[1], hi[0])], TOP)
    s.prism_x(side, 244, 260)                                 # near side plate
    s.disc("x", (260, yc, zc), 26, TOP)
    s.disc("x", (260, yc, zc), 18)
    s.prism_z([(260, 18), (308, 18), (260, 92)], 94, 106)     # near gusset
    return s


DRAWINGS = {
    "solar-ground-mount": solar,
    "pipe-supports-racks": pipe_rack,
    "rooftop-equipment-supports": rooftop,
    "anchor-bolt-cages": anchor_cage,
    "base-embedded-plates": plates,
    "custom-fabrications": custom,
}

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, make in DRAWINGS.items():
        (OUT / f"{name}.svg").write_text(make().render(), encoding="utf-8", newline="\n")
    print("wrote", len(DRAWINGS), "drawings to", OUT)
