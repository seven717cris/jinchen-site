"""Crop, clean and export factory photos for the site.

Usage: put the owner's original photos in photos-original/ (not committed),
edit tools/photos.config.json, then run:

    python3 tools/photos.py            export to public/images/factory
    python3 tools/photos.py --check    only match files and check the boxes
    python3 tools/photos.py --out DIR  export somewhere else (to compare first)

Needs: pip install pillow opencv-python-headless numpy pillow-heif
(pillow-heif only for .HEIC originals).

Boxes in the config are measured on a picture whose long side is
`boxBasis` pixels after it has been turned upright. Each original is turned
upright from its EXIF orientation, then every box is scaled by
(long side of the original / boxBasis), so the same config works for the
4032 px iPhone original and for a 2576 px export of it. An entry can set its
own `boxBasis` (for example 1920 for a picture sent through a chat app) when
its boxes were measured on a picture of another size.

A config entry matches an original by file name without the extension,
ignoring case: IMG_6947.jpeg, IMG_6947.JPG and IMG_6947.HEIC are the same
picture.

A `clean` box is [left, top, right, bottom] plus an optional mode:
  "light" (default)  paints out light writing such as chalk or marker;
  "ink"              paints out writing of any colour that stands out from
                     the surface around it (painted model numbers, logos);
  "fill"             paints over the whole box from its edges (stickers,
                     name plates, small labels on a plain surface): each
                     pixel blends the two opposite edges that match best,
                     top and bottom or left and right, so straight panel
                     edges running through the box stay straight;
  "fillv", "fillh"   the same, always blending top and bottom (fillv) or
                     left and right (fillh).

Output is WebP without metadata (no location data), converted to sRGB, with a
gentle, shared tone correction; the site adds its colour grade in CSS
(.photo in global.css).
"""
import argparse
import io
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageCms, ImageFilter, ImageOps

try:
    from pillow_heif import register_heif_opener

    register_heif_opener()
    HEIF = True
except ImportError:
    HEIF = False

ROOT = Path(__file__).resolve().parent.parent
CONFIG = json.loads((ROOT / "tools" / "photos.config.json").read_text(encoding="utf-8"))
IMAGE_EXT = {".jpg", ".jpeg", ".heic", ".heif", ".png", ".webp", ".tif", ".tiff"}
SRGB = ImageCms.createProfile("sRGB")


def find_originals(src, entries):
    """Map each config file name to one original in src. Returns (found, problems)."""
    by_stem = {}
    for f in sorted(src.iterdir()) if src.is_dir() else []:
        if f.is_file() and f.suffix.lower() in IMAGE_EXT:
            by_stem.setdefault(f.stem.lower(), []).append(f)
    found, problems = {}, []
    wanted = {Path(p["file"]).stem.lower() for p in entries}
    for stem, files in by_stem.items():
        if stem not in wanted:
            print("not in the config, skipped:", ", ".join(f.name for f in files))
    for name in sorted({p["file"] for p in entries}):
        matches = by_stem.get(Path(name).stem.lower(), [])
        exact = [m for m in matches if m.name.lower() == name.lower()]
        if len(matches) == 1:
            found[name] = matches[0]
        elif exact:
            found[name] = exact[0]
            others = ", ".join(m.name for m in matches if m is not exact[0])
            print(f"{name}: using {exact[0].name}, ignoring {others}")
        elif not matches:
            problems.append(f"{name}: no original with this name in {src}")
        else:
            listed = ", ".join(m.name for m in matches)
            problems.append(f"{name}: more than one original matches ({listed})")
    return found, problems


def load(path):
    """Open, turn upright from EXIF, convert to sRGB; returns an OpenCV BGR array."""
    if path.suffix.lower() in {".heic", ".heif"} and not HEIF:
        sys.exit(f"{path.name} is HEIC: run  pip install pillow-heif  first.")
    im = Image.open(path)
    icc = im.info.get("icc_profile")
    im = ImageOps.exif_transpose(im).convert("RGB")
    if icc:
        # iPhone pictures are in Display P3; the site and browsers assume sRGB.
        src = ImageCms.ImageCmsProfile(io.BytesIO(icc))
        im = ImageCms.profileToProfile(im, src, SRGB, outputMode="RGB")
    return cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR)


def scale_box(box, s, shape, label):
    """Scale a [left, top, right, bottom] box and check it lies inside the picture."""
    h, w = shape[:2]
    x0, y0, x1, y1 = (round(v * s) for v in box)
    # One pixel of slack for rounding at the picture edge.
    if x0 < 0 or y0 < 0 or x1 > w + 1 or y1 > h + 1 or x0 >= x1 or y0 >= y1:
        raise ValueError(f"{label}: box {box} scaled to {[x0, y0, x1, y1]} falls outside {w}x{h}")
    return [x0, y0, min(x1, w), min(y1, h)]


def odd(n):
    n = max(1, round(n))
    return n if n % 2 else n + 1


CLEAN_MODES = ("light", "ink", "fill", "fillv", "fillh")


def clean(img, box, s, mode="light"):
    """Paint out writing inside box (see CLEAN_MODES). Sizes follow the scale s."""
    x0, y0, x1, y1 = box
    k = odd(5 * s)
    if mode.startswith("fill"):
        return fill(img, box, mode[4:])
    if mode == "ink":
        lab = cv2.cvtColor(img[y0:y1, x0:x1], cv2.COLOR_BGR2LAB).astype(np.float32)
        bg = cv2.medianBlur(cv2.cvtColor(img[y0:y1, x0:x1], cv2.COLOR_BGR2LAB), odd(41 * s)).astype(np.float32)
        diff = np.sqrt(((lab - bg) ** 2).sum(axis=2))
        mask = cv2.dilate((diff > 20).astype(np.uint8) * 255, np.ones((k, k), np.uint8), iterations=2)
    else:
        gray = cv2.cvtColor(img[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY)
        diff = cv2.subtract(gray, cv2.medianBlur(gray, odd(31 * s)))
        mask = cv2.dilate((diff > 12).astype(np.uint8) * 255, np.ones((k, k), np.uint8), iterations=2)
    full = np.zeros(img.shape[:2], np.uint8)
    full[y0:y1, x0:x1] = mask
    return cv2.inpaint(img, full, max(1, round(7 * s)), cv2.INPAINT_TELEA)


def fill(img, box, way=""):
    """Replace box with a blend of its edges, plus a little of their grain."""
    x0, y0, x1, y1 = box
    h, w = img.shape[:2]
    x0, y0, x1, y1 = max(x0, 1), max(y0, 1), min(x1, w - 1), min(y1, h - 1)
    f = img.astype(np.float32)
    top, bottom = f[y0 - 1, x0:x1], f[y1, x0:x1]
    left, right = f[y0:y1, x0 - 1], f[y0:y1, x1]
    if way == "v" or (way != "h" and np.abs(top - bottom).mean() <= np.abs(left - right).mean()):
        a = (np.arange(y1 - y0, dtype=np.float32) + 1) / (y1 - y0 + 1)
        patch = top[None] * (1 - a)[:, None, None] + bottom[None] * a[:, None, None]
        edge = np.concatenate([top, bottom])
    else:
        a = (np.arange(x1 - x0, dtype=np.float32) + 1) / (x1 - x0 + 1)
        patch = left[:, None] * (1 - a)[None, :, None] + right[:, None] * a[None, :, None]
        edge = np.concatenate([left, right])
    grain = min(float(np.median(np.abs(np.diff(edge, axis=0)))) * 0.8, 4.0)
    rng = np.random.default_rng(x0 * 7919 + y0)  # same picture on every run
    patch += rng.normal(0, grain, patch.shape[:2])[..., None]
    out = img.copy()
    out[y0:y1, x0:x1] = np.clip(patch, 0, 255).astype(np.uint8)
    return out


def tone(img):
    """Partial grey-world white balance and a soft contrast stretch."""
    f = img.astype(np.float32)
    means = f.reshape(-1, 3).mean(0)
    gain = 1 + (means.mean() / means - 1) * 0.4
    f = np.clip(f * gain, 0, 255).astype(np.uint8)
    lab = cv2.cvtColor(f, cv2.COLOR_BGR2LAB)
    lo, hi = np.percentile(lab[..., 0], (0.6, 99.6))
    lut = np.clip((np.arange(256) - lo) * 255.0 / max(hi - lo, 1), 0, 255)
    lab[..., 0] = cv2.LUT(lab[..., 0], (lut * 0.85 + np.arange(256) * 0.15).astype(np.uint8))
    return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--source", type=Path, help="folder of originals (default: config 'source')")
    ap.add_argument("--out", type=Path, help="output folder (default: config 'out')")
    ap.add_argument("--check", action="store_true", help="match files and check boxes; write nothing")
    args = ap.parse_args()

    src = args.source or ROOT / CONFIG["source"]
    out = args.out or ROOT / CONFIG["out"]
    basis = CONFIG["boxBasis"]
    entries = CONFIG["photos"]

    found, problems = find_originals(src, entries)
    if problems:
        print("Originals that don't match the config:")
        for p in problems:
            print("  -", p)
        sys.exit(1)

    # Load every original and check every box before writing anything.
    jobs = []
    for name, path in found.items():
        img = load(path)
        print(f"{name} <- {path.name}: {img.shape[1]}x{img.shape[0]}")
        for p in (e for e in entries if e["file"] == name):
            s = max(img.shape[:2]) / p.get("boxBasis", basis)
            print(f"  {p['name']}: scale {s:.4f}")
            box = scale_box(p["box"], s, img.shape, p["name"])
            cleans = []
            for c in p.get("clean", []):
                mode = c[4] if len(c) == 5 else "light"
                if len(c) not in (4, 5) or mode not in CLEAN_MODES:
                    raise ValueError(f"{p['name']}: clean {c} needs 4 numbers and an optional mode {CLEAN_MODES}")
                cleans.append((scale_box(c[:4], s, img.shape, p["name"] + " clean"), mode))
            jobs.append((p, img, s, box, cleans))
    if args.check:
        print("Check passed: all originals found and all boxes inside their pictures.")
        return

    out.mkdir(parents=True, exist_ok=True)
    for p, img, s, box, cleans in jobs:
        for c, mode in cleans:
            img = clean(img, c, s, mode)
        x0, y0, x1, y1 = box
        crop = Image.fromarray(cv2.cvtColor(tone(img[y0:y1, x0:x1]), cv2.COLOR_BGR2RGB))
        # Output size follows the config box, not the scaled one, so rounding
        # never changes the sizes the site expects (src/data/site.ts).
        bx0, by0, bx1, by1 = p["box"]
        for w in p["widths"]:
            h = round((by1 - by0) * w / (bx1 - bx0))
            im = crop.resize((w, h), Image.LANCZOS).filter(
                ImageFilter.UnsharpMask(radius=1.1, percent=55, threshold=2)
            )
            path = out / f"{p['name']}-{w}.webp"
            im.save(path, "WEBP", quality=80, method=6)
            shown = path.relative_to(ROOT) if path.is_relative_to(ROOT) else path
            print("wrote", shown, im.size)


if __name__ == "__main__":
    main()
