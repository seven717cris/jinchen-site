// Run after exporting the two homepage studies. Preserve the product register
// and derive all design declarations and geometry from the corresponding originals.
import { access, readFile, writeFile } from 'node:fs/promises';
const file = new URL('../compliance/renders.json', import.meta.url);
const data = JSON.parse(await readFile(file, 'utf8'));
const date = process.argv[2];
if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) throw new Error('Supply the render date as YYYY-MM-DD.');
const studies = [
  {
    id: 'home-column',
    product: 'Column base plate, studio and detail views',
    source: 'base-embedded-plates',
    files: ['column-640.webp', 'column-1000.webp', 'column-1600.webp', 'detail-800.webp', 'detail-1600.webp'],
    drawing: 'images/column/column.svg',
    script: 'renders/column_study.py',
    exportScript: 'renders/export-column.mjs',
    view: { azimuth: -37, elevation: 30, projection: 'orthographic', detailLens: 74 },
  },
  {
    id: 'home-cage',
    product: 'Anchor bolt cage, assembly illustration',
    source: 'anchor-bolt-cages',
    files: ['cage.webp', 'cage.webm', 'cage.mp4'],
    script: 'renders/cage_motion.py',
    exportScript: 'renders/export-cage.mjs',
    view: { azimuth: [-88, -31], elevation: [37, 24], projection: 'orthographic', frames: 96, fps: 24 },
  },
];
for (const study of studies) {
  const original = data.renders.find((item) => item.id === study.source);
  if (!original) throw new Error('Missing product: ' + study.source);
  const files = study.files.map((name) => 'images/column/' + name);
  for (const name of [...files, study.drawing].filter(Boolean)) {
    await access(new URL('../public/' + name, import.meta.url));
  }
  const entry = {
    ...study, files, caption: original.caption, parameters: original.parameters,
    lighting: 'Studio area lights only. No external image or background.',
    ownDesign: original.ownDesign, renderedOn: date, blender: '5.3.1',
  };
  const index = data.renders.findIndex((item) => item.id === study.id);
  if (index === -1) data.renders.push(entry);
  else data.renders[index] = entry;
}
await writeFile(file, JSON.stringify(data, null, 2) + '\n');
