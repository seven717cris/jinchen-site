"""Make retouched copies of owner originals that tools/photos.py can't clean
(it has no clone or blur mode). Input and output stay in photos-original/,
which git ignores except for this script. Keep customer, brand and factory
names out of it: it is in the repository. Coordinates are pixels of the upright original (2576 long
side). Usage: python retouch.py [name ...]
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


def clone_tone(im, pts, dx, dy, keep=None, min_keep=0, grow=2, f=6, sigma=18):
    """Paint out a polygon with the texture of the pixels at (x + dx, y + dy)
    and the tone of what is round the polygon: the fine detail comes from the
    source, the light and colour from the surroundings (OpenCV Telea fills
    the low frequencies). keep(R, G, B): pixels that stay (things in front,
    such as a hose); only kept blobs of at least min_keep pixels count."""
    import cv2
    from PIL import ImageDraw
    mask = Image.new('L', im.size, 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    poly = np.asarray(mask) > 0
    a = np.asarray(im)
    k = np.zeros(poly.shape, np.uint8)
    k_all = k
    if keep is not None:
        ai = a.astype(np.int16)
        k = keep(ai[..., 0], ai[..., 1], ai[..., 2]).astype(np.uint8)
        k_all = cv2.dilate(k, np.ones((5, 5), np.uint8))
        if min_keep:
            n, lab, stats, _ = cv2.connectedComponentsWithStats(k, 8)
            big = np.zeros(n, np.uint8)
            big[1:] = stats[1:, cv2.CC_STAT_AREA] >= min_keep
            k = big[lab]
        if grow:
            k = cv2.dilate(k, np.ones((2 * grow + 1, 2 * grow + 1), np.uint8))
    m = (poly & (k == 0)).astype(np.uint8)
    # Light and colour of the floor round the area: a smooth surface fitted
    # to a ring of pixels round it, leaving out kept pixels (a hose), cables
    # and the darkest tenth (cables).
    ring = cv2.dilate(poly.astype(np.uint8), np.ones((61, 61), np.uint8)).astype(bool) & ~poly & (k_all == 0)
    lum = a.astype(np.float32).mean(2)
    ring &= lum > np.percentile(lum[ring], 10)
    ys, xs = np.nonzero(ring)
    def basis(x, y):
        x = (x - 1000) / 1000.0; y = (y - 1000) / 1000.0
        return np.stack([np.ones_like(x), x, y, x * x, x * y, y * y], 1)
    coef = np.linalg.lstsq(basis(xs.astype(np.float32), ys.astype(np.float32)), a[ys, xs].astype(np.float32), rcond=None)[0]
    py, px = np.nonzero(poly)
    low_dst = a.astype(np.float32).copy()
    low_dst[py, px] = basis(px.astype(np.float32), py.astype(np.float32)) @ coef
    src = np.asarray(im.transform(im.size, Image.AFFINE, (1, 0, dx, 0, 1, dy))).astype(np.float32)
    patch = src - cv2.GaussianBlur(src, (0, 0), sigma) + low_dst
    w = cv2.GaussianBlur(m.astype(np.float32), (0, 0), f / 2) if f else m.astype(np.float32)
    w = np.minimum(w, poly.astype(np.float32)) * (1 - k)
    out = a.astype(np.float32) * (1 - w[..., None]) + patch * w[..., None]
    im.paste(Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)))


def blend_clone(im, pts, xs, left, right, f=6, seed=1):
    """Like clone_poly, with two sources: the wall left of the area at
    left = (dx, dy) and the wall right of it at right = (dx, dy). Across the
    area (xs = (x0, x1)) the texture moves from the left source to the right
    one along a wavy line, so neither edge shows a straight change of
    texture."""
    import cv2
    from PIL import ImageDraw
    a_l = np.asarray(im.transform(im.size, Image.AFFINE, (1, 0, left[0], 0, 1, left[1]))).astype(np.float32)
    a_r = np.asarray(im.transform(im.size, Image.AFFINE, (1, 0, right[0], 0, 1, right[1]))).astype(np.float32)
    h, w = im.size[1], im.size[0]
    ramp = np.clip((np.arange(w, dtype=np.float32) - xs[0]) / (xs[1] - xs[0]), 0, 1)[None, :]
    noise = cv2.GaussianBlur(np.random.default_rng(seed).standard_normal((h, w)).astype(np.float32), (0, 0), 7)
    noise /= noise.std()
    t = np.clip(ramp + 0.25 * noise, 0, 1)[..., None]
    mix = a_l * (1 - t) + a_r * t
    mask = Image.new('L', im.size, 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    if f:
        mask = mask.filter(ImageFilter.GaussianBlur(f / 2))
    im.paste(Image.fromarray(np.clip(mix, 0, 255).astype(np.uint8)), (0, 0), mask)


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


def img_0032():
    """Plate shear and press brake (one original). Things that must not show
    near the shear are painted out so the whole machine fits in the crop."""
    im = load('IMG_0032.jpeg')
    # Punched perforated strip on the wall above the shear (x 664-722,
    # y 349-888) and the thin gray conduit left of it (x 657-663). The black
    # pipe right of the strip rises slightly to the left (y 852-863 at x 745,
    # 858-868 at x 826) and bends down into the shear at x 719-733; it stays
    # as it is in the original. The patch stops at x 730 above the bend (the
    # strip's light edge reaches x 724) and follows the bend below it (edge).
    # Its texture comes from both sides (blend_clone): the mottled wall left
    # of the strip (80 px to the left, x 566-650, clear of the hanging cable
    # at x 545-560 and the motor below y 837) and the cleaner wall right of
    # it (260 px to the right; the wall just beside the strip has a crack and
    # a dot that would show twice side by side). Every source is free of the
    # pipe: for the rows beside the pipe the sources are 40 px higher, for
    # the light band under it (down to the shear's top edge, y 888) the band
    # 90 px to the right and the wall 70 px higher on the left. even_tone
    # then gives the patch, row by row, the light and colour of the wall on
    # both sides (x 622-636 and x 744-757; the pipe, the motor, the bracket
    # and the shear are left out).
    # Right edge beside the bend: the strip's yellow frame reaches x 723 at
    # y 855-858 and x 722 down to y 865; from y 866 the pipe starts at x 719.
    edge = [(725, 855), (723, 855), (723, 859), (722, 859), (722, 866), (718, 866)]
    blend_clone(im, [(646, 600), (730, 600), (730, 834), (646, 834)], (646, 730), (-80, 0), (260, 0), 6)
    blend_clone(im, [(646, 830), (725, 830)] + edge + [(718, 872), (646, 872)], (646, 725), (-80, -40), (260, -40), 2, 2)
    blend_clone(im, [(646, 868), (718, 868), (718, 888), (646, 888)], (646, 718), (-80, -70), (90, 1), 2, 3)
    even_tone(im, [(639, 640), (740, 640), (740, 846), (725, 846)] + edge + [(718, 887), (639, 887)],
              (639, 640, 741, 888), (622, 637), (744, 758))
    # Wire mesh panel on top of the shear, beside the right cylinder: left of
    # the cylinder (above the pipe) the wall 76 px higher covers it, right of
    # it the wall 60 px further right.
    clone_poly(im, [(1132, 812), (1233, 812), (1233, 892), (1132, 892)], 0, -80, 4)
    clone_poly(im, [(1319, 812), (1366, 812), (1366, 904), (1319, 904)], 60, 0, 5)
    clone_poly(im, [(1334, 896), (1362, 896), (1362, 924), (1334, 924)], 45, 0, 3)
    # Rack of punched parts beside the shear's left end (x 205-300,
    # y 1125-1500): the leaning steel sheets and the floor 95 px to the left
    # continue over it.
    clone_poly(im, [(203, 1122), (256, 1122), (256, 1158), (296, 1158), (296, 1502), (203, 1502)], -95, 0, 6)
    # Wire mesh cage in front of the shear's right end (x 1290-1440,
    # y 1295-1680): the blue body, the dark base and the floor from a plain
    # stretch further left continue over it.
    clone_poly(im, [(1270, 1560), (1460, 1560), (1460, 1700), (1270, 1700)], -230, -4, 24)
    clone_poly(im, [(1348, 1290), (1460, 1290), (1460, 1450), (1348, 1450)], -75, 0, 12)
    clone_poly(im, [(1300, 1446), (1460, 1446), (1460, 1600), (1300, 1600)], -100, 0, 6)
    clone_poly(im, [(1400, 1446), (1460, 1446), (1460, 1600), (1400, 1600)], -60, 0, 4)
    # Papers on the cabinet just right of the shear (x 1406-1440,
    # y 1036-1135): the wall above continues down.
    clone_poly(im, [(1408, 1034), (1442, 1034), (1442, 1134), (1408, 1134)], 0, -96, 4)
    # Press brake: the corner of a computer case (x 1540-1625, y 1090-1160)
    # in front of the blue side frame, and the tip of a galvanized frame
    # leaning on the bed (x 2066-2092, y 1122-1140). The wall and frame above
    # and the beam beside them cover them. Its lower half stays hidden behind
    # the cage, a stack of steel plate and the frames, so the crop stops at the
    # bottom of the lower beam.
    clone_poly(im, [(1548, 1086), (1628, 1086), (1628, 1142), (1548, 1142)], 0, -52, 5)
    clone_poly(im, [(2062, 1118), (2096, 1118), (2096, 1142), (2062, 1142)], -40, 0, 3)
    im.save(SRC + 'IMG_0032-retouched.png')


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


def img_0030():
    """Spot welder and its water chiller: a woven sack with printed labels on
    the floor beside them is painted out; the red air hose coiled in front of
    it stays."""
    im = load('IMG_0030.jpeg')
    sack = [(1118, 1925), (1146, 1840), (1218, 1806), (1358, 1798), (1446, 1806),
            (1500, 1840), (1544, 1898), (1552, 1990), (1515, 2062), (1426, 2100),
            (1306, 2108), (1206, 2088), (1140, 2034)]
    red = lambda R, G, B: (R > 110) & (R > G * 1.5) & (R > B * 1.5)
    # The texture of plain floor 400 px lower (below the hose) fills it, in
    # the tone of the floor round it.
    clone_tone(im, sack, 0, 400, red, min_keep=400, grow=1, f=16)
    im.save(SRC + 'IMG_0030-retouched.png')


def mig():
    """Manual MIG welder on its cart (the owner's straightened copy, 800 x
    1066): a paper tag on the wire spool and the ladder-like poles at the top
    left corner, so the whole cart fits in the crop."""
    im = load('manual-mig-welder-720-straightened.jpg')
    # Paper tag on the wound wire (x 285-342, y 55-112): the wire further
    # round the spool covers it.
    clone_poly(im, [(282, 42), (354, 42), (354, 116), (282, 116)], -44, 50, 4)
    # Poles against the wall at the top left (x 0-82, y 0-165): plain wall
    # from the right of the picture.
    clone_poly(im, [(0, 0), (92, 0), (92, 98), (96, 168), (0, 168)], 600, 0, 8)
    im.save(SRC + 'manual-mig-welder-retouched.png')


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


JOBS = {'IMG_0035': img_0035, 'IMG_9228': img_9228, 'IMG_0032': img_0032, 'IMG_0031': img_0031, 'IMG_0030': img_0030, 'mig': mig, 'IMG_0034': img_0034}
for n in sys.argv[1:] or JOBS:
    JOBS[n]()
    print('done', n)
