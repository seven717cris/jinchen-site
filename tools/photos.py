"""Crop and export factory photos for the site.

Usage: put the owner's original photos in photos-original/ (not committed),
edit tools/photos.config.json, then run:

    python3 tools/photos.py            export to public/images/factory
    python3 tools/photos.py --check    validate originals, crops and outputs without writing
    python3 tools/photos.py --out DIR  export somewhere else (to compare first)

Needs: pip install pillow opencv-python-headless numpy pillow-heif
(pillow-heif only for .HEIC originals).

Boxes in the config are measured on a picture whose long side is
`boxBasis` pixels after it has been turned upright. Each original is turned
upright from its EXIF orientation, then every box is scaled by
(long side of the original / boxBasis), so the same config works for the
4032 px iPhone original and for a 2576 px export of it. An entry can set its
own `boxBasis` (for example 1920 for a picture sent through a chat app) when
its boxes were measured on a picture of another size. The global basis may be
omitted when every entry supplies its own.

A config entry matches an original by file name without the extension,
ignoring case: IMG_6947.jpeg, IMG_6947.JPG and IMG_6947.HEIC are the same
picture.

The owner permits cropping only (AGENTS.md 5c). Both modes reject any
`clean` key before opening the originals.

Output is WebP without metadata (no location data), converted to sRGB, with a
gentle, shared tone correction; the site adds its colour grade in CSS
(.photo in global.css).
"""
import argparse
import io
import json
import math
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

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
        raise ValueError(f"{path.name}: HEIC decode requires pip install pillow-heif")
    try:
        with Image.open(path) as original:
            im = ImageOps.exif_transpose(original)
            icc = im.info.get("icc_profile")
    except Exception as exc:
        # Decoder plugins can raise their own exception types, including on lazy reads.
        raise ValueError(f"{path.name}: decode failed: {exc}") from exc
    if icc is not None:
        try:
            src = ImageCms.ImageCmsProfile(io.BytesIO(icc))
            if im.mode == "P":
                im = im.convert("RGB")
            im = ImageCms.profileToProfile(im, src, SRGB, outputMode="RGB")
        except Exception as exc:
            raise ValueError(f"{path.name}: ICC conversion to sRGB failed: {exc}") from exc
    else:
        print(f"{path.name}: no ICC profile, assuming sRGB")
    try:
        return cv2.cvtColor(np.array(im.convert("RGB")), cv2.COLOR_RGB2BGR)
    except (ValueError, OSError, cv2.error) as exc:
        raise ValueError(f"{path.name}: pixel conversion failed: {exc}") from exc


def scale_box(box, s, shape, label):
    """Scale a [left, top, right, bottom] box and check it lies inside the picture."""
    h, w = shape[:2]
    if not isinstance(box, (list, tuple)) or len(box) != 4 or not all(
        type(v) in (int, float) and math.isfinite(v) for v in box
    ):
        raise ValueError(f"{label}: expected four finite coordinates")
    x0, y0, right, bottom = (round(v * s) for v in box)
    # One pixel of slack for rounding at the picture edge.
    x1, y1 = min(right, w), min(bottom, h)
    if right > w + 1 or bottom > h + 1 or not (0 <= x0 < x1 <= w and 0 <= y0 < y1 <= h):
        raise ValueError(f"{label}: box {box} is empty or outside {w}x{h} after scaling")
    return [x0, y0, x1, y1]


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


def prepare(entry, img, default_basis, output_names):
    """Validate one crop and calculate its output sizes for both CLI modes."""
    basis = entry.get("boxBasis", default_basis)
    if type(basis) not in (int, float) or not math.isfinite(basis) or basis <= 0:
        raise ValueError("boxBasis must be a finite positive number (entry or global)")
    scale = max(img.shape[:2]) / basis
    if not math.isfinite(scale) or scale <= 0:
        raise ValueError("boxBasis gives an unusable scale")
    name = entry["name"]
    if not isinstance(name, str) or not name.strip() or any(c in name for c in "/\\:"):
        raise ValueError("name must be a nonempty file name without a path")
    print(f"  {name}: scale {scale:.4f}")
    box = scale_box(entry.get("box"), scale, img.shape, "box")

    widths = entry.get("widths")
    if not isinstance(widths, list) or not widths:
        raise ValueError("widths must be a nonempty list of positive integers")
    # Use the original box ratio so scaling never changes the site's expected sizes.
    left, top, right, bottom = entry["box"]
    outputs = []
    for width in widths:
        if type(width) is not int or width <= 0:
            raise ValueError("widths must contain only positive integers")
        height = round((bottom - top) * width / (right - left))
        if height <= 0:
            raise ValueError(f"widths: {width} would give a zero height")
        filename = f"{name}-{width}.webp"
        if filename.casefold() in output_names:
            raise ValueError(f"widths: duplicate output {filename}")
        output_names.add(filename.casefold())
        outputs.append((filename, width, height))

    x0, y0, x1, y1 = box
    return img[y0:y1, x0:x1], outputs


def publish(staged):
    """Roll back earlier replacements if a later destination is locked."""
    replaced = []
    try:
        for temp, path, _ in staged:
            backup = None
            if path.exists():
                backup = temp.with_suffix(".bak")
                shutil.copy2(path, backup)
            temp.replace(path)
            replaced.append((path, backup))
    except OSError:
        for path, backup in reversed(replaced):
            if backup is None:
                path.unlink(missing_ok=True)
            else:
                backup.replace(path)
        raise


def export(jobs, out):
    """Stage the entire batch on the destination volume before replacing any file."""
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    # Keep unfinished images and rollback copies out of published assets.
    cache = (ROOT / ".cache" / "photos").resolve()
    if ROOT.stat().st_dev != out.stat().st_dev or cache.is_relative_to(out):
        cache = out.parent  # --out on another volume
    if cache.is_relative_to(out) or any(cache.is_relative_to((ROOT / d).resolve()) for d in ("public", "dist")):
        raise ValueError("No private staging directory outside the output folder")
    cache.mkdir(parents=True, exist_ok=True)
    if cache.stat().st_dev != out.stat().st_dev:
        raise ValueError("Photo staging and output folders must share a filesystem")
    with TemporaryDirectory(dir=cache, prefix=".photos-") as folder:
        staged = []
        for pixels, outputs in jobs:
            crop = Image.fromarray(cv2.cvtColor(tone(pixels), cv2.COLOR_BGR2RGB))
            for filename, width, height in outputs:
                im = crop.resize((width, height), Image.LANCZOS).filter(
                    ImageFilter.UnsharpMask(radius=1.1, percent=55, threshold=2)
                )
                temp = Path(folder) / filename
                im.save(temp, "WEBP", quality=80, method=6)
                staged.append((temp, out / filename, im.size))
        publish(staged)
        for _, path, size in staged:
            shown = path.relative_to(ROOT) if path.is_relative_to(ROOT) else path
            print("wrote", shown, size)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--source", type=Path, help="folder of originals (default: config 'source')")
    ap.add_argument("--out", type=Path, help="output folder (default: config 'out')")
    ap.add_argument("--check", action="store_true", help="validate inputs and output sizes; write nothing")
    args = ap.parse_args()

    policy = "业主规定只裁剪，不涂抹（AGENTS.md 5c）"
    if "clean" in CONFIG:
        ap.exit(1, f"clean: {policy}\n")
    entries = CONFIG["photos"]
    for i, entry in enumerate(entries):
        if "clean" in entry:
            ap.exit(1, f"photos[{i}] ({entry.get('name')}) clean: {policy}\n")

    src = args.source or ROOT / CONFIG["source"]
    out = args.out or ROOT / CONFIG["out"]

    found, problems = find_originals(src, entries)
    jobs = []
    output_names = set()
    for name, path in found.items():
        try:
            img = load(path)
        except (ValueError, OSError, cv2.error) as exc:
            problems.append(str(exc))
            continue
        print(f"{name} <- {path.name}: {img.shape[1]}x{img.shape[0]}")
        for i, entry in enumerate(entries):
            if entry["file"] != name:
                continue
            try:
                jobs.append(prepare(entry, img, CONFIG.get("boxBasis"), output_names))
            except (ValueError, TypeError, KeyError, OverflowError) as exc:
                problems.append(f"{path.name} photos[{i}] ({entry.get('name')}): {exc}")
    if problems:
        print(f"Photo validation failed ({len(problems)} problems). No files written.", file=sys.stderr)
        for problem in problems:
            print("  -", problem, file=sys.stderr)
        sys.exit(1)
    if args.check:
        if out.is_dir():
            for path in sorted(out.iterdir()):
                if path.is_file() and path.suffix.lower() == ".webp" and path.name.casefold() not in output_names:
                    print(f"Warning: orphan WebP not generated by this config: {path}", file=sys.stderr)
        print(f"Check passed: {len(found)} originals, {len(jobs)} crops, {len(output_names)} outputs.")
        return

    try:
        export(jobs, out)
    except (OSError, ValueError, cv2.error) as exc:
        print(f"Photo export failed: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
