/** Drawing preview of a DXF file. This module and its worker load only when one is picked. */
import { msg, translated } from '../messages';
import type { DxfPicture, DxfReply } from './dxf.worker';
import { PreviewNote, runWorker, TOO_SLOW, type PreviewContext } from './shared';

const NOTES: Partial<Record<DxfReply['type'], string>> = {
  binary: "This is a binary DXF, which can't be previewed here. You can still send it.",
  empty: 'This DXF holds nothing we can draw here. You can still send it.',
  'too-complex': TOO_SLOW,
};

/** Everything from the file goes in as attributes and text nodes, never as markup. */
function svg(tag: string, attributes: Record<string, string | number>) {
  const el = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (const [key, value] of Object.entries(attributes)) el.setAttribute(key, String(value));
  return el;
}

export async function dxfPreview({ host, file, signal, progress }: PreviewContext): Promise<string> {
  progress('Reading the drawing…', null);
  const data = await file.arrayBuffer();
  const worker = new Worker(new URL('./dxf.worker.ts', import.meta.url), { type: 'module' });
  const result: { picture?: DxfPicture; note?: string } = {};
  await runWorker<DxfReply>(worker, data, signal, 60, (reply, finish) => {
    if (reply.type === 'done') result.picture = reply.picture;
    else result.note = NOTES[reply.type];
    finish();
  });
  if (!result.picture) throw new PreviewNote(result.note);
  const { path, texts, width, height, shapes } = result.picture;

  const pad = Math.max(width, height) * 0.04;
  const picture = svg('svg', {
    viewBox: `${-pad} ${-pad} ${width + pad * 2} ${height + pad * 2}`,
    role: 'img',
    'aria-label': translated ? `${msg('Drawing preview')} ${file.name}` : `Drawing preview of ${file.name}`,
  });
  picture.append(
    svg('path', {
      d: path,
      fill: 'none',
      stroke: 'currentColor',
      'stroke-width': 1.2,
      'stroke-linejoin': 'round',
      'vector-effect': 'non-scaling-stroke',
    }),
  );
  for (const t of texts) {
    const text = svg('text', {
      // DXF gives the height of capitals, SVG the size of the font.
      'font-size': t.height * 1.35,
      fill: 'currentColor',
      'text-anchor': t.anchor,
      transform: `translate(${t.x} ${t.y}) rotate(${t.turn})`,
    });
    text.textContent = t.text;
    picture.append(text);
  }
  host.append(picture);
  if (translated) return msg('Drawing preview') + ' · ' + shapes + '. ' + msg('The preview omits hatching and may use different fonts.');
  return `Drawing preview, ${shapes} ${shapes === 1 ? 'line or curve' : 'lines and curves'}. Hatching isn't shown, and fonts may look different.`;
}
