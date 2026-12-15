/**
 * Reads a STEP file with OpenCascade (occt-import-js, LGPL-2.1, loaded as a
 * separate .wasm file) and sends back triangles. Runs only after a visitor
 * picks a STEP file. The library builds functions at run time, so this
 * worker's own response allows 'unsafe-eval' (public/_headers,
 * /_astro/workers/*); the page itself doesn't.
 */
import occtimportjs from 'occt-import-js';
import wasmUrl from 'occt-import-js/dist/occt-import-js.wasm?url';

export interface StepMesh {
  position: Float32Array<ArrayBuffer>;
  normal: Float32Array<ArrayBuffer> | null;
  index: Uint32Array<ArrayBuffer>;
}
export type StepReply =
  | { type: 'loading'; share: number }
  | { type: 'reading' }
  | { type: 'done'; meshes: StepMesh[] }
  | { type: 'failed' }
  | { type: 'not-loaded' };

/** Size of the .wasm file. The Content-Length header can't be used: it is missing or smaller when compressed. */
const WASM_BYTES = 7_604_031;

const send = (reply: StepReply, transfer: Transferable[] = []) =>
  (self as unknown as Worker).postMessage(reply, transfer);

async function loadWasm(): Promise<Uint8Array> {
  const response = await fetch(wasmUrl);
  if (!response.ok || !response.body) throw new Error(`HTTP ${response.status}`);
  const chunks: Uint8Array[] = [];
  let loaded = 0;
  const reader = response.body.getReader();
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    chunks.push(value);
    loaded += value.length;
    send({ type: 'loading', share: Math.min(1, loaded / WASM_BYTES) });
  }
  const all = new Uint8Array(loaded);
  let at = 0;
  for (const chunk of chunks) {
    all.set(chunk, at);
    at += chunk.length;
  }
  return all;
}

self.onmessage = async (event: MessageEvent<ArrayBuffer>) => {
  let occt: Awaited<ReturnType<typeof occtimportjs>>;
  try {
    occt = await occtimportjs({ wasmBinary: await loadWasm(), print: () => {}, printErr: () => {} });
  } catch {
    send({ type: 'not-loaded' });
    return;
  }
  send({ type: 'reading' });
  try {
    const result = occt.ReadStepFile(new Uint8Array(event.data), null);
    if (!result.success) {
      send({ type: 'failed' });
      return;
    }
    const meshes = result.meshes.map((m) => ({
      position: Float32Array.from(m.attributes.position.array),
      normal: m.attributes.normal ? Float32Array.from(m.attributes.normal.array) : null,
      index: Uint32Array.from(m.index.array),
    }));
    send(
      { type: 'done', meshes },
      meshes.flatMap((m) => [m.position.buffer, m.index.buffer, ...(m.normal ? [m.normal.buffer] : [])]),
    );
  } catch {
    send({ type: 'failed' });
  }
};
