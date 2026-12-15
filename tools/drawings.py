"""Generate the technical illustrations in public/drawings/ and the hero drawing.

Run: python3 tools/drawings.py
Writes the part type illustrations in public/drawings/types/ (used on
/what-we-make/). These are illustrations (not to scale, no real dimensions). Replace them with
3D renders or photos as they become available; keep the same file names or
update the product frontmatter.
"""
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "public" / "drawings"
HERO = ROOT / "src" / "assets" / "hero-ground-screw.svg"

INK = "#16202A"
FILL = "#EDF0F2"
PAPER = "#FAFBFB"
BLUE = "#1F4E8C"
ZINC = "#8A949C"
FONT = "'Archivo Variable', Archivo, 'Helvetica Neue', Arial, sans-serif"


class Svg:
    def __init__(self, w, h, title, desc):
        self.w, self.h = w, h
        self.parts = []
        self.shift = (0, 0)  # moves the whole drawing, to centre it
        self.title, self.desc = title, desc

    def add(self, s):
        self.parts.append(s)

    def render(self):
        head = (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" '
            f'width="{self.w}" height="{self.h}" role="img" aria-labelledby="t d">'
            f'<title id="t">{self.title}</title><desc id="d">{self.desc}</desc>'
        )
        body = "".join(self.parts)
        if self.shift != (0, 0):
            body = f'<g transform="translate({self.shift[0]} {self.shift[1]})">{body}</g>'
        return head + body + "</svg>\n"


def line(x1, y1, x2, y2, stroke=INK, w=2.2, dash=None, cap="round"):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{stroke}" stroke-width="{w}" stroke-linecap="{cap}"{d}/>')


def rect(x, y, w, h, fill=FILL, stroke=INK, sw=2.2, rx=0):
    return (f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round"/>')


def poly(points, fill=FILL, stroke=INK, sw=2.2, close=True):
    pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    tag = "polygon" if close else "polyline"
    f = fill if close else "none"
    return (f'<{tag} points="{pts}" fill="{f}" stroke="{stroke}" stroke-width="{sw}" '
            f'stroke-linejoin="round" stroke-linecap="round"/>')


def path(d, fill="none", stroke=INK, sw=2.2, dash=None):
    ds = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" '
            f'stroke-linejoin="round" stroke-linecap="round"{ds}/>')


def circle(cx, cy, r, fill="none", stroke=INK, sw=2.2, dash=None):
    ds = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{sw}"{ds}/>')


def text(x, y, s, size=22, fill=BLUE, anchor="middle", weight=500, style="normal"):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FONT}" font-size="{size}" '
            f'font-weight="{weight}" font-style="{style}" fill="{fill}" '
            f'text-anchor="{anchor}">{s}</text>')


def centerline(x1, y1, x2, y2):
    return line(x1, y1, x2, y2, stroke=ZINC, w=1.1, dash="22 5 3 5", cap="butt")


def arrow(x, y, dx, dy, size=11):
    """Filled arrowhead with its tip at (x, y), pointing along (dx, dy)."""
    n = math.hypot(dx, dy)
    ux, uy = dx / n, dy / n
    bx, by = x - ux * size, y - uy * size
    px, py = -uy * size * 0.32, ux * size * 0.32
    return poly([(x, y), (bx + px, by + py), (bx - px, by - py)], fill=BLUE, stroke=BLUE, sw=0.6)


def dim_h(x1, x2, y, label, ext=None, label_dy=-9, inside=True):
    """Horizontal dimension. ext = [(x, y_feature), ...] draws extension lines."""
    out = []
    for ex, ey in ext or []:
        top, bot = sorted([ey, y])
        gap = 6
        if ey < y:
            out.append(line(ex, ey + gap, ex, y + 8, stroke=BLUE, w=1.1))
        else:
            out.append(line(ex, ey - gap, ex, y - 8, stroke=BLUE, w=1.1))
    if inside:
        out.append(line(x1, y, x2, y, stroke=BLUE, w=1.2))
        out.append(arrow(x1, y, -1, 0))
        out.append(arrow(x2, y, 1, 0))
    else:
        out.append(line(x1 - 30, y, x2 + 30, y, stroke=BLUE, w=1.2))
        out.append(arrow(x1, y, 1, 0))
        out.append(arrow(x2, y, -1, 0))
    out.append(text((x1 + x2) / 2, y + label_dy, label))
    return "".join(out)


def dim_v(y1, y2, x, label, ext=None, side="right", inside=True):
    out = []
    for ex, ey in ext or []:
        if ex < x:
            out.append(line(ex + 6, ey, x + 8, ey, stroke=BLUE, w=1.1))
        else:
            out.append(line(ex - 6, ey, x - 8, ey, stroke=BLUE, w=1.1))
    if inside:
        out.append(line(x, y1, x, y2, stroke=BLUE, w=1.2))
        out.append(arrow(x, y1, 0, -1))
        out.append(arrow(x, y2, 0, 1))
    else:
        out.append(line(x, y1 - 26, x, y2 + 26, stroke=BLUE, w=1.2))
        out.append(arrow(x, y1, 0, 1))
        out.append(arrow(x, y2, 0, -1))
    ty = (y1 + y2) / 2 + 8
    if side == "right":
        out.append(text(x + 12, ty, label, anchor="start"))
    else:
        out.append(text(x - 12, ty, label, anchor="end"))
    return "".join(out)


def thread_marks(x1, x2, y_top, y_bot, step=13, slant=7):
    out = []
    x = x1
    while x + slant <= x2:
        out.append(line(x, y_top + 1.5, x + slant, y_bot - 1.5, w=1.0))
        x += step
    return "".join(out)


def helix(x_start, turns, pitch, cy, r_out, r_tube, thickness=4.5):
    """Orthographic side view of a helical flight wound on a tube along x."""
    out = []
    steps = 40
    for i in range(turns):
        x0 = x_start + i * pitch
        # front half: theta 0..pi, visible everywhere
        for off in (0, thickness):
            pts = []
            for k in range(steps + 1):
                t = k / steps
                th = math.pi * t
                pts.append((x0 + off + pitch * th / (2 * math.pi), cy - r_out * math.cos(th)))
            out.append(poly(pts, stroke=INK, sw=1.9 if off == 0 else 1.2, close=False))
        # back half: theta pi..2pi, hidden behind the tube where |y-cy| < r_tube
        seg, segs = [], []
        for k in range(steps + 1):
            th = math.pi + math.pi * k / steps
            x = x0 + pitch * th / (2 * math.pi)
            y = cy - r_out * math.cos(th)
            visible = abs(y - cy) >= r_tube
            if visible:
                seg.append((x, y))
            elif seg:
                segs.append(seg)
                seg = []
        if seg:
            segs.append(seg)
        for s in segs:
            if len(s) > 1:
                out.append(poly(s, stroke=INK, sw=1.9, close=False))
    return "".join(out)


def title_block(x, y, name, note="Illustration, not to scale", w=250):
    out = [rect(x, y, w, 52, fill=PAPER, stroke=INK, sw=1.4)]
    out.append(line(x, y + 28, x + w, y + 28, w=1.0))
    out.append(text(x + 10, y + 20, name, size=15, fill=INK, anchor="start", weight=600))
    out.append(text(x + 10, y + 45, note, size=13, fill=ZINC, anchor="start", weight=450))
    return "".join(out)


def callout(n, cx, cy, tx, ty):
    """Numbered circle at (cx, cy) with a leader to target (tx, ty)."""
    ang = math.atan2(ty - cy, tx - cx)
    sx, sy = cx + 17 * math.cos(ang), cy + 17 * math.sin(ang)
    return (line(sx, sy, tx, ty, stroke=INK, w=1.2)
            + circle(tx, ty, 3.2, fill=INK, sw=0)
            + circle(cx, cy, 17, fill=PAPER, stroke=INK, sw=1.6)
            + text(cx, cy + 6.5, str(n), size=17, fill=INK, weight=700))


def weld_symbol(tx, ty, kx, ky, ref_len=60, below=False):
    """Fillet weld symbol: arrow at (tx, ty), knee at (kx, ky), reference line to the right."""
    out = [line(kx, ky, tx, ty, stroke=INK, w=1.2), arrow_ink(tx, ty, tx - kx, ty - ky)]
    out.append(line(kx, ky, kx + ref_len, ky, stroke=INK, w=1.2))
    s = 13
    bx = kx + 18
    if below:
        out.append(poly([(bx, ky), (bx, ky + s), (bx + s, ky)], fill="none", stroke=INK, sw=1.3))
    else:
        out.append(poly([(bx, ky), (bx, ky - s), (bx + s, ky)], fill="none", stroke=INK, sw=1.3))
    return "".join(out)


def arrow_ink(x, y, dx, dy, size=10):
    n = math.hypot(dx, dy)
    ux, uy = dx / n, dy / n
    bx, by = x - ux * size, y - uy * size
    px, py = -uy * size * 0.32, ux * size * 0.32
    return poly([(x, y), (bx + px, by + py), (bx - px, by - py)], fill=INK, stroke=INK, sw=0.6)


# ---------------------------------------------------------------- drawings

def hero():
    s = Svg(1200, 430, "Ground screw with flange head, annotated with the four steps used to make it",
            "Side view of a ground screw: a punched flange plate, a laser-cut tube, a welded helix "
            "flight and a pointed tip. Numbered callouts: 1 laser tube cutting, 2 punching, "
            "3 robotic welding, 4 hot-dip galvanizing. Dimension letters L, B, D and P.")
    cy = 214
    s.add(centerline(84, cy, 1112, cy))
    # tube, tip, flange
    s.add(rect(134, cy - 34, 800, 68))
    s.add(poly([(934, cy - 34), (1064, cy), (934, cy + 34)]))
    s.add(rect(118, cy - 124, 16, 248))
    # bolt holes in the flange, hidden
    for yy in (cy - 98, cy - 84, cy + 84, cy + 98):
        s.add(line(118, yy, 134, yy, w=1.0, dash="5 4", cap="butt"))
    s.add(helix(612, 4, 76, cy, 66, 34))
    # weld at flange/tube joint
    s.add(weld_symbol(136, cy + 36, 196, cy + 96, ref_len=58, below=True))
    # dimensions
    s.add(dim_h(118, 1064, 392, "L", ext=[(118, cy + 124), (1064, cy)]))
    s.add(dim_v(cy - 124, cy + 124, 62, "B", ext=[(118, cy - 124), (118, cy + 124)], side="left"))
    s.add(dim_v(cy - 34, cy + 34, 300, "D", side="right", inside=True))
    s.add(dim_h(688, 764, cy - 92, "P", ext=[(688, cy - 66), (764, cy - 66)], label_dy=-10))
    # process callouts
    s.add(callout(1, 450, 96, 450, cy - 34))
    s.add(callout(2, 210, 56, 128, cy - 118))
    s.add(callout(3, 880, 96, 846, cy - 30))
    s.add(callout(4, 1010, 318, 990, cy + 18))
    s.add(title_block(926, 18, "Ground screw, flange head", w=258))
    return s.render()


def tie_rod():
    s = Svg(800, 440, "Formwork tie rod with wing nut",
            "Side view of a threaded formwork tie rod with a wing nut and bearing plate. "
            "Dimension letters L for length and d for thread size.")
    cy = 200
    s.add(centerline(36, cy, 728, cy))
    s.add(rect(60, cy - 18, 640, 36))
    s.add(line(60, cy - 13, 700, cy - 13, w=1.0))
    s.add(line(60, cy + 13, 700, cy + 13, w=1.0))
    s.add(thread_marks(66, 696, cy - 18, cy + 18))
    # bearing plate and wing nut
    s.add(rect(540, cy - 62, 14, 124))
    s.add(poly([(566, cy - 32), (600, cy - 32), (622, cy - 108), (546, cy - 108)]))
    s.add(poly([(546, cy + 108), (622, cy + 108), (600, cy + 32), (566, cy + 32)]))
    s.add(rect(554, cy - 32, 58, 64))
    s.add(dim_h(60, 700, 356, "L", ext=[(60, cy + 18), (700, cy + 18)]))
    s.add(dim_v(cy - 18, cy + 18, 30, "d", ext=[(60, cy - 18), (60, cy + 18)], side="left", inside=False))
    s.add(title_block(530, 378, "Formwork tie rod", w=250))
    return s.render()


def water_stop():
    s = Svg(800, 440, "Water-stop tie rod",
            "Side view of a tie rod threaded at both ends with a square water-stop plate welded "
            "at the middle. Dimension letters L, b for thread length, a for plate size and d.")
    cy = 200
    s.add(centerline(36, cy, 764, cy))
    s.add(rect(60, cy - 14, 680, 28))
    for x1, x2 in ((60, 210), (590, 740)):
        s.add(line(x1, cy - 10, x2, cy - 10, w=1.0))
        s.add(line(x1, cy + 10, x2, cy + 10, w=1.0))
        s.add(thread_marks(x1 + 6, x2 - 4, cy - 14, cy + 14, step=12, slant=6))
    s.add(rect(394, cy - 80, 12, 160))
    s.add(weld_symbol(392, cy - 16, 300, cy - 106, ref_len=60, below=False))
    s.add(dim_h(60, 740, 356, "L", ext=[(60, cy + 14), (740, cy + 14)]))
    s.add(dim_h(590, 740, cy - 56, "b", ext=[(590, cy - 14), (740, cy - 14)]))
    s.add(dim_v(cy - 80, cy + 80, 470, "a", ext=[(406, cy - 80), (406, cy + 80)], side="right"))
    s.add(dim_v(cy - 14, cy + 14, 30, "d", ext=[(60, cy - 14), (60, cy + 14)], side="left", inside=False))
    s.add(title_block(530, 378, "Water-stop tie rod", w=250))
    return s.render()


def waler_clamp():
    s = Svg(800, 440, "Waler clamp for double steel tubes",
            "Profile of a pressed steel clamp that sits over two parallel steel tubes, with a "
            "centre hole for the tie rod. Dimension letters D for tube diameter, s for tube spacing.")
    cy = 250
    r = 58
    lx, rx = 300, 500
    # walers as phantom lines
    for cx in (lx, rx):
        s.add(circle(cx, cy, r, stroke=ZINC, sw=1.3, dash="16 4 3 4 3 4"))
        s.add(centerline(cx - r - 14, cy, cx + r + 14, cy))
        s.add(centerline(cx, cy - r - 14, cx, cy + r + 14))
    # clamp profile: humps over each tube, centre dip at the rod
    t = 9
    outer = (f"M {lx - r - 26} {cy + 8} "
             f"C {lx - r - 26} {cy - r - 30}, {lx + r - 6} {cy - r - 30}, {lx + r + 8} {cy - 34} "
             f"L {400 - 18} {cy - 8} L {400 + 18} {cy - 8} "
             f"L {rx - r - 8} {cy - 34} "
             f"C {rx - r + 6} {cy - r - 30}, {rx + r + 26} {cy - r - 30}, {rx + r + 26} {cy + 8}")
    inner = (f"M {lx - r - 26 + t} {cy + 8} "
             f"C {lx - r - 26 + t} {cy - r - 30 + t + 6}, {lx + r - 10} {cy - r - 30 + t + 6}, {lx + r + 4} {cy - 34 + t} "
             f"L {400 - 20} {cy - 8 + t} L {400 + 20} {cy - 8 + t} "
             f"L {rx - r - 4} {cy - 34 + t} "
             f"C {rx - r + 10} {cy - r - 30 + t + 6}, {rx + r + 26 - t} {cy - r - 30 + t + 6}, {rx + r + 26 - t} {cy + 8}")
    s.add(path(outer, sw=2.4))
    s.add(path(inner, sw=1.6))
    s.add(line(lx - r - 26, cy + 8, lx - r - 26 + t, cy + 8, w=2.0))
    s.add(line(rx + r + 26, cy + 8, rx + r + 26 - t, cy + 8, w=2.0))
    # centre hole (hidden) and rod axis
    s.add(line(392, cy - 8, 392, cy + 1, w=1.0, dash="4 3", cap="butt"))
    s.add(line(408, cy - 8, 408, cy + 1, w=1.0, dash="4 3", cap="butt"))
    s.add(centerline(400, cy - 150, 400, cy + 90))
    s.add(dim_h(lx, rx, 376, "s", ext=[(lx, cy + r + 14), (rx, cy + r + 14)]))
    s.add(dim_h(lx - r, lx + r, 72, "D", ext=[(lx - r, cy - 6), (lx + r, cy - 40)]))
    s.add(title_block(530, 378, "Waler clamp", w=250))
    return s.render()


def pin_wedge():
    s = Svg(800, 440, "Pin and wedge for aluminium formwork",
            "Side view of a headed steel pin with a through slot near its end, and a tapered "
            "wedge plate. Dimension letters L, d and w.")
    cy = 200
    s.add(centerline(84, cy, 548, cy))
    s.add(rect(100, cy - 40, 36, 80, rx=6))
    s.add(rect(136, cy - 11, 384, 22))
    s.add(rect(440, cy - 7, 44, 14, fill=PAPER, sw=1.6, rx=3))
    s.add(poly([(612, 104), (652, 104), (644, 318), (620, 318)]))
    s.add(circle(632, 124, 6, fill=PAPER, sw=1.6))
    s.add(dim_h(100, 520, 362, "L", ext=[(100, cy + 40), (520, cy + 11)]))
    s.add(dim_v(cy - 11, cy + 11, 560, "d", ext=[(520, cy - 11), (520, cy + 11)], side="right", inside=False))
    s.add(dim_v(104, 318, 700, "w", ext=[(652, 104), (644, 318)], side="right"))
    s.add(title_block(24, 378, "Pin and wedge", w=230))
    return s.render()


def flat_tie():
    s = Svg(800, 440, "Flat tie for aluminium formwork",
            "Top view and edge view of a steel flat tie strip with two holes at each end. "
            "Dimension letters L, w, t and e.")
    s.add(rect(60, 160, 680, 44, rx=3))
    for hx in (92, 124, 676, 708):
        s.add(circle(hx, 182, 8, fill=PAPER, sw=1.6))
        s.add(centerline(hx, 144, hx, 220))
    s.add(centerline(40, 182, 760, 182))
    s.add(rect(60, 262, 680, 8, sw=1.8))
    s.add(dim_h(60, 740, 340, "L", ext=[(60, 270), (740, 270)]))
    s.add(dim_v(160, 204, 30, "w", ext=[(60, 160), (60, 204)], side="left"))
    s.add(dim_v(262, 270, 30, "t", ext=[(60, 262), (60, 270)], side="left", inside=False))
    s.add(dim_h(92, 124, 118, "e", ext=[(92, 152), (124, 152)], inside=False, label_dy=-12))
    s.add(title_block(530, 378, "Flat tie", w=250))
    return s.render()


def ground_screw_side(s, head):
    """Shared side view for ground screws. Returns x where the tube starts."""
    cy = 200
    s.add(centerline(30, cy, 580, cy))
    tube_x = 128
    s.add(rect(tube_x, cy - 24, 362, 48))
    s.add(poly([(490, cy - 24), (566, cy), (490, cy + 24)]))
    s.add(helix(318, 4, 40, cy, 46, 24, thickness=3.5))
    if head == "flange":
        s.add(rect(112, cy - 90, 16, 180))
    elif head == "u":
        s.add(rect(112, cy - 70, 16, 140))
        s.add(rect(36, cy - 70, 76, 140))
        s.add(circle(66, cy - 32, 7, fill=PAPER, sw=1.6))
        s.add(circle(66, cy + 32, 7, fill=PAPER, sw=1.6))
    elif head == "nut":
        s.add(rect(116, cy - 24, 12, 48))
        s.add(rect(80, cy - 30, 36, 60))
        s.add(line(80, cy - 11, 116, cy - 11, w=1.0))
        s.add(line(80, cy + 11, 116, cy + 11, w=1.0))
        s.add(line(80, cy - 7, 128, cy - 7, w=1.0, dash="4 3", cap="butt"))
        s.add(line(80, cy + 7, 128, cy + 7, w=1.0, dash="4 3", cap="butt"))
    s.add(dim_v(cy - 24, cy + 24, 230, "D", side="right"))
    s.add(dim_h(358, 398, cy - 72, "P", ext=[(358, cy - 46), (398, cy - 46)], inside=False, label_dy=-12))
    return cy


def ground_screw(head):
    names = {
        "flange": ("Ground screw, flange head", "a square flange plate with four bolt holes"),
        "u": ("Ground screw, U-head", "a U-shaped bracket for timber posts"),
        "nut": ("Ground screw, nut head", "a welded hex nut for bolting brackets or rails"),
    }
    name, head_desc = names[head]
    s = Svg(800, 440, name,
            f"Side view of a ground screw with {head_desc}, a helix flight and a pointed tip, "
            "plus an end view of the head. Dimension letters L, D and P.")
    cy = ground_screw_side(s, head)
    start = {"flange": 112, "u": 36, "nut": 80}[head]
    s.add(dim_h(start, 566, 356, "L", ext=[(start, cy + 90 if head == "flange" else cy + 70 if head == "u" else cy + 30), (566, cy)]))
    # end views
    ex, ey = 690, 200
    if head == "flange":
        s.add(rect(ex - 86, ey - 86, 172, 172))
        for dx in (-62, 62):
            for dy in (-62, 62):
                s.add(circle(ex + dx, ey + dy, 8, fill=PAPER, sw=1.6))
        s.add(circle(ex, ey, 24, stroke=INK, sw=1.2, dash="6 4"))
        s.add(dim_h(ex - 86, ex + 86, 318, "B", ext=[(ex - 86, ey + 86), (ex + 86, ey + 86)]))
    elif head == "u":
        s.add(path(f"M {ex-70} {ey-80} V {ey+70} H {ex+70} V {ey-80}", sw=2.4))
        s.add(path(f"M {ex-60} {ey-80} V {ey+60} H {ex+60} V {ey-80}", sw=1.6))
        s.add(line(ex - 70, ey - 80, ex - 60, ey - 80, w=2.0))
        s.add(line(ex + 60, ey - 80, ex + 70, ey - 80, w=2.0))
        s.add(dim_h(ex - 60, ex + 60, ey - 112, "W", ext=[(ex - 60, ey - 80), (ex + 60, ey - 80)]))
    elif head == "nut":
        pts = [(ex + 52 * math.cos(math.radians(a)), ey + 52 * math.sin(math.radians(a))) for a in range(0, 360, 60)]
        s.add(poly(pts))
        s.add(circle(ex, ey, 17, sw=1.8))
        s.add(path(f"M {ex+21} {ey} A 21 21 0 1 1 {ex} {ey-21}", sw=1.0))
        s.add(circle(ex, ey, 34, sw=1.2, dash="6 4"))
        s.add(centerline(ex - 70, ey, ex + 70, ey))
        s.add(centerline(ex, ey - 70, ex, ey + 70))
        s.add(line(ex + 15, ey - 15, ex + 64, ey - 96, stroke=BLUE, w=1.2))
        s.add(text(ex + 70, ey - 100, "M", anchor="start"))
    s.add(title_block(24, 378, name, w=270))
    return s.render()


# ---------------------------------------------------------------------------
# Part types for /what-we-make/ (public/drawings/types/). Generic shapes only:
# no sizes, no dimension figures, no customer's or other company's designs.
# The page captions them "Illustration, not to scale".
# ---------------------------------------------------------------------------

TOP = "#F7F8F9"
SIDE = "#E6EAED"
FRONT = "#D9DFE3"
HOLE = "#B9C2C9"
C30, S30 = math.cos(math.radians(30)), 0.5


class Iso:
    """Isometric projection: x runs right-down, z left-down, y up."""

    def __init__(self, ox, oy, k=1.0):
        self.ox, self.oy, self.k = ox, oy, k

    def p(self, x, y, z):
        return (self.ox + (x - z) * C30 * self.k, self.oy + (-y + (x + z) * S30) * self.k)

    def face(self, pts, fill, sw=2.0):
        return poly([self.p(*q) for q in pts], fill=fill, sw=sw)

    def box(self, x0, y0, z0, x1, y1, z1, sw=2.0):
        """Visible faces of an axis-aligned box: top (+y), right (+x), front (+z)."""
        return (self.face([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], TOP, sw)
                + self.face([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], SIDE, sw)
                + self.face([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], FRONT, sw))

    def ring(self, plane, c, r, n=36, stretch=0.0):
        """Points of a circle (or a slot when stretch > 0) lying in a face.
        plane 'y': in x-z (slot along x); 'x': in y-z (slot along z); 'z': in x-y (slot along x)."""
        pts = []
        for i in range(n):
            th = 2 * math.pi * i / n
            a, b = r * math.cos(th), r * math.sin(th)
            a += stretch if a > 0 else -stretch
            cx, cy, cz = c
            if plane == "y":
                pts.append((cx + a, cy, cz + b))
            elif plane == "x":
                pts.append((cx, cy + b, cz + a))
            else:
                pts.append((cx + a, cy + b, cz))
        return pts

    def hole(self, plane, c, r, stretch=0.0):
        return poly([self.p(*q) for q in self.ring(plane, c, r, stretch=stretch)], fill=HOLE, sw=1.5)


def type_svg(title, desc):
    return Svg(800, 500, title, desc)


def type_brackets():
    s = type_svg("Brackets and angles",
                 "An angle bracket with slotted holes and a U-bracket with round holes, "
                 "both bent from steel plate.")
    # Angle bracket
    a = Iso(250, 250, 1.0)
    t, W, H, D = 14, 190, 170, 120
    s.add(a.face([(0, 0, D), (W, 0, D), (W, t, D), (t, t, D), (t, H, D), (0, H, D)], FRONT))
    s.add(a.face([(0, H, 0), (t, H, 0), (t, H, D), (0, H, D)], TOP))
    s.add(a.face([(t, t, 0), (t, H, 0), (t, H, D), (t, t, D)], SIDE))
    s.add(a.face([(t, t, 0), (W, t, 0), (W, t, D), (t, t, D)], TOP))
    s.add(a.face([(W, 0, 0), (W, t, 0), (W, t, D), (W, 0, D)], SIDE))
    s.add(a.hole("y", (120, t, D / 2), 11, stretch=16))
    s.add(a.hole("x", (t, 108, 34), 10))
    s.add(a.hole("x", (t, 108, 86), 10))
    # U-bracket
    u = Iso(540, 215, 1.0)
    t, W, H, D = 12, 150, 150, 96
    s.add(u.face([(0, 0, D), (W, 0, D), (W, H, D), (W - t, H, D), (W - t, t, D), (t, t, D), (t, H, D), (0, H, D)], FRONT))
    s.add(u.face([(0, H, 0), (t, H, 0), (t, H, D), (0, H, D)], TOP))
    s.add(u.face([(t, t, 0), (t, H, 0), (t, H, D), (t, t, D)], SIDE))
    s.add(u.face([(t, t, 0), (W - t, t, 0), (W - t, t, D), (t, t, D)], TOP))
    s.add(u.face([(W - t, H, 0), (W, H, 0), (W, H, D), (W - t, H, D)], TOP))
    s.add(u.face([(W, 0, 0), (W, H, 0), (W, H, D), (W, 0, D)], SIDE))
    s.add(u.hole("x", (W, 104, D / 2), 10))
    s.add(u.hole("y", (W / 2, t, D / 2), 10))
    return s.render()


def type_clamps():
    s = type_svg("Clamps and pipe hangers",
                 "A two-part pipe clamp rolled from flat bar, bolted through its ears, "
                 "hanging from a threaded rod. The pipe is shown as a dashed circle.")
    cx, cy, R, t = 400, 300, 92, 13
    s.add(circle(cx, cy, R - 4, stroke=ZINC, sw=1.4, dash="10 6"))
    s.add(centerline(cx - 150, cy, cx + 150, cy))
    s.add(centerline(cx, cy - 135, cx, cy + 130))
    g = 9  # gap between the two halves at the ears
    for sgn in (-1, 1):
        y_ear = cy + sgn * g
        outer, inner = R + t, R
        if sgn < 0:
            d = (f"M {cx-outer-48} {y_ear} H {cx-outer} A {outer} {outer} 0 0 1 {cx+outer} {y_ear} "
                 f"H {cx+outer+48} V {y_ear-t} H {cx+inner+3} "
                 f"A {inner} {inner} 0 0 0 {cx-inner-3} {y_ear-t} H {cx-outer-48} Z")
        else:
            d = (f"M {cx-outer-48} {y_ear} H {cx-outer} A {outer} {outer} 0 0 0 {cx+outer} {y_ear} "
                 f"H {cx+outer+48} V {y_ear+t} H {cx+inner+3} "
                 f"A {inner} {inner} 0 0 1 {cx-inner-3} {y_ear+t} H {cx-outer-48} Z")
        s.add(path(d, fill=FRONT, sw=2.2))
    for bx in (cx - R - t - 24, cx + R + t + 24):
        s.add(rect(bx - 7, cy - g - t - 26, 14, 2 * (g + t) + 52, fill=SIDE, sw=1.6))
        s.add(rect(bx - 16, cy - g - t - 40, 32, 14, fill=TOP, sw=1.6))
        s.add(rect(bx - 16, cy + g + t + 26, 32, 14, fill=TOP, sw=1.6))
    # Hanger: threaded rod into a welded nut on top of the clamp
    top = cy - g - R - t
    s.add(rect(cx - 20, top - 22, 40, 22, fill=SIDE, sw=1.8))
    s.add(rect(cx - 8, 40, 16, top - 22 - 40, fill=TOP, sw=1.8))
    for y in range(50, int(top - 26), 10):
        s.add(line(cx - 8, y, cx + 8, y + 5, w=1.0))
    s.add(rect(cx - 22, 92, 44, 18, fill=SIDE, sw=1.6))
    return s.render()


def type_plates():
    s = type_svg("Base plates and embeds",
                 "A base plate with four holes, and an embed plate with headed studs "
                 "welded to its underside.")
    b = Iso(215, 270, 1.0)
    W, D, t = 210, 210, 16
    s.add(b.box(0, 0, 0, W, t, D))
    for x in (38, W - 38):
        for z in (38, D - 38):
            s.add(b.hole("y", (x, t, z), 12))
    s.add(b.hole("y", (W / 2, t, D / 2), 24))
    e = Iso(565, 215, 1.0)
    W, D, t = 190, 150, 14
    studs = [(40, 35), (W - 40, 35), (40, D - 35), (W - 40, D - 35)]
    for x, z in studs:  # studs hang below the plate; draw them first
        top, bot = e.p(x, 0, z), e.p(x, -120, z)
        r = 9
        s.add(rect(top[0] - r, top[1], 2 * r, bot[1] - top[1], fill=SIDE, sw=1.6))
        s.add(path(f"M {bot[0]-r} {bot[1]} A {r} {r*0.55} 0 0 0 {bot[0]+r} {bot[1]}", fill=SIDE, sw=1.6))
        hy = bot[1] + 2
        s.add(f'<ellipse cx="{bot[0]:.1f}" cy="{hy:.1f}" rx="{r+8}" ry="{(r+8)*0.5:.1f}" fill="{FRONT}" stroke="{INK}" stroke-width="1.6"/>')
    s.add(e.box(0, 0, 0, W, t, D))
    s.shift = (-8, -95)
    return s.render()


def type_frames():
    s = type_svg("Welded frames",
                 "A rectangular frame of square tube with a cross member, welded at the corners.")
    f = Iso(330, 175, 1.0)
    W, D, a = 330, 230, 26
    s.add(f.box(0, 0, 0, W, a, a))            # back rail
    s.add(f.box(0, 0, a, a, a, D - a))        # left rail
    s.add(f.box(W / 2 - a / 2, 0, a, W / 2 + a / 2, a, D - a))  # cross member
    s.add(f.box(W - a, 0, a, W, a, D - a))    # right rail
    s.add(f.box(0, 0, D - a, W, a, D))        # front rail
    # Weld beads at the front corners
    for x in (a, W - a, W / 2 - a / 2, W / 2 + a / 2):
        px, py = f.p(x, a, D - a)
        s.add(path(f"M {px-5} {py+3} q 5 -6 10 0", sw=1.3))
    s.shift = (25, -60)
    return s.render()


def type_threaded():
    s = type_svg("Threaded rods and parts",
                 "A rod with rolled threads at both ends and a nut and washer, "
                 "and a U-bolt with two nuts.")
    y, r = 170, 13
    x0, x1 = 90, 710
    s.add(rect(x0, y - r, x1 - x0, 2 * r, fill=TOP, sw=2.0))
    s.add(thread_marks(x0, x0 + 170, y - r, y + r))
    s.add(thread_marks(x1 - 170, x1, y - r, y + r))
    s.add(centerline(x0 - 30, y, x1 + 30, y))
    s.add(rect(x1 - 120, y - 34, 34, 68, fill=SIDE, sw=1.8))
    s.add(line(x1 - 120, y - 15, x1 - 86, y - 15, w=1.0))
    s.add(line(x1 - 120, y + 15, x1 - 86, y + 15, w=1.0))
    s.add(rect(x1 - 130, y - 40, 10, 80, fill=FRONT, sw=1.6))
    # U-bolt
    cx, top, R, leg = 400, 262, 70, 205
    s.add(path(f"M {cx-R-r} {top+leg} V {top+R} A {R+r} {R+r} 0 0 1 {cx+R+r} {top+R} V {top+leg} "
               f"H {cx+R-r} V {top+R} A {R-r} {R-r} 0 0 0 {cx-R+r} {top+R} V {top+leg} Z", fill=TOP, sw=2.0))
    for lx in (cx - R, cx + R):
        for ty in range(int(top + leg - 84), int(top + leg - 6), 10):
            s.add(line(lx - r + 1.5, ty, lx + r - 1.5, ty + 5, w=1.0))
        s.add(rect(lx - 26, top + leg - 112, 52, 28, fill=SIDE, sw=1.8))
    return s.render()


def type_tubes():
    s = type_svg("Tube assemblies",
                 "A bent steel tube with welded tabs and a flattened, drilled end.")
    r = 20       # tube radius on the drawing
    R = 90       # bend radius
    y, x0, xb = 330, 120, 470
    cxb, cyb = xb, y - R
    s.add(path(f"M {x0} {y-r} H {xb} A {R-r} {R-r} 0 0 0 {xb+R-r} {cyb} V 80 "
               f"H {xb+R+r} V {cyb} A {R+r} {R+r} 0 0 1 {xb} {y+r} H {x0} Z", fill=TOP, sw=2.2))
    s.add(path(f"M {x0} {y} H {xb} A {R} {R} 0 0 0 {xb+R} {cyb} V 60", stroke=ZINC, sw=1.1, dash="22 5 3 5"))
    # Flattened, drilled end on the left
    s.add(path(f"M {x0} {y-r} L {x0-40} {y-r-8} H {x0-110} V {y+r+8} H {x0-40} L {x0} {y+r}", fill=FRONT, sw=2.0))
    s.add(circle(x0 - 72, y, 11, fill=HOLE, sw=1.5))
    # Welded tabs with holes
    for tx in (230, 360):
        s.add(rect(tx - 26, y + r, 52, 64, fill=SIDE, sw=1.8))
        s.add(circle(tx, y + r + 38, 10, fill=HOLE, sw=1.5))
        s.add(path(f"M {tx-30} {y+r+2} q 4 -5 8 0 q 4 -5 8 0", sw=1.2))
        s.add(path(f"M {tx+14} {y+r+2} q 4 -5 8 0 q 4 -5 8 0", sw=1.2))
    s.add(rect(xb + R - r - 6, 70, 2 * r + 12, 10, fill=FRONT, sw=1.6))
    s.shift = (92, 10)
    return s.render()


PART_TYPES = {
    "brackets-angles.svg": type_brackets,
    "clamps-pipe-hangers.svg": type_clamps,
    "base-plates-embeds.svg": type_plates,
    "welded-frames.svg": type_frames,
    "threaded-rods.svg": type_threaded,
    "tube-assemblies.svg": type_tubes,
}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    # The home page no longer uses the annotated hero drawing; hero() is kept
    # in case a drawing is wanted again (write it to HERO to use it).
    # The example products (tie rods, ground screws and so on) were taken
    # offline on 15 Dec 2026: their drawings are no longer published. The
    # functions stay for reference; pass --examples to write them again.
    import sys
    files = {} if "--examples" not in sys.argv else {
        "tie-rod.svg": tie_rod(),
        "water-stop-tie-rod.svg": water_stop(),
        "waler-clamp.svg": waler_clamp(),
        "pin-wedge.svg": pin_wedge(),
        "flat-tie.svg": flat_tie(),
        "ground-screw-flange.svg": ground_screw("flange"),
        "ground-screw-u-head.svg": ground_screw("u"),
        "ground-screw-nut-head.svg": ground_screw("nut"),
    }
    for name, svg in files.items():
        (OUT / name).write_text(svg, encoding="utf-8", newline="\n")
    types = OUT / "types"
    types.mkdir(exist_ok=True)
    for name, make in PART_TYPES.items():
        (types / name).write_text(make(), encoding="utf-8", newline="\n")
    print("wrote", len(files), "drawings and", len(PART_TYPES), "part type drawings")


if __name__ == "__main__":
    main()
