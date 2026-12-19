// Builds the site icons and the social sharing image from brand/*.svg.
// node brand/build/icons.mjs   (needs sharp, which Astro already installs)
//
// public/favicon.svg         the two-J mark on a white rounded tile
// public/favicon.ico         16, 32 and 48 px of the same tile (16 px draws the mark larger)
// public/apple-touch-icon.png 180 px, white, no transparency (iOS rounds the corners)
// public/images/og/jinchen.png 1200 x 630, the full logo on the zinc ground
// public/images/jinchen-logo.png 600 px, the full logo on white, for JSON-LD
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import sharp from 'sharp';

const root = new URL('../../', import.meta.url);
const read = (path) => readFileSync(new URL(path, root), 'utf8');
const body = (svg) => svg.replace(/^<svg[^>]*>/, '').replace(/<\/svg>\s*$/, '');
const box = (svg) => svg.match(/viewBox="0 0 ([\d.]+) ([\d.]+)"/).slice(1).map(Number);

const mark = read('brand/jinchen-mark.svg');
const logo = read('brand/jinchen-logo.svg');
const [mw, mh] = box(mark);
const [lw, lh] = box(logo);
const n = (v) => +v.toFixed(3);

/** A square tile, 64 units, with the mark at `fill` of its height. */
function tile({ ground = '#ffffff', radius = 12, fill = 0.84 } = {}) {
  const h = 64 * fill, w = (h * mw) / mh;
  const rect = radius === null ? `<rect width="64" height="64" fill="${ground}"/>`
    : `<rect width="64" height="64" rx="${radius}" fill="${ground}"/>`;
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">${rect}` +
    `<g transform="translate(${n((64 - w) / 2)} ${n((64 - h) / 2)}) scale(${n(h / mh)})">${body(mark)}</g></svg>\n`;
}

const png = (svg, size) => sharp(Buffer.from(svg), { density: 1200 }).resize(size, size).png({ compressionLevel: 9 }).toBuffer();

// An .ico file may hold PNG images directly (Windows Vista and later, all current browsers).
function ico(images) {
  const head = Buffer.alloc(6 + 16 * images.length);
  head.writeUInt16LE(0, 0); head.writeUInt16LE(1, 2); head.writeUInt16LE(images.length, 4);
  let offset = head.length;
  images.forEach(({ size, data }, i) => {
    const at = 6 + 16 * i;
    head.writeUInt8(size % 256, at); head.writeUInt8(size % 256, at + 1);
    head.writeUInt16LE(1, at + 4); head.writeUInt16LE(32, at + 6);
    head.writeUInt32LE(data.length, at + 8); head.writeUInt32LE(offset, at + 12);
    offset += data.length;
  });
  return Buffer.concat([head, ...images.map((i) => i.data)]);
}

const out = (path, data) => { writeFileSync(new URL(path, root), data); console.log(path, data.length, 'bytes'); };

out('public/favicon.svg', tile());
out('public/favicon.ico', ico([
  { size: 16, data: await png(tile({ radius: 8, fill: 0.92 }), 16) },
  { size: 32, data: await png(tile(), 32) },
  { size: 48, data: await png(tile(), 48) },
]));
out('public/apple-touch-icon.png', await sharp(await png(tile({ radius: null, fill: 0.7 }), 180)).flatten({ background: '#ffffff' }).png({ compressionLevel: 9 }).toBuffer());

// Sharing image: zinc ground (--bg), logo 760 px wide, centred, a little above the middle.
const W = 1200, H = 630, w = 760, h = (w * lh) / lw;
const og = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}"><rect width="${W}" height="${H}" fill="#e9ecee"/>` +
  `<g transform="translate(${n((W - w) / 2)} ${n((H - h) / 2 - 10)}) scale(${n(w / lw)})">${body(logo)}</g></svg>`;
mkdirSync(new URL('public/images/og/', root), { recursive: true });
out('public/images/og/jinchen.png', await sharp(Buffer.from(og), { density: 144 }).resize(W, H).png({ compressionLevel: 9, palette: true, quality: 95 }).toBuffer());

// Logo for search engines (Organization "logo" in JSON-LD): full logo, white ground, 600 px wide.
const lwPx = 560, lhPx = Math.round((lwPx * lh) / lw);
const plain = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 ${lhPx + 40}"><rect width="600" height="${lhPx + 40}" fill="#ffffff"/>` +
  `<g transform="translate(20 20) scale(${n(lwPx / lw)})">${body(logo)}</g></svg>`;
out('public/images/jinchen-logo.png', await sharp(Buffer.from(plain), { density: 144 }).resize(600).png({ compressionLevel: 9, palette: true, quality: 95 }).toBuffer());
