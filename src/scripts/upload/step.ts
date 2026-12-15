/** 3D preview of a STEP file. This module, three.js and the worker load only when one is picked. */
import {
  AmbientLight,
  Box3,
  BufferAttribute,
  BufferGeometry,
  DirectionalLight,
  DoubleSide,
  EdgesGeometry,
  Group,
  LineBasicMaterial,
  LineSegments,
  Mesh,
  MeshStandardMaterial,
  PerspectiveCamera,
  Scene,
  Sphere,
  WebGLRenderer,
} from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { PreviewNote, runWorker, type PreviewContext } from './shared';
import type { StepMesh, StepReply } from './step.worker';

/** Above this many triangles the edge lines are left out, so that turning stays smooth. */
const MAX_EDGE_TRIANGLES = 300_000;

/** Files are read one at a time: each reader needs its own memory. */
let queue: Promise<unknown> = Promise.resolve();

export function stepPreview(context: PreviewContext): Promise<string> {
  const run = queue.then(() => preview(context));
  queue = run.catch(() => {});
  return run;
}

async function preview({ host, file, signal, progress }: PreviewContext): Promise<string> {
  signal.throwIfAborted();
  progress('Loading the 3D viewer…', 0);
  const data = await file.arrayBuffer();
  const worker = new Worker(new URL('./step.worker.ts', import.meta.url), { type: 'module' });
  let meshes: StepMesh[] = [];
  await runWorker<StepReply>(worker, data, signal, 120, (reply, finish) => {
    if (reply.type === 'loading') progress('Loading the 3D viewer…', reply.share);
    if (reply.type === 'reading') progress('Reading the model…', null);
    if (reply.type === 'done') {
      meshes = reply.meshes;
      finish();
    }
  });
  meshes = meshes.filter((m) => m.index.length > 0);
  if (!meshes.length) {
    throw new PreviewNote(
      'This STEP file holds no 3D shape to show. If it is an assembly, export it as one file. You can still send it.',
    );
  }
  show(host, file.name, meshes, signal);
  const bodies = meshes.length === 1 ? '1 body' : `${meshes.length} bodies`;
  return `3D preview, ${bodies}. Drag to turn it, or use the buttons or the arrow, plus and minus keys.`;
}

function show(host: HTMLElement, name: string, meshes: StepMesh[], signal: AbortSignal) {
  let renderer: WebGLRenderer;
  try {
    renderer = new WebGLRenderer({ antialias: true, alpha: true });
  } catch {
    throw new PreviewNote("Your browser can't show 3D models. Your file is still attached and will be sent.");
  }
  const steel = new MeshStandardMaterial({
    color: 0xb3bdc5,
    metalness: 0.15,
    roughness: 0.62,
    side: DoubleSide,
    // Pushes faces back a little, so the edge lines on them stay clean.
    polygonOffset: true,
    polygonOffsetFactor: 1,
    polygonOffsetUnits: 1,
  });
  const ink = new LineBasicMaterial({ color: 0x33414d });
  const model = new Group();
  const withEdges = meshes.reduce((n, m) => n + m.index.length / 3, 0) <= MAX_EDGE_TRIANGLES;
  const geometries: BufferGeometry[] = [];
  for (const m of meshes) {
    const geometry = new BufferGeometry();
    geometry.setAttribute('position', new BufferAttribute(m.position, 3));
    geometry.setIndex(new BufferAttribute(m.index, 1));
    if (m.normal) geometry.setAttribute('normal', new BufferAttribute(m.normal, 3));
    else geometry.computeVertexNormals();
    geometries.push(geometry);
    model.add(new Mesh(geometry, steel));
    if (withEdges) {
      const edges = new EdgesGeometry(geometry, 25);
      geometries.push(edges);
      model.add(new LineSegments(edges, ink));
    }
  }
  const ball = new Box3().setFromObject(model).getBoundingSphere(new Sphere());
  const radius = ball.radius || 1;
  model.position.sub(ball.center);

  const scene = new Scene();
  const camera = new PerspectiveCamera(32, 1, radius / 50, radius * 50);
  camera.up.set(0, 0, 1); // STEP models stand on the XY plane
  const key = new DirectionalLight(0xffffff, 2.4);
  key.position.set(0.6, 0.9, 1.1);
  camera.add(key);
  scene.add(model, camera, new AmbientLight(0xffffff, 1.5));

  const canvas = renderer.domElement;
  canvas.tabIndex = 0;
  canvas.setAttribute('role', 'img');
  canvas.setAttribute(
    'aria-label',
    `3D preview of ${name}. Arrow keys turn it, plus and minus zoom, 0 resets the view.`,
  );
  const controls = new OrbitControls(camera, canvas);
  controls.enablePan = false;
  controls.minDistance = radius * 0.6;
  controls.maxDistance = radius * 12;
  // The page must stay scrollable: the wheel zooms only while the model has
  // focus, and on a touch screen an up or down swipe scrolls the page.
  controls.enableZoom = false;
  canvas.style.touchAction = 'pan-y';
  canvas.addEventListener('pointerdown', () => canvas.focus({ preventScroll: true }));
  canvas.addEventListener('focus', () => (controls.enableZoom = true));
  canvas.addEventListener('blur', () => (controls.enableZoom = false));

  const draw = () => renderer.render(scene, camera);
  const fit = () => {
    const half = ((camera.fov / 2) * Math.PI) / 180;
    const narrow = Math.min(half, Math.atan(Math.tan(half) * camera.aspect));
    camera.position.set(1, -1.25, 0.8).setLength((radius / Math.sin(narrow)) * 1.04);
    controls.target.set(0, 0, 0);
    controls.update();
    draw();
  };
  const turn = (around: number, up: number) => {
    const length = camera.position.length();
    const azimuth = Math.atan2(camera.position.y, camera.position.x) + around;
    const tilt = Math.acos(camera.position.z / length) - up;
    const polar = Math.min(Math.PI - 0.05, Math.max(0.05, tilt));
    camera.position.set(
      length * Math.sin(polar) * Math.cos(azimuth),
      length * Math.sin(polar) * Math.sin(azimuth),
      length * Math.cos(polar),
    );
    controls.update();
    draw();
  };
  const zoom = (factor: number) => {
    const length = camera.position.length() * factor;
    camera.position.setLength(Math.min(controls.maxDistance, Math.max(controls.minDistance, length)));
    controls.update();
    draw();
  };
  controls.addEventListener('change', draw);

  const actions: Record<string, () => void> = {
    ArrowLeft: () => turn(-0.2, 0),
    ArrowRight: () => turn(0.2, 0),
    ArrowUp: () => turn(0, 0.2),
    ArrowDown: () => turn(0, -0.2),
    '+': () => zoom(0.82),
    '=': () => zoom(0.82),
    '-': () => zoom(1.22),
    '0': fit,
  };
  canvas.addEventListener('keydown', (event) => {
    if (event.ctrlKey || event.metaKey || event.altKey || !actions[event.key]) return;
    event.preventDefault();
    actions[event.key]();
  });

  const bar = document.createElement('div');
  bar.className = 'up-tools';
  for (const [label, text, action] of [
    ['Turn left', '←', actions.ArrowLeft],
    ['Turn right', '→', actions.ArrowRight],
    ['Zoom in', '+', actions['+']],
    ['Zoom out', '−', actions['-']],
    ['Reset view', 'Reset', fit],
  ] as const) {
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = text;
    button.setAttribute('aria-label', label);
    button.addEventListener('click', action);
    bar.append(button);
  }
  host.append(canvas, bar);

  let first = true;
  const resize = () => {
    const width = host.clientWidth;
    if (!width) return;
    const height = Math.round(Math.min(420, Math.max(240, width * 0.62)));
    renderer.setPixelRatio(Math.min(2, devicePixelRatio));
    renderer.setSize(width, height);
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
    if (first) fit();
    else draw();
    first = false;
  };
  const observer = new ResizeObserver(resize);
  observer.observe(host);

  signal.addEventListener('abort', () => {
    observer.disconnect();
    controls.dispose();
    geometries.forEach((g) => g.dispose());
    steel.dispose();
    ink.dispose();
    renderer.dispose();
    renderer.forceContextLoss();
  });
}
