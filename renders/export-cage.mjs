// Flatten the generated RGBA sequence onto the order section's white surface.
// Usage: node renders/export-cage.mjs .cache/cage
// FFMPEG may point to an installed ffmpeg binary with libvpx-vp9 and libx264.
import { spawnSync } from 'node:child_process';
import { copyFile, mkdir } from 'node:fs/promises';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import sharp from 'sharp';

const directory = process.argv[2];
if (!directory) throw new Error('Supply the frames from cage_motion.py.');
const target = fileURLToPath(new URL('../public/images/column/', import.meta.url));
const sink = join(directory, 'matted');
await mkdir(sink, { recursive: true });
await mkdir(target, { recursive: true });

for (let i = 0; i < 96; ++i) {
  const name = 'cage-' + String(i).padStart(3, '0') + '.png';
  const frame = sharp(join(directory, name)).flatten({ background: '#fff' });
  await frame.clone().png({ compressionLevel: 1 }).toFile(join(sink, name));
  if (i === 0) await frame.webp({ quality: 86, effort: 6 }).toFile(join(target, 'cage.webp'));
}
const variants = [
  ['webm', '-c:v', 'libvpx-vp9', '-crf', '36', '-b:v', '0', '-row-mt', '1', '-speed', '2'],
  ['mp4', '-c:v', 'libx264', '-crf', '26', '-preset', 'slow', '-movflags', '+faststart'],
];

for (const [extension, ...options] of variants) {
  const file = 'cage.' + extension;
  const result = spawnSync(process.env.FFMPEG || 'ffmpeg', [
    '-y', '-v', 'error', '-framerate', '24', '-i', join(sink, 'cage-%03d.png'),
    '-vf', 'scale=512:512:flags=lanczos,format=yuv420p,hqdn3d=2.8:2.8:6:6',
    '-frames:v', '96', '-an', '-pix_fmt', 'yuv420p', ...options, join(directory, file)
  ], { stdio: 'inherit' });
  if (result.error) throw result.error;
  if (result.status !== 0) throw new Error('Encoding failed for ' + file);
  await copyFile(join(directory, file), join(target, file));
}
