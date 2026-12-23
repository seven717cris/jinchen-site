// Record the source of the local editorial views and scroll illustration.
// Run after export-studio.mjs and pass the actual rendering date (YYYY-MM-DD).
import { access, readFile, writeFile } from 'node:fs/promises';
const register = new URL('../compliance/renders.json', import.meta.url);
const data = JSON.parse(await readFile(register, 'utf8'));
const date = process.argv[2];
if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) throw new Error('Expected YYYY-MM-DD');
const cage = data.renders.find(item => item.id === 'anchor-bolt-cages');
const studies = [
  {
    id: 'scroll-cage',
    files: ['cage', 'cage-768', 'turn', 'locked'],
    product: 'Anchor bolt cage, scroll-controlled tightening detail',
    source: cage.id,
    script: 'renders/scroll_cage.py',
    projection: 'src/data/projection.json',
    parameters: { ...cage.parameters, nutTravel: 81, turntableFrames: 144, displayTurns: 2 },
    view: { projection: 'orthographic', azimuth: -67.5, elevation: 31 },
    notes: 'Display rotation is slowed for visibility. An illustration only, not installation instructions.',
  },
  {
    id: 'studio-collection',
    files: ['floor-960','floor-1920','rail','tube','frame','ring','plate','weld','single','stack','post'],
    product: 'Steel sections, welded joints, anchor ring and base plates, editorial details',
    script: 'renders/studio_collection.py',
    parameters: {
      units: 'mm', floor: 'floor() in studio_collection.py',
      rail: { count: 7, length: 770, section: [80, 70, 6] },
      tube: { count: 7, length: 760, diameters: [86, 74] },
      frame: { sections: [[100,120,6],[70,120,6],[80,80,5]], feet: [160,160,15] },
      ring: 'anchor-bolt-cages', plate: 'base-embedded-plates',
      weld: { base: [450, 310, 22], tube: [106, 88, 366] },
      single: { plate: [315,325,27], holes: 4, holeDiameter: 44 },
      stack: { plate: 'single', count: 5 }, post: { diameters: [138,116], length: 630 },
    },
    view: { projection: 'orthographic', cameras: 'floor() and detail() in studio_collection.py' },
    notes: 'Illustrative geometry only. Dimensions are for the scene, not published product specifications.',
  },
];
for (const study of studies) {
  const files = study.files.map(key => 'images/studio/' + key + '.webp');
  for (const f of files) await access(new URL('../public/' + f, import.meta.url));
  const entry = {
    ...study, files, exportScript: 'renders/export-studio.mjs',
    caption: cage.caption,
    lighting: 'Procedural materials and studio lights only, no external images.',
    ownDesign: cage.ownDesign, renderedOn: date, blender: '5.3.1',
  };
  const index = data.renders.findIndex(item => item.id === study.id);
  if (index < 0) data.renders.push(entry);
  else data.renders[index] = entry;
}
await writeFile(register, JSON.stringify(data, null, 2) + '\n');
