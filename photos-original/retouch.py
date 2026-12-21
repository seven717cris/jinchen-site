"""Make retouched copies of owner originals that tools/photos.py can't clean
(it has no clone or blur mode). Input and output stay in photos-original/,
which git ignores except for this script. Keep customer, brand and factory
names out of it: it is in the repository. Coordinates are pixels of the
upright original (2576 long side; 2302 for the owner's AI-retouched copies).
Usage: python retouch.py [name ...]
"""
import sys
import numpy as np
from PIL import Image, ImageOps, ImageFilter

SRC = 'photos-original/'


def load(name):
    return ImageOps.exif_transpose(Image.open(SRC + name)).convert('RGB')


def feather_paste(dst, patch, box, f=6):
    """Paste patch at box with a soft edge of f pixels."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    m = np.ones((h, w), np.float32)
    for i in range(f):
        a = (i + 1) / (f + 1)
        m[i, :] = np.minimum(m[i, :], a); m[h - 1 - i, :] = np.minimum(m[h - 1 - i, :], a)
        m[:, i] = np.minimum(m[:, i], a); m[:, w - 1 - i] = np.minimum(m[:, w - 1 - i], a)
    base = np.asarray(dst.crop(box), np.float32)
    p = np.asarray(patch, np.float32)
    out = base * (1 - m[..., None]) + p * m[..., None]
    dst.paste(Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)), (x0, y0))


def clone(im, box, dx, dy, f=6):
    """Cover box with the pixels at box shifted by (dx, dy)."""
    x0, y0, x1, y1 = box
    patch = im.crop((x0 + dx, y0 + dy, x1 + dx, y1 + dy))
    feather_paste(im, patch, box, f)


def match(im, box, ref):
    """Shift box's mean colour to that of ref, fading out over its top rows."""
    x0, y0, x1, y1 = box
    a = np.asarray(im.crop(box), np.float32)
    r = np.asarray(im.crop(ref), np.float32)
    d = r.reshape(-1, 3).mean(0) - a.reshape(-1, 3).mean(0)
    g = np.ones((y1 - y0, 1, 1), np.float32)
    im.paste(Image.fromarray(np.clip(a + d * g, 0, 255).astype(np.uint8)), (x0, y0))


def shade(im, box, k):
    """Darken box by k at its top row, fading to nothing at its bottom row."""
    x0, y0, x1, y1 = box
    a = np.asarray(im.crop(box), np.float32)
    g = np.linspace(k, 1.0, y1 - y0, dtype=np.float32)[:, None, None]
    im.paste(Image.fromarray(np.clip(a * g, 0, 255).astype(np.uint8)), (x0, y0))


def blur(im, box, r, f=4):
    x0, y0, x1, y1 = box
    region = im.crop((x0 - 3 * r, y0 - 3 * r, x1 + 3 * r, y1 + 3 * r)).filter(ImageFilter.GaussianBlur(r))
    region = region.crop((3 * r, 3 * r, 3 * r + x1 - x0, 3 * r + y1 - y0))
    feather_paste(im, region, box, f)


def blur_poly(im, pts, r):
    """Blur inside a polygon with a soft edge."""
    from PIL import ImageDraw
    mask = Image.new('L', im.size, 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(3))
    im.paste(im.filter(ImageFilter.GaussianBlur(r)), (0, 0), mask)


def clone_poly(im, pts, dx, dy, f=6):
    """Inside a polygon, put the pixels at (x + dx, y + dy), with a soft edge
    of about f pixels."""
    from PIL import ImageDraw
    mask = Image.new('L', im.size, 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    if f:
        mask = mask.filter(ImageFilter.GaussianBlur(f / 2))
    shifted = im.transform(im.size, Image.AFFINE, (1, 0, dx, 0, 1, dy))
    im.paste(shifted, (0, 0), mask)


def inpaint_lines(im, box, kind, thresh, size=9, grow=1, radius=4, keep=None, only=None):
    """Paint out thin lines (mesh wires, poles) inside box. kind 'light' finds
    lines brighter than what is around them, 'dark' darker ones; thresh is how
    much brighter or darker. keep: polygons inside box left untouched; only:
    polygons outside which nothing changes. OpenCV fills from the pixels round
    each line (Telea)."""
    import cv2
    from PIL import ImageDraw
    x0, y0, x1, y1 = box
    a = np.asarray(im)
    crop = a[y0:y1, x0:x1]
    g = cv2.cvtColor(crop, cv2.COLOR_RGB2GRAY)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (size, size))
    op = cv2.MORPH_TOPHAT if kind == 'light' else cv2.MORPH_BLACKHAT
    m = (cv2.morphologyEx(g, op, k) > thresh).astype(np.uint8) * 255
    if grow:
        m = cv2.dilate(m, np.ones((2 * grow + 1, 2 * grow + 1), np.uint8))
    lim = Image.new('L', (x1 - x0, y1 - y0), 0 if only else 255)
    d = ImageDraw.Draw(lim)
    for poly in only or []:
        d.polygon([(x - x0, y - y0) for x, y in poly], fill=255)
    for poly in keep or []:
        d.polygon([(x - x0, y - y0) for x, y in poly], fill=0)
    m = np.minimum(m, np.asarray(lim))
    out = cv2.inpaint(np.ascontiguousarray(crop), m, radius, cv2.INPAINT_TELEA)
    b = a.copy()
    b[y0:y1, x0:x1] = out
    im.paste(Image.fromarray(b))
    return int((m > 0).sum())


def fill_poly(im, pts, radius=6):
    """Paint out a polygon from the pixels round it (OpenCV Telea). For small
    areas only."""
    import cv2
    from PIL import ImageDraw
    mask = Image.new('L', im.size, 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    a = cv2.inpaint(np.ascontiguousarray(np.asarray(im)), np.asarray(mask), radius, cv2.INPAINT_TELEA)
    im.paste(Image.fromarray(a))




def img_0035():
    """Two red scissor lifts in front of the far wall (x 698-888, y 1266-1326)."""
    im = load('IMG_0035.jpeg')
    # Upper part: the bar stack behind continues down (copy the layers above).
    clone(im, (702, 1264, 890, 1300), 0, -36, 3)
    # Lower part: bare floor, copied from clean floor below and to the right
    # (straight below the lifts is the front tube pile).
    clone(im, (702, 1296, 890, 1332), 100, 40, 3)
    match(im, (702, 1300, 890, 1332), (800, 1325, 880, 1332))
    # Soft contact shadow under the new bottom layer of bars.
    shade(im, (704, 1297, 888, 1306), 0.72)
    im.save(SRC + 'IMG_0035-retouched.png')


def clone_mask(im, region, dy, test, grow=5):
    """Inside region, replace the pixels that pass test (and a margin of grow
    pixels round them) with the pixels dy rows lower, soft-edged."""
    x0, y0, x1, y1 = region
    a = np.asarray(im, np.float32)
    r = a[y0:y1, x0:x1]
    m = Image.fromarray((test(r[..., 0], r[..., 1], r[..., 2]) * 255).astype(np.uint8))
    m = m.filter(ImageFilter.MaxFilter(2 * grow + 1)).filter(ImageFilter.GaussianBlur(2))
    m = np.asarray(m, np.float32)[..., None] / 255
    src = a[y0 + dy:y1 + dy, x0:x1]
    a[y0:y1, x0:x1] = r * (1 - m) + src * m
    im.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)))


def img_9228():
    """View from the office window: a ceiling light strip and other indoor
    reflections in the glass. Signs on far buildings and the building site
    stay as they are (owner, 20 Dec 2026: no masking)."""
    im = load('IMG_9228.jpeg')
    lamp = lambda R, G, B: ((R + G) / 2 - B > 25) & (R > 170)
    # Light strip across the tower, the sky and the next building top
    # (x 430-775, y 787-827); the facade and sky 45 rows lower fill it.
    # Right of x 752 only below y 805, so the sign on that building's top
    # corner (x 757-781, y 782-806) stays.
    clone_mask(im, (428, 776, 752, 840), 45, lamp)
    clone_mask(im, (752, 805, 800, 840), 45, lamp, grow=3)
    # Short second strip on the tower (x 432-476, y 955-966).
    clone_mask(im, (428, 948, 500, 975), 26, lamp)
    # Tip of the second strip, white rather than yellow.
    clone(im, (466, 950, 494, 970), 0, 26, 3)
    # Two more reflections in the glass: a round blue-gray shape on the tower
    # and a dark arch over the trees and the hoarding.
    clone(im, (462, 1342, 534, 1426), 0, -82, 4)
    clone(im, (806, 1468, 874, 1552), 66, 0, 4)
    # A blue screen reflected in the window over the hoarding.
    clone(im, (1314, 1490, 1356, 1534), -46, 0, 4)
    # A small oval ceiling light reflected in the sky.
    clone(im, (596, 716, 652, 746), 64, 0, 6)
    im.save(SRC + 'IMG_9228-retouched.png')




def img_0031():
    """Tube bender: an orange wire mesh panel on a post at the left edge and a
    rag on the floor, so the crop can take in the whole machine. The floor
    writing stays a 'clean' box in tools/photos.config.json."""
    im = load('IMG_0031.jpeg')
    # Rag on the floor left of the foot switch: clean floor 120 px right.
    clone_poly(im, [(56, 1374), (170, 1374), (170, 1446), (56, 1446)], 120, 0, 10)
    # Mesh panel on a post (x 0-65): the stock rack and the floor just to the
    # right continue over the part inside the crop (from x 40). Below the rack
    # the floor comes from below the foot switch, then from right of it
    # (x 238-282, above its cable).
    clone_poly(im, [(34, 925), (66, 925), (66, 1446), (34, 1446)], 30, 0, 4)
    clone_poly(im, [(34, 1596), (82, 1596), (82, 1670), (34, 1670)], 100, 0, 6)
    clone_poly(im, [(34, 1530), (82, 1530), (82, 1602), (34, 1602)], 0, 68, 6)
    clone_poly(im, [(34, 1440), (82, 1440), (82, 1536), (34, 1536)], 200, 0, 6)
    im.save(SRC + 'IMG_0031-retouched.png')






def img_0034():
    """Factory building from the yard: electric scooters (vehicle plates) in a
    shed at the far left, two red scissor lifts at the far wall, and loose
    items on the floor by the column at the bottom right edge of the crop."""
    im = load('IMG_0034.jpeg')
    # Scooters (x 193-367, y 1452-1562): the stillage of black tube beside
    # them (x 372-480) is repeated twice to its left, as a row of three.
    clone_poly(im, [(264, 1401), (374, 1401), (374, 1594), (264, 1594)], 108, 0, 2)
    clone_poly(im, [(156, 1401), (266, 1401), (266, 1594), (156, 1594)], 216, 0, 2)
    # Lifts (x 1188-1372, y 1453-1511): the lower layers of the steel beam
    # stack behind them carry on down to the floor, then the floor below.
    clone_poly(im, [(1192, 1446), (1382, 1446), (1382, 1474), (1192, 1474)], 0, -26, 3)
    clone_poly(im, [(1192, 1472), (1382, 1472), (1382, 1498), (1192, 1498)], 0, -26, 3)
    clone_poly(im, [(1186, 1494), (1382, 1494), (1382, 1518), (1186, 1518)], 0, 24, 4)
    # A stack of dark grating and part of an old machine on the floor left of
    # the column (x 1385-1600, y 1530-1600): plain floor just left of them
    # (x 1240-1358, right of the black tube ends), twice.
    clone_poly(im, [(1376, 1526), (1494, 1526), (1494, 1608), (1376, 1608)], -136, 0, 12)
    clone_poly(im, [(1488, 1526), (1604, 1526), (1604, 1608), (1488, 1608)], -248, 0, 12)
    im.save(SRC + 'IMG_0034-retouched.png')


def fill_v(im, box, rows=4, smooth=9, grain=1.5, seed=1, bottom_k=None):
    """Paint a flat surface (a machine's painted plate) over box: per column,
    a straight blend from the colour just above box to the colour just below
    it, or, with bottom_k (r, g, b), to the colour above times bottom_k (when
    what is below is not the same surface). Each edge is the mean of a few
    rows, smoothed along x, so one noisy row leaves no streaks; a little grain
    keeps it from looking flat."""
    import cv2
    x0, y0, x1, y1 = box
    a = np.asarray(im).astype(np.float32)
    top = cv2.GaussianBlur(a[y0 - rows:y0, x0:x1].mean(0)[None], (0, 0), smooth)[0]
    bot = cv2.GaussianBlur(a[y1:y1 + rows, x0:x1].mean(0)[None], (0, 0), smooth)[0]
    if bottom_k is not None:
        bot = top * np.array(bottom_k, np.float32)
    t = ((np.arange(y1 - y0, dtype=np.float32) + 0.5) / (y1 - y0))[:, None, None]
    patch = top[None] * (1 - t) + bot[None] * t
    patch += np.random.default_rng(seed).normal(0, grain, patch.shape[:2])[..., None]
    b = a.copy()
    b[y0:y1, x0:x1] = patch
    im.paste(Image.fromarray(np.clip(b, 0, 255).astype(np.uint8)))


def fill_cols(im, box, rows, k_bottom=1.0, smooth=2, grain=2.0, seed=2, colour=None):
    """Carry each column down through box from the median colour of rows
    (y0, y1) above it (or one colour for all), fading to k_bottom times that
    colour at the bottom: plates or a dark gap standing behind something that
    is painted out. A faint vertical grain per column, like rolled plate."""
    import cv2
    x0, y0, x1, y1 = box
    a = np.asarray(im).astype(np.float32)
    if colour is None:
        top = np.median(a[rows[0]:rows[1], x0:x1], axis=0)
        top = cv2.GaussianBlur(top[None], (0, 0), smooth)[0]
    else:
        top = np.tile(np.asarray(colour, np.float32), (x1 - x0, 1))
    k = np.linspace(1.0, k_bottom, y1 - y0, dtype=np.float32)[:, None, None]
    patch = top[None] * k
    rng = np.random.default_rng(seed)
    streak = cv2.GaussianBlur(rng.normal(0, 1, (1, x1 - x0)).astype(np.float32), (0, 0), 1.2)[0]
    patch += (grain * 0.8 * streak)[None, :, None]
    patch += rng.normal(0, grain, patch.shape[:2])[..., None]
    b = a.copy()
    b[y0:y1, x0:x1] = patch
    im.paste(Image.fromarray(np.clip(b, 0, 255).astype(np.uint8)))


def poisson_clone(im, pts, dx, dy):
    """Cover a polygon with the texture at (x + dx, y + dy), its light and
    colour blended into the pixels round the polygon (OpenCV seamlessClone),
    so no edge shows."""
    import cv2
    from PIL import ImageDraw
    a = np.array(im)
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    x0, y0, x1, y1 = min(xs) - 2, min(ys) - 2, max(xs) + 3, max(ys) + 3
    src = np.ascontiguousarray(a[y0 + dy:y1 + dy, x0 + dx:x1 + dx])
    mask = Image.new('L', (x1 - x0, y1 - y0), 0)
    ImageDraw.Draw(mask).polygon([(x - x0, y - y0) for x, y in pts], fill=255)
    out = cv2.seamlessClone(src, a, np.asarray(mask), ((x0 + x1) // 2, (y0 + y1) // 2), cv2.NORMAL_CLONE)
    im.paste(Image.fromarray(out))




def clone_floor(im, pts, dx, dy, keep, min_keep=0, grow=2, sigma=30, f=12):
    """Cover a polygon on a floor with the floor texture at (x + dx, y + dy).
    Its light and colour come from the floor round it: an average of the
    floor pixels near each point, weighted by distance (normalized Gaussian),
    leaving out the polygon and whatever passes keep(R, G, B) in blobs of at
    least min_keep pixels (hoses, cables), so they don't tint the patch;
    those kept pixels stay in front."""
    import cv2
    from PIL import ImageDraw
    a = np.asarray(im).astype(np.float32)
    ai = a.astype(np.int16)
    k = keep(ai[..., 0], ai[..., 1], ai[..., 2]).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(k, 8)
    big = np.zeros(n, np.uint8)
    big[1:] = stats[1:, cv2.CC_STAT_AREA] >= min_keep
    k = big[lab]
    m = Image.new('L', im.size, 0)
    ImageDraw.Draw(m).polygon(pts, fill=255)
    poly = np.asarray(m) > 0
    bad = cv2.dilate(k, np.ones((9, 9), np.uint8)).astype(bool)
    def tone(img, valid):
        # Several widths mixed: the narrow one rules near the edge, the wider
        # ones reach the middle of a large area.
        v = valid.astype(np.float32)
        num = np.zeros_like(img); den = np.zeros(v.shape, np.float32)
        for sg, wt in ((sigma, 1.0), (sigma * 3, 0.2), (sigma * 8, 0.05)):
            num += wt * cv2.GaussianBlur(img * v[..., None], (0, 0), sg)
            den += wt * cv2.GaussianBlur(v, (0, 0), sg)
        return num / np.maximum(den, 1e-6)[..., None]
    M = np.float32([[1, 0, -dx], [0, 1, -dy]])
    shift = lambda x, flags=cv2.INTER_NEAREST: cv2.warpAffine(x, M, im.size, flags=flags, borderMode=cv2.BORDER_REFLECT)
    src = shift(a)
    src_ok = shift((~bad).astype(np.uint8)).astype(bool)
    dst_tone = tone(a, ~poly & ~bad)
    src_tone = tone(src, src_ok)
    patch = src - src_tone + dst_tone
    w = np.asarray(m.filter(ImageFilter.GaussianBlur(f / 2)), np.float32)[..., None] / 255
    front = cv2.GaussianBlur(cv2.dilate(k, np.ones((2 * grow + 1, 2 * grow + 1), np.uint8)).astype(np.float32), (0, 0), 1.0)[..., None]
    w = w * (1 - front)
    out = a * (1 - w) + patch * w
    im.paste(Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)))


def cable(im, pts, width, colour=(22, 22, 22)):
    """Draw a cable (anti-aliased polyline) back where painting out cut it."""
    import cv2
    a = np.array(im)
    cv2.polylines(a, [np.array(pts, np.int32)], False, colour, width, cv2.LINE_AA)
    im.paste(Image.fromarray(a))
def even_tone(im, pts, box, left, right, dark=150, sigma=8):
    """Give a patched polygon the light and colour of the wall either side of
    it, keeping its texture: per row, a straight ramp from the mean colour of
    the columns left = (x0, x1) to that of right = (x0, x1) replaces the
    patch's own smoothed colour. box (x0, y0, x1, y1) holds the polygon.
    Pixels darker than dark (mean of R, G, B) don't count (pipes, machines);
    a row with no such wall on one side takes that side's colour from the
    nearest rows."""
    import cv2
    from PIL import ImageDraw
    x0, y0, x1, y1 = box
    a = np.asarray(im).astype(np.float32)
    rows = np.arange(y1 - y0)

    def side(c0, c1):
        s = a[y0:y1, c0:c1]
        ok = s.mean(2) > dark
        n = ok.sum(1)
        val = (s * ok[..., None]).sum(1) / np.maximum(n, 1)[:, None]
        good = n > 0
        for c in range(3):
            val[:, c] = np.interp(rows, rows[good], val[good, c])
        return cv2.GaussianBlur(val[:, None, :], (0, 0), sigma)[:, 0, :]

    lv, rv = side(*left), side(*right)
    lx, rx = (left[0] + left[1] - 1) / 2, (right[0] + right[1] - 1) / 2
    t = np.clip((np.arange(x0, x1) - lx) / (rx - lx), 0, 1)
    target = lv[:, None, :] + (rv - lv)[:, None, :] * t[None, :, None]
    mask = Image.new('L', im.size, 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    m = (np.asarray(mask)[y0:y1, x0:x1] > 0).astype(np.float32)
    crop = a[y0:y1, x0:x1]
    # The patch's own smoothed colour, from patch pixels only.
    own = cv2.GaussianBlur(crop * m[..., None], (0, 0), sigma) / np.maximum(cv2.GaussianBlur(m, (0, 0), sigma), 1e-3)[..., None]
    out = crop + (target - own) * m[..., None]
    b = a.copy()
    b[y0:y1, x0:x1] = out
    im.paste(Image.fromarray(np.clip(b, 0, 255).astype(np.uint8)))


def shear_brake_gemini():
    """Plate shear and press brake, the owner's AI-retouched copy of IMG_0032
    (Gemini, 2302 x 1728, owner 20 Dec 2026). Each machine is cropped on its
    own (tools/photos.config.json); this paints out what would show at the
    crop edges."""
    im = load('shear-press-brake-gemini.jpg')
    # Plate shear, left end: a rack of punched parts (x 183-296, y 1033-1340)
    # in front of the shear's electrical cabinet; the shear's blue bed starts
    # at x 293. Behind the rack the gap under the cabinet is dark: the dark
    # plates above it (y 990-1012) carry on down to the floor (fill_cols),
    # getting darker; the floor 118 px to the left continues in front, blended
    # into the floor round it (poisson_clone). The cable that ran down behind
    # the rack's right post is drawn again, joining the part still on the
    # floor.
    fill_cols(im, (183, 1036, 239, 1256), (1016, 1032), 0.75)
    dark = np.asarray(im)[1016:1032, 200:236].reshape(-1, 3).mean(0)
    fill_cols(im, (239, 1044, 293, 1256), None, 0.75, colour=dark)
    poisson_clone(im, [(178, 1248), (293, 1248), (293, 1338), (262, 1338), (262, 1360), (178, 1360)], -118, 0)
    cable(im, [(218, 1050), (228, 1130), (242, 1210), (255, 1280), (266, 1344)], 4)
    # Plate shear, top: a punched perforated strip on the wall (x 586-644,
    # down to the top panel at y 792) and a wire mesh panel beside the right
    # cylinder (x 1002-1101 and 1178-1212, y 735-830), both things the crops
    # keep out (AGENTS.md 5c). The strip (and its edge to x 647 above the
    # pipe's bend): wall 70 px right down to the blue
    # pipe (y 764), below it the wall just painted, 60 px higher; then the
    # light and colour of the wall either side, row by row. The mesh:
    # wall 60 px higher left of the cylinder (above the bracket and pipes),
    # wall 42 px right beside it (above the cylinder's base plate).
    clone_poly(im, [(582, 590), (650, 590), (650, 758), (641, 758), (641, 766), (582, 766)], 70, 0, 3)
    clone_poly(im, [(582, 760), (641, 760), (641, 793), (582, 793)], 0, -60, 3)
    even_tone(im, [(578, 600), (654, 600), (654, 758), (578, 758)], (578, 600, 655, 759), (562, 577), (656, 671))
    clone_poly(im, [(640, 750), (650, 750), (650, 765), (640, 765)], 0, -40, 2)  # strip edge above the pipe end
    clone_poly(im, [(998, 730), (1102, 730), (1102, 797), (1002, 797), (1002, 765), (998, 765)], 0, -60, 3)
    clone_poly(im, [(1177, 730), (1214, 730), (1214, 832), (1196, 832), (1196, 806), (1177, 806)], 42, 0, 3)
    # Plate shear, a small open white carton on the table (x 952-1020,
    # y 1120-1158): the blade-slot row behind it repeats every 61-63 px, so
    # its left half comes from one slot to the left, its right half from one
    # slot to the right above the table (a flat plate lies further right on
    # the table) and from the cleaned table to the left below.
    clone_poly(im, [(949, 1116), (987, 1116), (987, 1163), (949, 1163)], -63, 0, 3)
    clone_poly(im, [(985, 1116), (1024, 1116), (1024, 1138), (985, 1138)], 61, 0, 3)
    clone_poly(im, [(985, 1136), (1024, 1136), (1024, 1163), (985, 1163)], -70, 0, 3)
    # Plate shear, right end (crop edge at x 1312): a plank, papers, a cloth,
    # dark clutter and the edge of a blue sheet beside the machine. The shear's
    # top panel ends at x 1253 (down to y 1113), its bed top plate at x 1294
    # (y 1173-1198); below that the bed's front face slants in (x 1283 at
    # y 1200, 1263 at y 1350). Wall from 400 px higher fills the space down to the
    # floor line (y 1266), the floor 60 px right and 110 px lower (clear of
    # the shear's foot screws) the rest.
    leg = lambda y: round(1283 - (y - 1200) * 0.133)
    clone_poly(im, [(1256, 850), (1332, 850), (1332, 1268), (leg(1268), 1268), (leg(1199), 1199),
                    (1295, 1199), (1295, 1172), (1256, 1172)], 0, -400, 3)
    clone_poly(im, [(leg(1262), 1262), (1332, 1262), (1332, 1346), (leg(1346), 1346)], 60, 110, 4)
    # Press brake, left end (crop edge at x 1395): a controller box with a
    # screen, a cloth, a wire basket and a pallet against the left frame
    # (x 1420-1477, which runs straight down to y 1312) and the blue sheet
    # beside it. The frame face becomes plain blue again (fill_v, from its
    # clean face at y 980 to its bottom), the space left of it wall from 400
    # px higher and floor from 70 px lower.
    fill_v(im, (1421, 984, 1477, 1306), bottom_k=(0.5, 0.8, 0.83))
    clone_poly(im, [(1380, 955), (1421, 955), (1421, 1268), (1380, 1268)], 0, -400, 3)
    clone_poly(im, [(1380, 1262), (1421, 1262), (1421, 1340), (1380, 1340)], 0, 70, 4)
    im.save(SRC + 'shear-press-brake-gemini-retouched.png')


def spot_gemini():
    """Spot welder, the owner's AI-retouched copy of IMG_0030 (Gemini, 1728
    x 2302, owner 20 Dec 2026): the woven sack with a barcode label on the
    floor behind the coiled red hose. The garbled writing on the controller
    is a 'fill' clean box in tools/photos.config.json."""
    im = load('spot-welder-gemini.jpg')
    # Outline with 15-25 px of floor round the sack and its shadow, down to
    # y 1888 between the hose coils.
    sack = [(1012, 1676), (1036, 1628), (1106, 1588), (1192, 1580), (1272, 1590),
            (1336, 1660), (1384, 1686), (1412, 1724), (1404, 1766), (1364, 1812),
            (1314, 1858), (1240, 1888), (1140, 1888), (1080, 1862), (1030, 1830),
            (996, 1752)]
    # Kept in front: the hoses (saturated red only, so the sack's brown
    # fringe between the coils goes) and the black cable at the left (x < 1000,
    # left of the sack's dark opening).
    left = np.arange(im.size[0])[None, :] < 1000
    front = lambda R, G, B: ((R > 120) & (R > G * 1.9) & (R > B * 1.9)) | (((R + G + B) < 150) & left)
    # Floor texture from 365 px lower (clear of the hose), blended into the
    # floor round the sack.
    clone_floor(im, sack, 0, 365, front, min_keep=400)
    im.save(SRC + 'spot-welder-gemini-retouched.png')


def bar_fill(im, pts, width, grain=2.0, seed=6):
    """Paint out one thin straight or bent bar (a ladder rail or rung): each
    pixel on it takes the blend of the two pixels just beside the bar,
    across it, so lines behind the bar (door frames, wall streaks) carry on
    through it; then a little noise gives back the photo's grain."""
    a = np.asarray(im).astype(np.float32)
    out = a.copy()
    r, edge = width / 2, width / 2 + 2
    rng = np.random.default_rng(seed)
    pts = np.float32(pts)
    for k, (p0, p1) in enumerate(zip(pts[:-1], pts[1:])):
        seg = p1 - p0
        length = np.hypot(*seg)
        u = seg / length
        n = np.float32([-u[1], u[0]])
        lo, hi = np.floor(np.minimum(p0, p1) - edge), np.ceil(np.maximum(p0, p1) + edge)
        yy, xx = np.mgrid[int(lo[1]):int(hi[1]) + 1, int(lo[0]):int(hi[0]) + 1].astype(np.float32)
        s = (xx - p0[0]) * u[0] + (yy - p0[1]) * u[1]
        t = (xx - p0[0]) * n[0] + (yy - p0[1]) * n[1]
        s_lo = -r if k == 0 else 0
        s_hi = length + (r if k == len(pts) - 2 else 0)
        sel = (np.abs(t) <= r) & (s >= s_lo) & (s <= s_hi)
        x, y, t = xx[sel], yy[sel], t[sel]

        def sample(px, py):
            x0, y0 = np.floor(px).astype(int), np.floor(py).astype(int)
            fx, fy = (px - x0)[:, None], (py - y0)[:, None]
            return (a[y0, x0] * (1 - fx) * (1 - fy) + a[y0, x0 + 1] * fx * (1 - fy)
                    + a[y0 + 1, x0] * (1 - fx) * fy + a[y0 + 1, x0 + 1] * fx * fy)
        lo_v = sample(x - (t + edge) * n[0], y - (t + edge) * n[1])
        hi_v = sample(x + (edge - t) * n[0], y + (edge - t) * n[1])
        f = ((t + edge) / (2 * edge))[:, None]
        out[y.astype(int), x.astype(int)] = lo_v * (1 - f) + hi_v * f \
            + rng.normal(0, grain, (len(x), 1))
    im.paste(Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)))


def mig_gemini():
    """Manual MIG welder, the owner's AI-retouched copy (Gemini, 1726 x 2304,
    owner 20 Dec 2026): a step ladder in the background left of the wire
    feeder (AGENTS.md red line 2: ladders never show). Its front rail
    (x 488 at y 300 to x 634 at y 621, then behind the feeder), back rail
    (x 463 at y 300 to x 594 at the bench top, y 638; both measured row by
    row, they bend a little), left legs (x 405 at y 589 to
    x 486 at y 844, and the dark one behind it at the crop edge) and three rungs are painted out from the wall, doorway,
    bench and hoses beside them; the bench's own leg stays. The person at
    the left is outside the crop."""
    im = load('manual-mig-welder-gemini.jpg')
    for pts, width in [
            ([(479, 280), (488, 300), (501, 340), (529, 400), (548, 440), (568, 480),
              (595, 540), (614, 580), (634, 621)], 17),                 # front rail
            ([(455, 280), (479, 340), (496, 380), (534, 480), (570, 560), (578, 580),
              (586, 610), (594, 640)], 15),                             # back rail
            ([(402, 580), (486, 846)], 18),               # left leg
            ([(400, 660), (418, 720), (442, 822)], 11),   # its back leg
            ([(398, 414), (520, 383)], 20),               # rungs, with
            ([(398, 561), (550, 516)], 19),               # their brackets
            ([(398, 582), (590, 525)], 20),
            ([(510, 380), (522, 396)], 14),
            ([(580, 522), (590, 546)], 14)]:
        bar_fill(im, pts, width)
    im.save(SRC + 'manual-mig-welder-gemini-retouched.png')


# The plate shear and press brake (IMG_0032), spot welder (IMG_0030) and
# manual MIG welder jobs were replaced on 20 Dec 2026 by the owner's
# AI-retouched copies (see git history for the old jobs).
JOBS = {'IMG_0035': img_0035, 'IMG_9228': img_9228, 'IMG_0031': img_0031, 'IMG_0034': img_0034,
        'shear-brake-gemini': shear_brake_gemini, 'spot-gemini': spot_gemini, 'mig-gemini': mig_gemini}
for n in sys.argv[1:] or JOBS:
    JOBS[n]()
    print('done', n)
