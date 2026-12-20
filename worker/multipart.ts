import { Buffer } from 'node:buffer';
import { getMultipartBoundary, MultipartPart } from '@remix-run/multipart-parser';

export class LimitExceeded extends Error {}

// The package's high-level iterator retains every chunk until the entire part
// ends. Use its header decoder, but expose the body as a backpressured iterator.
export async function* multipart(request: Request, maxBytes: number) {
  const boundary = getMultipartBoundary(request.headers.get('Content-Type') ?? '');
  if (!boundary || boundary.length > 70 || !/^[\x20-\x7e]+$/.test(boundary) || !request.body) {
    throw new Error('Bad boundary');
  }
  const reader = request.body.getReader();
  let pending = Buffer.alloc(0);
  let received = 0;
  // Bound JS work for deliberately fragmented streams and repetitive near-markers.
  // Allow a full body in 1 kB reads (also covers 1024-byte chunks).
  const maxReads = Math.max(4096, Math.ceil(maxBytes / 1000));
  let reads = 0;
  let falseDelimiters = 0;

  let remainder: Uint8Array = new Uint8Array(0);
  async function more(allowEnd = false) {
    if (!remainder.length) {
      const { done, value } = await reader.read();
      if (done && allowEnd) return false;
      if (done) throw new Error('Truncated form');
      received += value.length;
      if (++reads > maxReads || received > maxBytes) throw new LimitExceeded();
      remainder = value;
    }
    const next = Buffer.from(remainder.buffer, remainder.byteOffset, Math.min(remainder.length, 65536));
    pending = pending.length ? Buffer.concat([pending, next]) : next;
    remainder = remainder.subarray(65536);
    return true;
  }

  async function* until(marker: Buffer, delimiter = false) {
    let scan = 0;
    for (;;) {
      const index = pending.indexOf(marker, scan);
      if (index >= 0 && delimiter) {
        while (pending.length < index + marker.length + 2) await more();
        const suffix = pending.toString('latin1', index + marker.length, index + marker.length + 2);
        if (suffix !== '--' && suffix !== '\r\n') {
          // A boundary-like sequence in binary data is file content.
          if (++falseDelimiters > 256) throw new LimitExceeded();
          scan = index + 1;
          continue;
        }
      }
      if (index >= 0) {
        if (index) yield pending.subarray(0, index);
        pending = pending.subarray(index + marker.length);
        return;
      }
      // Keep only a possible split delimiter. Usually the entire network
      // chunk can pass through without being copied into the next one.
      const tail = Math.max(scan, pending.length - marker.length + 1);
      const cr = pending.indexOf(13, tail);
      const end = cr < 0 ? pending.length : cr;
      scan = 0;
      if (end > 0) {
        yield pending.subarray(0, end);
        pending = pending.subarray(end);
      }
      await more();
    }
  }

  const start = Buffer.from('--' + boundary);
  const marker = Buffer.from('\r\n--' + boundary);
  try {
    while (pending.length < start.length) await more();
    if (!pending.subarray(0, start.length).equals(start)) throw new Error('Bad opening');
    pending = pending.subarray(start.length);
    for (let count = 0; ; count++) {
      while (pending.length < 2) await more();
      const suffix = pending.toString('latin1', 0, 2);
      pending = pending.subarray(2);
      if (suffix === '--') {
        while (pending.length < 2) {
          if (!await more(!pending.length)) return;
        }
        if (pending.toString('latin1', 0, 2) !== '\r\n') throw new Error('Bad closing');
        return;
      }
      if (suffix !== '\r\n') throw new Error('Malformed form');
      if (count >= 48) throw new LimitExceeded();
      const header = await collect(until(Buffer.from('\r\n\r\n')), 8192);
      const part = new MultipartPart(header, []);
      yield { field: part.name, filename: part.filename, body: until(marker, true) };
    }
  } finally {
    await reader.cancel().catch(() => {});
    reader.releaseLock();
  }
}

export async function collect(body: AsyncIterable<Uint8Array>, limit: number) {
  const chunks = [];
  let size = 0;
  for await (const chunk of body) {
    size += chunk.length;
    if (size > limit) throw new LimitExceeded();
    chunks.push(chunk);
  }
  return Buffer.concat(chunks);
}
