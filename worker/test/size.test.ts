import { env } from 'cloudflare:workers';
import { UploadBatch } from '../uploads';
import { expect, it } from 'vitest';
import { readSubmission } from '../form';
import worker from '../index';
import type { Env } from '../types';

const MB = 1024 * 1024;

// Produce real byte counts without allocating a second 50 MB FormData or a
// Content-Length hint. These cases exercise the streaming parser's limits.
function request(sizes: number[], html = false) {
  const encoder = new TextEncoder();
  function* chunks() {
    for (const [field, value] of Object.entries({
      name: 'Buyer', email: 'buyer@site.test', message: 'Please quote this part', consent: 'true',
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

it('accepts exactly 20 MB per file and 50 MB total', async () => {
  const sizes = [20 * MB, 20 * MB, 10 * MB];
  const batch = new UploadBatch((env as unknown as Env).FILES, crypto.randomUUID(), new Date().toISOString());
  try {
    expect(await readSubmission(request(sizes), batch)).toBeTruthy();
    expect(batch.files.map((file) => file.size)).toEqual(sizes);
    await batch.commit();
    for (const file of batch.files) expect((await (env as unknown as Env).FILES.head(file.key))?.size).toBe(file.size);
  } finally { await batch.abort(); }
});

it('refuses a single file one byte over and redirects HTML clients', async () => {
  const sizes = [20 * MB + 1];
  expect((await worker.fetch(request(sizes), env as unknown as Env)).status).toBe(413);
  const html = await worker.fetch(request(sizes, true), env as unknown as Env);
  expect(html.status).toBe(303);
  expect(html.headers.get('Location')).toBe('/contact/?error=too_large');
});

it('refuses files totaling one byte too many without a Content-Length', async () => {
  const response = await worker.fetch(request([20 * MB, 20 * MB, 10 * MB + 1]), env as unknown as Env);
  expect(response.status).toBe(413);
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
  const { multipart, collect } = await import('../multipart');
  const read = async (text: string) => {
    const result = [];
    for await (const p of multipart(make(text), 4096)) {
      result.push(new TextDecoder().decode(await collect(p.body, 1024)));
    }
    return result;
  };
  expect(await read(body)).toEqual([content]);
  await expect(read(body.slice(0, -5))).rejects.toThrow();
});

it('streams bounded blocks into R2 before the client finishes sending', async () => {
  let reachedEnd = false;
  const blocks: number[] = [];
  const bucket = {
    async createMultipartUpload() {
      return {
        async uploadPart(partNumber: number, stream: ReadableStream<Uint8Array>) {
          if (partNumber === 1) expect(reachedEnd).toBe(false);
          expect(stream).toBeInstanceOf(ReadableStream);
          let size = 0;
          for await (const chunk of stream) {
            expect(chunk.length).toBeLessThanOrEqual(65536);
            size += chunk.length;
          }
          blocks.push(size);
          return { partNumber, etag: 'test' };
        },
        async abort() {},
      };
    },
  } as unknown as R2Bucket;
  const batch = new UploadBatch(bucket, crypto.randomUUID(), new Date().toISOString());
  async function* body() {
    for (let i = 0; i < 81; i++) yield new Uint8Array(65536);
    reachedEnd = true;
  }
  await batch.stage('a.pdf', body());
  expect(blocks).toEqual([5 * MB, 65536]);
  await batch.abort();
});
