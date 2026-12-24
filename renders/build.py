"""Renders the example designs and exports them for the site.

python renders/build.py                 all products, final quality
python renders/build.py NAME ...        only these
python renders/build.py --draft NAME    quick look in .cache/renders/, nothing exported

Needs Blender 5 (set BLENDER to its program if it isn't found) and Pillow.
Writes public/images/renders/<name>-1600.webp and -800.webp without any text in
the picture, and lists them in compliance/renders.json. The page caption must
read "3D rendering — example design". Temporary files stay in .cache/.
"""
import argparse
import datetime
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CACHE = ROOT / ".cache"
OUT = CACHE / "renders"
IMAGES = ROOT / "public" / "images" / "renders"
REGISTER = ROOT / "compliance" / "renders.json"
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
from products import HDRIS, PRODUCTS  # noqa: E402

CAPTION = "3D rendering — example design"
GROUND = (229, 230, 231)  # neutral light grey
WIDTHS = (1600, 800)
# Studio light for products without a scene: an HDRI of an empty warehouse, CC0,
# downloaded once into .cache/. Products with a scene use theirs (products.HDRIS).
HDRI = {
    "name": "Empty Warehouse 01",
    "author": "Sergej Majboroda",
    "source": "https://polyhaven.com/a/empty_warehouse_01",
    "file": "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/2k/empty_warehouse_01_2k.hdr",
    "md5": "bc3fa539601289d2a176b5e8d3be1740",
    "license": "CC0 1.0 (public domain), Poly Haven",
}
CHINA = datetime.timezone(datetime.timedelta(hours=8))  # dates follow the owner's calendar
COMMENT = (
    "3D renderings of our own example designs, made by renders/build.py. Each entry under renders: files; product; "
    "caption (for the page; nothing is written on the picture); script; parameters (mm, proportions of the picture "
    "only, not a specification: never put them on the site); view (for a product in a real place: the HDRI, camera "
    "height in mm, lens in mm and side); lighting (the HDRI used as light and, for a real place, as background: "
    "source, license, checksum, the part of the panorama in the picture and what was checked in it); ownDesign (our "
    "declaration); renderedOn; blender. Under backgrounds: every real-place HDRI the scripts use, with the same "
    "details and the products that use it; a picture on the site has one only when its entry under renders names it "
    "in lighting. No background may show ladders, scaffold, guardrails, platforms, stairs, temporary fences, people "
    "who could be recognized, number plates or brands."
)
OWN_DESIGN = (
    "我方自主设计，未参考任何客户图纸。Our own design, drawn from common practice for this kind of part. "
    "Not based on any customer's or other company's drawing, sample or product. Shows no scaffold, guardrail, ladder or platform part, no people "
    "and no brand."
)


def find_blender():
    store = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WindowsApps" / "blender-launcher.exe"
    for program in (os.environ.get("BLENDER"), shutil.which("blender"), store if os.path.lexists(store) else None):
        if program:
            return str(program)
    sys.exit("Blender not found. Install it, or set BLENDER to its program.")


def lighting(name):
    """The HDRI a product uses: its place, or the warehouse for the studio look."""
    scene = PRODUCTS[name].get("scene")
    return dict(HDRIS[scene["hdri"]]) if scene else HDRI


def md5_of(path):
    digest = hashlib.md5()
    with open(path, "rb") as file:
        for chunk in iter(lambda: file.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fetch(info):
    """Return the HDRI in .cache/hdri/, checked against its checksum every time.

    A cached copy that doesn't match (cut short, damaged or replaced) is deleted
    and downloaded again. A download goes to a .part file first and takes the
    cached file's place only once it matches, so no unchecked file is ever used.
    """
    path = CACHE / "hdri" / Path(info["file"]).name
    if path.exists():
        if md5_of(path) == info["md5"]:
            return path
        print(f"The cached {info['name']} doesn't match its checksum. Downloading it again.")
        path.unlink()
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    request = urllib.request.Request(info["file"], headers={"User-Agent": "render-script"})
    try:
        try:
            with urllib.request.urlopen(request, timeout=600) as response, open(part, "wb") as out:
                shutil.copyfileobj(response, out, 1 << 20)
        except OSError as error:
            sys.exit(f"Couldn't download {info['name']}: {error}")
        if md5_of(part) != info["md5"]:
            sys.exit(f"The download of {info['name']} doesn't match its checksum.")
        os.replace(part, path)
    finally:
        part.unlink(missing_ok=True)
    return path


def render(names, samples, width):
    for name in names:
        fetch(lighting(name))
    temp = CACHE / "tmp"
    for folder in (OUT, temp):
        folder.mkdir(parents=True, exist_ok=True)
    for old in [OUT / "error.txt", *(OUT / f"{n}.ok" for n in names)]:
        old.unlink(missing_ok=True)
    env = os.environ | {
        "TEMP": str(temp), "TMP": str(temp), "PYTHONDONTWRITEBYTECODE": "1",
        "OPTIX_CACHE_PATH": str(CACHE / "optix"), "BLENDER_USER_RESOURCES": str(CACHE / "blender"),
    }
    process = subprocess.Popen([
        find_blender(), "--background", "--factory-startup", "--python", str(HERE / "scene.py"),
        "--", str(OUT), str(samples), str(width), str(CACHE / "hdri"), *names,
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
    # The Store version starts Blender and may return at once, so wait for the files.
    limit = time.time() + 600 * len(names)
    while not all((OUT / f"{n}.ok").exists() for n in names):
        if (OUT / "error.txt").exists():
            sys.exit((OUT / "error.txt").read_text(encoding="utf-8"))
        if time.time() > limit or process.poll() not in (None, 0):
            sys.exit("Blender stopped or took too long without finishing.")
        time.sleep(1)


def export(name):
    picture = Image.open(OUT / f"{name}.png").convert("RGBA")
    if "scene" not in PRODUCTS[name]:
        ground = Image.new("RGBA", picture.size, (*GROUND, 255))
        picture = Image.alpha_composite(ground, picture)
    picture = picture.convert("RGB")
    IMAGES.mkdir(parents=True, exist_ok=True)
    files = []
    for width in WIDTHS:
        image = picture.resize((width, round(width * 5 / 8)), Image.Resampling.LANCZOS)
        path = IMAGES / f"{name}-{width}.webp"
        image.save(path, quality=86, method=6)
        files.append(path.relative_to(ROOT / "public").as_posix())
    return files


def register(entries):
    data = json.loads(REGISTER.read_text(encoding="utf-8")) if REGISTER.exists() else {"renders": []}
    by_id = {e["id"]: e for e in data["renders"]} | {e["id"]: e for e in entries}
    backgrounds = [
        {"id": key, **info, "usedBy": [n for n, p in PRODUCTS.items() if p.get("scene", {}).get("hdri") == key]}
        for key, info in HDRIS.items()
    ]
    # A product refresh must retain the separately generated homepage studies.
    order = [*PRODUCTS, *(n for n in by_id if n not in PRODUCTS)]
    data = {"$comment": COMMENT, "renders": [by_id[n] for n in order if n in by_id], "backgrounds": backgrounds}
    REGISTER.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("names", nargs="*", metavar="NAME", help=", ".join(PRODUCTS))
    parser.add_argument("--draft", action="store_true")
    parser.add_argument("--samples", type=int, help="override the number of samples")
    parser.add_argument("--width", type=int, help="override the width of a draft")
    args = parser.parse_args()
    unknown = set(args.names) - set(PRODUCTS)
    if unknown:
        parser.error(f"unknown product: {', '.join(sorted(unknown))}")
    names = args.names or list(PRODUCTS)
    render(names, args.samples or (64 if args.draft else 1536), args.width or (1000 if args.draft else 1920))
    if args.draft:
        print("drafts in", OUT)
        return
    entries = []
    for name in names:
        product = PRODUCTS[name]
        entries.append({
            "id": name,
            "files": export(name),
            "product": product["title"],
            "caption": CAPTION,
            "script": "renders/build.py",
            "parameters": product["parameters"],
            "view": product.get("scene", product["view"]),
            "lighting": lighting(name),
            "ownDesign": OWN_DESIGN,
            "renderedOn": datetime.datetime.now(CHINA).date().isoformat(),
            "blender": (OUT / f"{name}.ok").read_text(),
        })
    register(entries)
    print("exported", len(entries), "products to", IMAGES)


if __name__ == "__main__":
    main()
