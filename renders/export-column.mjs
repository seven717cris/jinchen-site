// Encode the offline render at the three sizes used on the homepage.
// node renders/export-column.mjs .cache/column
import { copyFile, mkdir } from 'node:fs/promises';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import sharp from 'sharp';

const source = process.argv[2];
if (!source) throw new Error('Supply the output directory from column_study.py.');
const target = fileURLToPath(new URL('../public/images/column/', import.meta.url));
await mkdir(target, { recursive: true });
await copyFile(join(source, 'column.svg'), join(target, 'column.svg'));
for (const width of [640, 1000, 1600]) {
  const image = await sharp(join(source, 'column.png'))
    .resize(width)
    .webp({ quality: 90, alphaQuality: 78, effort: 6, smartSubsample: true })
    .toFile(join(target, 'column-' + width + '.webp'));
  console.log(width, image.height, image.size);
}
for (const width of [800, 1600]) {
  const image = await sharp(join(source, 'detail.png'))
    .resize(width)
    .webp({ quality: 88, effort: 6 })
    .toFile(join(target, 'detail-' + width + '.webp'));
  console.log(width, image.height, image.size);
}
