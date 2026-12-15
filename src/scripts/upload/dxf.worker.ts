/** Reads a DXF file (dxf-parser, MIT) and flattens it into polylines for one SVG. */
import DxfParser from 'dxf-parser';

export interface DxfText {
  x: number;
  y: number;
  height: number;
  /** Degrees, clockwise, as SVG counts them. */
  turn: number;
  anchor: 'start' | 'middle' | 'end';
  text: string;
}
export interface DxfPicture {
  /** SVG path data, y pointing down, starting near 0,0; the longer side is 1000. */
  path: string;
  texts: DxfText[];
  width: number;
  height: number;
  shapes: number;
}
export type DxfReply =
  | { type: 'done'; picture: DxfPicture }
  | { type: 'empty' }
  | { type: 'binary' }
  | { type: 'too-complex' }
  | { type: 'failed' };

type Point = [number, number];
/** [a, b, c, d, e, f]: x' = ax + cy + e, y' = bx + dy + f */
type Matrix = [number, number, number, number, number, number];

const MAX_POINTS = 1_500_000;
const MAX_TEXTS = 5_000;
const MAX_INSERTS = 200_000;
const MAX_DEPTH = 12;
const TAU = Math.PI * 2;
const RAD = Math.PI / 180;
const MIRROR: Matrix = [-1, 0, 0, 1, 0, 0];

class TooComplex extends Error {}

const number = (n: unknown, fallback = 0) =>
  typeof n === 'number' && Number.isFinite(n) ? n : fallback;
const point = (p: any): Point => [p.x, p.y];

const multiply = (m: Matrix, n: Matrix): Matrix => [
  m[0] * n[0] + m[2] * n[1],
  m[1] * n[0] + m[3] * n[1],
  m[0] * n[2] + m[2] * n[3],
  m[1] * n[2] + m[3] * n[3],
  m[0] * n[4] + m[2] * n[5] + m[4],
  m[1] * n[4] + m[3] * n[5] + m[5],
];

function arc(cx: number, cy: number, r: number, start: number, sweep: number): Point[] {
  const n = Math.max(2, Math.ceil(Math.abs(sweep) / (TAU / 72)));
  return Array.from({ length: n + 1 }, (_, i): Point => {
    const t = start + (sweep * i) / n;
    return [cx + r * Math.cos(t), cy + r * Math.sin(t)];
  });
}

/** End angle minus start angle, always going forward and never more than one turn. */
function sweepOf(start: number, end: number) {
  const sweep = (((end - start) % TAU) + TAU) % TAU;
  return sweep < 1e-9 ? TAU : sweep;
}

/** Points of a polyline whose vertices may carry a bulge (an arc to the next vertex). */
function bulged(vertices: any[], closed: boolean): Point[] {
  const out: Point[] = [];
  const count = vertices.length;
  for (let i = 0; i < count; i++) {
    const a = vertices[i];
    const b = vertices[(i + 1) % count];
    out.push(point(a));
    const bulge = number(a.bulge);
    if (bulge && (closed || i < count - 1)) {
      const k = (1 - bulge * bulge) / (4 * bulge);
      const cx = (a.x + b.x) / 2 - (b.y - a.y) * k;
      const cy = (a.y + b.y) / 2 + (b.x - a.x) * k;
      const start = Math.atan2(a.y - cy, a.x - cx);
      const r = Math.hypot(a.x - cx, a.y - cy);
      out.push(...arc(cx, cy, r, start, 4 * Math.atan(bulge)).slice(1, -1));
    }
  }
  if (closed && count) out.push(point(vertices[0]));
  return out;
}

/** De Boor's algorithm. The parser doesn't read weights, so rational curves are approximate. */
function spline(e: any): Point[] {
  const control: any[] = e.controlPoints ?? [];
  const knots: number[] = e.knotValues ?? [];
  const degree = number(e.degreeOfSplineCurve, 3);
  if (control.length <= degree || knots.length < control.length + degree + 1) {
    return (e.fitPoints?.length ? e.fitPoints : control).map(point);
  }
  const from = knots[degree];
  const to = knots[control.length];
  const n = Math.min(400, control.length * 12);
  const out: Point[] = [];
  for (let i = 0; i <= n; i++) {
    const t = from + ((to - from) * i) / n;
    let k = degree;
    while (k < control.length - 1 && t >= knots[k + 1]) k++;
    const d = Array.from({ length: degree + 1 }, (_, j) => point(control[j + k - degree]));
    for (let r = 1; r <= degree; r++) {
      for (let j = degree; j >= r; j--) {
        const low = knots[j + k - degree];
        const span = knots[j + 1 + k - r] - low;
        const s = span ? (t - low) / span : 0;
        d[j] = [(1 - s) * d[j - 1][0] + s * d[j][0], (1 - s) * d[j - 1][1] + s * d[j][1]];
      }
    }
    out.push(d[degree]);
  }
  return out;
}

/** Drops the formatting codes of MTEXT and the %% codes of TEXT. */
const plainText = (text: string) =>
  text
    .replace(/\\P/g, ' ')
    .replace(/\\S([^;]*);/g, (_, s: string) => s.replace(/[#^]/, '/'))
    .replace(/\\[ACFHQTWacfhqtwp][^;\\{}]*;/g, '')
    .replace(/\\[LlOoKk]/g, '')
    .replace(/\\~/g, ' ')
    .replace(/[{}]/g, '')
    .replace(/%%[cC]/g, '⌀')
    .replace(/%%[dD]/g, '°')
    .replace(/%%[pP]/g, '±')
    .replace(/%%[uUoO]/g, '')
    .trim()
    .slice(0, 300);

function draw(dxf: any): DxfPicture | null {
  const lines: Point[][] = [];
  const texts: DxfText[] = [];
  const layers = dxf.tables?.layer?.layers ?? {};
  const blocks = dxf.blocks ?? {};
  let points = 0;
  let inserts = 0;
  let [x0, y0, x1, y1] = [Infinity, Infinity, -Infinity, -Infinity];

  const place = (m: Matrix, [x, y]: Point): Point => [
    m[0] * x + m[2] * y + m[4],
    m[1] * x + m[3] * y + m[5],
  ];
  const cover = ([x, y]: Point) => {
    x0 = Math.min(x0, x);
    y0 = Math.min(y0, y);
    x1 = Math.max(x1, x);
    y1 = Math.max(y1, y);
  };
  const add = (m: Matrix, raw: Point[]) => {
    const line = raw.map((p) => place(m, p)).filter(([x, y]) => Number.isFinite(x) && Number.isFinite(y));
    if (line.length < 2) return;
    points += line.length;
    if (points > MAX_POINTS) throw new TooComplex();
    line.forEach(cover);
    lines.push(line);
  };
  /** `drop` moves the baseline down by that share of the text height. */
  const label = (
    m: Matrix,
    at: any,
    height: number,
    degrees: number,
    raw: unknown,
    anchor: DxfText['anchor'],
    drop: number,
  ) => {
    const text = plainText(String(raw ?? ''));
    if (!at || !text || texts.length >= MAX_TEXTS) return;
    const tall = number(height, 1);
    const size = tall * Math.hypot(m[2], m[3]);
    const a = degrees * RAD;
    const [x, y] = place(m, [at.x + Math.sin(a) * drop * tall, at.y - Math.cos(a) * drop * tall]);
    if (!(size > 0) || !Number.isFinite(x) || !Number.isFinite(y)) return;
    const turn = Math.atan2(
      m[1] * Math.cos(a) + m[3] * Math.sin(a),
      m[0] * Math.cos(a) + m[2] * Math.sin(a),
    );
    texts.push({ x, y, height: size, turn: -turn / RAD, anchor, text });
    const length = text.length * size * 0.75;
    const before = anchor === 'end' ? length : anchor === 'middle' ? length / 2 : 0;
    for (const [along, up] of [[-before, 0], [length - before, 0], [-before, size], [length - before, size]]) {
      cover([
        x + Math.cos(turn) * along - Math.sin(turn) * up,
        y + Math.sin(turn) * along + Math.cos(turn) * up,
      ]);
    }
  };

  const walk = (entities: any[], m: Matrix, depth: number) => {
    for (const e of entities) {
      const layer = layers[e.layer];
      if (e.visible === false || layer?.visible === false || layer?.frozen) continue;
      // Shapes drawn on the back of the plane are stored mirrored.
      const back = number(e.extrusionDirectionZ ?? e.extrusionDirection?.z, 1) < 0;
      const own = back ? multiply(m, MIRROR) : m;
      switch (e.type) {
        case 'LINE':
          add(m, (e.vertices ?? []).map(point));
          break;
        case 'LWPOLYLINE':
        case 'POLYLINE':
          if (e.isPolyfaceMesh || e.is3dPolygonMesh) break;
          add(own, bulged((e.vertices ?? []).filter((v: any) => !v.splineControlPoint), Boolean(e.shape)));
          break;
        case 'CIRCLE':
          add(own, arc(e.center.x, e.center.y, e.radius, 0, TAU));
          break;
        case 'ARC': {
          const start = number(e.startAngle);
          add(own, arc(e.center.x, e.center.y, e.radius, start, sweepOf(start, number(e.endAngle))));
          break;
        }
        case 'ELLIPSE': {
          const { x: ax, y: ay } = e.majorAxisEndPoint;
          const side = number(e.axisRatio, 1) * (back ? -1 : 1);
          const start = number(e.startAngle);
          add(
            m,
            arc(0, 0, 1, start, sweepOf(start, number(e.endAngle, TAU))).map(
              ([c, s]): Point => [e.center.x + ax * c - ay * side * s, e.center.y + ay * c + ax * side * s],
            ),
          );
          break;
        }
        case 'SPLINE':
          add(m, spline(e));
          break;
        case 'SOLID': {
          const p = e.points ?? [];
          if (p.length >= 3) add(own, [p[0], p[1], p[3] ?? p[2], p[2], p[0]].map(point));
          break;
        }
        case '3DFACE':
          add(m, [...(e.vertices ?? []), e.vertices?.[0]].filter(Boolean).map(point));
          break;
        case 'TEXT': {
          const aligned = (e.halign || e.valign) && e.endPoint;
          const anchor = e.halign === 2 ? 'end' : e.halign === 1 || e.halign === 4 ? 'middle' : 'start';
          const drop = e.valign === 3 ? 1 : e.valign === 2 || e.halign === 4 ? 0.5 : 0;
          const at = aligned ? e.endPoint : e.startPoint;
          label(own, at, e.textHeight, number(e.rotation), e.text, anchor, drop);
          break;
        }
        case 'MTEXT': {
          const spot = number(e.attachmentPoint, 1) - 1;
          const v = e.directionVector;
          const degrees = v ? Math.atan2(v.y, v.x) / RAD : number(e.rotation);
          const anchor = (['start', 'middle', 'end'] as const)[spot % 3] ?? 'start';
          label(m, e.position, e.height, degrees, e.text, anchor, [1, 0.5, 0][Math.floor(spot / 3)] ?? 1);
          break;
        }
        case 'DIMENSION': {
          const block = blocks[e.block];
          if (block?.entities && depth < MAX_DEPTH) walk(block.entities, m, depth + 1);
          break;
        }
        case 'INSERT': {
          const block = blocks[e.name];
          if (!block?.entities || depth >= MAX_DEPTH) break;
          const a = number(e.rotation) * RAD;
          const [sx, sy] = [number(e.xScale, 1), number(e.yScale, 1)];
          const [cos, sin] = [Math.cos(a), Math.sin(a)];
          const base = block.position ?? { x: 0, y: 0 };
          const set = multiply(own, [cos, sin, -sin, cos, number(e.position?.x), number(e.position?.y)]);
          const columns = Math.max(1, number(e.columnCount, 1));
          const rows = Math.max(1, number(e.rowCount, 1));
          for (let c = 0; c < columns; c++) {
            for (let r = 0; r < rows; r++) {
              if (++inserts > MAX_INSERTS) throw new TooComplex();
              const dx = c * number(e.columnSpacing) - number(base.x) * sx;
              const dy = r * number(e.rowSpacing) - number(base.y) * sy;
              walk(block.entities, multiply(set, [sx, 0, 0, sy, dx, dy]), depth + 1);
            }
          }
          break;
        }
      }
    }
  };

  const all: any[] = dxf.entities ?? [];
  const model = all.filter((e) => !e.inPaperSpace);
  walk(model.length ? model : all, [1, 0, 0, 1, 0, 0], 0);
  if (!lines.length && !texts.length) return null;

  // Scaled to a fixed size, so the numbers in the path stay short in any unit.
  const k = 1000 / (Math.max(x1 - x0, y1 - y0) || 1);
  const x = (v: number) => Math.round((v - x0) * k * 100) / 100;
  const y = (v: number) => Math.round((y1 - v) * k * 100) / 100;
  return {
    path: lines.map((line) => 'M' + line.map((p) => `${x(p[0])} ${y(p[1])}`).join('L')).join(''),
    texts: texts.map((t) => ({ ...t, x: x(t.x), y: y(t.y), height: t.height * k })),
    width: (x1 - x0) * k,
    height: (y1 - y0) * k,
    shapes: lines.length,
  };
}

/** UTF-8, or for files older than AutoCAD 2007 the code page named in the header. */
function decode(data: ArrayBuffer): string {
  try {
    return new TextDecoder('utf-8', { fatal: true }).decode(data);
  } catch {
    const head = new TextDecoder('windows-1252').decode(data.slice(0, 4000));
    const page = /ANSI_(\d+)/.exec(head)?.[1] ?? '1252';
    const asian: Record<string, string> = { 936: 'gbk', 950: 'big5', 932: 'shift_jis', 949: 'euc-kr' };
    try {
      return new TextDecoder(asian[page] ?? `windows-${page}`).decode(data);
    } catch {
      return new TextDecoder('windows-1252').decode(data);
    }
  }
}

self.onmessage = (event: MessageEvent<ArrayBuffer>) => {
  const reply = (message: DxfReply) => (self as unknown as Worker).postMessage(message);
  try {
    const text = decode(event.data);
    if (text.startsWith('AutoCAD Binary DXF')) return reply({ type: 'binary' });
    const dxf = new DxfParser().parseSync(text);
    if (!dxf) return reply({ type: 'failed' });
    const picture = draw(dxf);
    reply(picture ? { type: 'done', picture } : { type: 'empty' });
  } catch (error) {
    reply({ type: error instanceof TooComplex ? 'too-complex' : 'failed' });
  }
};
