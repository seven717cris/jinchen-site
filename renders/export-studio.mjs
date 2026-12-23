/** Encode Blender outputs without including the runtime in the site.
 * node renders/export-studio.mjs .cache/fasten cage locked
 * node renders/export-studio.mjs .cache/gallery floor rail tube frame ring plate weld single stack post
 */
import { join } from 'node:path';
import { mkdir, readFile, copyFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import sharp from 'sharp';

const [source, ...names] = process.argv.slice(2);
const directory = fileURLToPath(new URL('../public/images/studio/', import.meta.url));
await mkdir(directory, { recursive: true });
sharp.concurrency(3);
const encode = async (image, file, q) => {
  const info = await image.webp({ quality: q, effort: 6, alphaQuality: 84, smartSubsample: true })
    .toFile(join(directory, file + '.webp'));
  console.log(file, info.width, info.height, info.size);
};

for (const name of names) {
  if (name === 'cage') {
    const data = join(source, 'projection.json');
    const { frames } = JSON.parse(await readFile(data, 'utf8'));
    const cols = Math.sqrt(frames);
    const tile = 124;
    const parts = [];
    for (let i = 0; i < frames; i++) {
      const input = await sharp(join(source, 'turn-' + String(i).padStart(3, '0') + '.png'))
        .resize(tile).png().toBuffer();
      parts.push({ input, left: (i % cols) * tile, top: Math.floor(i / cols) * tile });
    }
    const size = cols * tile;
    const grid = sharp({ create: { width: size, height: size, channels: 4, background: '#00000000' } });
    await encode(grid.composite(parts), 'turn', 84);
    const body = sharp(join(source, 'body.png'));
    if ((await body.stats()).channels[0].max < 200) throw Error('Lighting failed, check the render log.');
    await encode(body.clone().resize(768), 'cage-768', 88);
    await encode(body, 'cage', 88);
    await copyFile(data, new URL('../src/data/projection.json', import.meta.url));
  } else {
    const image = sharp(join(source, name + '.png'));
    if (name === 'floor') {
      for (const w of [960, 1920]) await encode(image.clone().resize(w), 'floor-' + w, 88);
    } else {
      await encode(image, name, 88);
    }
  }
}
