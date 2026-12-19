import { env } from 'cloudflare:workers';
import { UploadBatch } from '../uploads';
import { expect, it, vi } from 'vitest';
import { readSubmission } from '../form';
import worker from '../index';
import schema from '../schema.sql?raw';
import type { Env } from '../types';

const MB = 1024 * 1024;

// Produce real byte counts without allocating a second 5 MB FormData or a
// Content-Length hint. These cases exercise the streaming parser's limits.
function request(sizes: number[], html = false) {
  const encoder = new TextEncoder();
  function* chunks() {
    for (const [field, value] of Object.entries({
      name: 'Buyer', email: 'buyer@site.test', message: 'Please quote this part', consent: 'true', 'cf-turnstile-response': 'test',
    })) {
      yield encoder.encode('--test\r\nContent-Disposition: form-data; name="' + field + '"\r\n\r\n' + value + '\r\n');
    }
    for (const size of sizes) {
      yield encoder.encode('--test\r\nContent-Disposition: form-data; name="files"; filename="a.pdf"\r\n\r\n%PDF');
      for (let left = size - 4; left > 0; left -= 65536) {
        yield new Uint8Array(Math.min(left, 65536));
      }
      yield encoder.encode('\r\n');
    }
    yield encoder.encode('--test--\r\n');
  }
  const source = chunks();
  return new Request('https://site.test/api/inquiry', {
    method: 'POST',
    headers: { Accept: html ? 'text/html' : 'application/json', 'Content-Type': 'multipart/form-data; boundary=test' },
    body: new ReadableStream({
      pull(controller) {
        const next = source.next();
        if (next.done) controller.close();
        else controller.enqueue(next.value);
      },
    }),
  });
}

it.each([[5 * MB], [MB, MB, MB, MB, MB]])('accepts exactly 5 MB total (%i bytes first)', async (...sizes) => {
  const bucket = (env as unknown as Env).FILES;
  const batch = new UploadBatch(bucket, crypto.randomUUID(), new Date().toISOString());
  const verify = vi.fn(async () => {});
  expect(await readSubmission(request(sizes), batch, verify)).toBeTruthy();
  expect(verify).toHaveBeenCalledExactlyOnceWith('test');
  expect(batch.files.map((file) => file.size)).toEqual(sizes);
  await batch.commit();
  for (const file of batch.files) expect((await bucket.head(file.key))?.size).toBe(file.size);
});

it('refuses one byte over, single or combined, without a length hint and releases slots', async () => {
  const { DB } = env as unknown as Env;
  for (const sql of schema.split(';').filter((s) => s.trim())) await DB.prepare(sql).run();
  const put = vi.fn();
  const config = { DB, FILES: { put }, TURNSTILE_SECRET_KEY: 'test', FILE_LINK_SECRET: 'test' } as unknown as Env;
  vi.stubGlobal('fetch', async () => Response.json({ success: true, hostname: 'site.test' }));
  try {
    for (const sizes of [[5 * MB + 1], [MB, MB, MB, MB, MB + 1]]) {
      expect((await worker.fetch(request(sizes), config)).status).toBe(413);
      const html = await worker.fetch(request(sizes, true), config);
      expect(html.status).toBe(303);
      expect(html.headers.get('Location')).toBe('/inquiry/failed/');
    }
    expect(put).not.toHaveBeenCalled();
    expect(await DB.prepare('SELECT * FROM inquiry_slots').first()).toBeNull();
  } finally { vi.unstubAllGlobals(); }
});

it('handles split markers and preserves boundary-like data, rejects a truncated form', async () => {
  const content = '%PDF-1.7\r\n--testXnot-a-delimiter\r\nend';
  const body = '--test\r\nContent-Disposition: form-data; name="files"; filename="a.pdf"\r\n\r\n' +
    content + '\r\n--test--\r\n';
  const make = (text: string) => new Request('https://site.test/api/inquiry', {
    method: 'POST', headers: { 'Content-Type': 'multipart/form-data; boundary=test' },
    body: new ReadableStream({
      start(controller) {
        for (const byte of new TextEncoder().encode(text)) controller.enqueue(new Uint8Array([byte]));
        controller.close();
      },
    }),
  });
  const { multipart, collect, LimitExceeded } = await import('../multipart');
  const read = async (text: string) => {
    const result = [];
    for await (const p of multipart(make(text), 4096)) {
      result.push(new TextDecoder().decode(await collect(p.body, 4096)));
    }
    return result;
  };
  expect(await read(body)).toEqual([content]);
  await expect(read(body.slice(0, -5))).rejects.toThrow();
  const repeated = body.replace(content, '%PDF' + '\r\n--testX!'.repeat(257));
  await expect(read(repeated)).rejects.toBeInstanceOf(LimitExceeded);
});

it('streams bounded chunks to R2 only after authorization and validation', async () => {
  const events: string[] = [];
  let size = 0;
  const bucket = {
    async put(_key: string, stream: ReadableStream<Uint8Array>) {
      events.push('put');
      expect(stream).toBeInstanceOf(ReadableStream);
      for await (const chunk of stream) {
        expect(chunk.length).toBeLessThanOrEqual(65536);
        size += chunk.length;
      }
      return {};
    },
  } as unknown as R2Bucket;
  const batch = new UploadBatch(bucket, crypto.randomUUID(), new Date().toISOString());
  await readSubmission(request([MB + 1]), batch, async () => { events.push('verified'); });
  events.push('validated');
  await batch.commit();
  expect(size).toBe(MB + 1);
  expect(events).toEqual(['verified', 'validated', 'put']);
});

it('rejects oversized framing before opening the body', async () => {
  const req = request([1]);
  req.headers.set('Content-Length', String(6 * MB));
  const gate = vi.fn();
  const batch = new UploadBatch((env as unknown as Env).FILES, crypto.randomUUID(), new Date().toISOString());
  await expect(readSubmission(req, batch, gate)).rejects.toMatchObject({ status: 413 });
  expect(req.bodyUsed).toBe(false);
  expect(gate).not.toHaveBeenCalled();
});
