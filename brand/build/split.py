"""Splits the company logo SVG into the full logo and the two-J mark, cleans and compresses them.

python brand/build/split.py brand/source/jinchen-logo-source.svg brand

Keeps every path exactly as drawn (no re-tracing): only drops metadata and
namespaces, moves the drawing to the origin, rounds coordinates to 0.01 unit
(the logo is about 900 units wide) and writes relative path commands.
"""
import re
import sys
from pathlib import Path

BLUE, RED = '#0B1784', '#B20909'


def tokens(d):
    for m in re.finditer(r'[MLCZmlcz]|-?\d*\.?\d+(?:e-?\d+)?', d):
        yield m.group(0)


def parse(d):
    """Absolute M/L/C/Z commands -> list of (cmd, [points])."""
    out, cmd, nums = [], None, []
    for t in tokens(d):
        if t.isalpha():
            if cmd:
                out.append((cmd, nums))
            if t not in 'MLCZ':
                raise SystemExit('Only absolute M, L, C and Z are expected, found ' + t)
            cmd, nums = t, []
        else:
            nums.append(float(t))
    if cmd:
        out.append((cmd, nums))
    # A move at the very end draws nothing.
    while out and out[-1][0] == 'M':
        out.pop()
    return out


def fmt(v):
    s = f'{round(v, 2):.2f}'.rstrip('0').rstrip('.')
    if s in ('-0', ''):
        s = '0'
    return s.replace('0.', '.', 1) if s.startswith('0.') else s.replace('-0.', '-.', 1)


def join(values):
    """Numbers with the fewest separators an SVG parser still reads correctly."""
    out, prev = '', ''
    for v in values:
        s = fmt(v)
        if out and not s.startswith('-') and not (s.startswith('.') and '.' in prev):
            out += ' '
        out += s
        prev = s
    return out


def relative(commands, dx, dy):
    """Rewrites absolute commands as compact relative ones, shifted by (dx, dy).

    Every point is first rounded to 0.01 in absolute terms and the offsets are
    taken between rounded points (in whole hundredths), so rounding never adds
    up along a shape.
    """
    q = lambda v: round(v * 100)
    parts, cx, cy, sx, sy = [], 0, 0, 0, 0
    first = True
    for cmd, n in commands:
        if cmd == 'Z':
            parts.append('z')
            cx, cy = sx, sy
            continue
        pts = [(q(n[i] + dx), q(n[i + 1] + dy)) for i in range(0, len(n), 2)]
        h = lambda *v: join([x / 100 for x in v])
        if cmd == 'M':
            x, y = pts[0]
            parts.append(('M' + h(x, y)) if first else ('m' + h(x - cx, y - cy)))
            first = False
            cx, cy, sx, sy = x, y, x, y
            for x, y in pts[1:]:
                parts.append('l' + h(x - cx, y - cy))
                cx, cy = x, y
        elif cmd == 'L':
            for x, y in pts:
                rx, ry = x - cx, y - cy
                if ry == 0:
                    parts.append('h' + h(rx))
                elif rx == 0:
                    parts.append('v' + h(ry))
                else:
                    parts.append('l' + h(rx, ry))
                cx, cy = x, y
        elif cmd == 'C':
            for i in range(0, len(pts), 3):
                (x1, y1), (x2, y2), (x, y) = pts[i:i + 3]
                parts.append('c' + h(x1 - cx, y1 - cy, x2 - cx, y2 - cy, x - cx, y - cy))
                cx, cy = x, y
    # Drop a command letter that repeats the previous one.
    out, last = '', ''
    for p in parts:
        letter, body = p[0], p[1:]
        if letter == last and letter in 'lhvc':
            out += body if body.startswith('-') else ' ' + body
        else:
            out += p
        last = letter
    return out


def main(source, outdir):
    text = Path(source).read_text(encoding='utf-8')
    paths = re.findall(r'<path fill="(#[0-9A-Fa-f]{6})" d="([^"]+)"', text)
    if len(paths) != 9:
        raise SystemExit(f'Expected 9 paths (7 letters and 2 J shapes), found {len(paths)}.')
    letters = [parse(d) for f, d in paths[:7]]
    red_j, blue_j = parse(paths[7][1]), parse(paths[8][1])
    assert [f.upper() for f, _ in paths] == [BLUE] * 7 + [RED, BLUE], 'Unexpected colors or order'
    return letters, red_j, blue_j


def bounds(commands):
    xs = [v for _, n in commands for v in n[0::2]]
    ys = [v for _, n in commands for v in n[1::2]]
    return min(xs), min(ys), max(xs), max(ys)


def svg(width, height, body, label):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {fmt(width)} {fmt(height)}" '
            f'role="img" aria-label="{label}">{body}</svg>\n')


if __name__ == '__main__':
    src, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    letters, red_j, blue_j = main(src, out)
    # The source viewBox is the trimmed artwork: keep it for the full logo.
    vb = [float(v) for v in re.search(r'viewBox="([^"]+)"', Path(src).read_text(encoding='utf-8')).group(1).split()]
    ox, oy, w, h = vb
    every = [c for l in letters for c in l]
    word = ''.join(relative(l, -ox, -oy) for l in letters)
    full = (f'<path fill="{BLUE}" d="{word}"/>'
            f'<path fill="{RED}" d="{relative(red_j, -ox, -oy)}"/>'
            f'<path fill="{BLUE}" d="{relative(blue_j, -ox, -oy)}"/>')
    (out / 'jinchen-logo.svg').write_text(svg(w, h, full, 'JINCHEN'), encoding='utf-8')
    # Mark: the two J shapes, trimmed to their own outline (control points
    # bound the curves; refined from a render by the caller if needed).
    x0, y0, x1, y1 = bounds(red_j + blue_j)
    pad = float(sys.argv[3]) if len(sys.argv) > 3 else 0
    mw, mh = x1 - x0 + 2 * pad, y1 - y0 + 2 * pad
    mark = (f'<path fill="{RED}" d="{relative(red_j, -x0 + pad, -y0 + pad)}"/>'
            f'<path fill="{BLUE}" d="{relative(blue_j, -x0 + pad, -y0 + pad)}"/>')
    (out / 'jinchen-mark.svg').write_text(svg(mw, mh, mark, 'JINCHEN'), encoding='utf-8')
    # One-color versions for dark grounds: every shape in currentColor.
    one = (f'<path d="{word}"/><path d="{relative(red_j, -ox, -oy)}"/><path d="{relative(blue_j, -ox, -oy)}"/>')
    (out / 'jinchen-logo-white.svg').write_text(
        svg(w, h, f'<g fill="#fff">{one}</g>', 'JINCHEN'), encoding='utf-8')
    for name in ('jinchen-logo.svg', 'jinchen-mark.svg', 'jinchen-logo-white.svg'):
        print(name, (out / name).stat().st_size, 'bytes')
    print('mark box', fmt(x0), fmt(y0), fmt(x1), fmt(y1), 'size', fmt(mw), fmt(mh))
