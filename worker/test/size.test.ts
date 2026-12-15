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
  const form = await readSubmission(request(sizes));
  expect(form?.uploads.map((upload) => upload.part.size)).toEqual(sizes);
});

it('refuses a single file one byte over and redirects HTML clients', async () => {
  const sizes = [20 * MB + 1];
  expect((await worker.fetch(request(sizes), {} as Env)).status).toBe(413);
  const html = await worker.fetch(request(sizes, true), {} as Env);
  expect(html.status).toBe(303);
  expect(html.headers.get('Location')).toBe('/contact/?error=too_large');
});

it('refuses files totaling one byte too many without a Content-Length', async () => {
  const response = await worker.fetch(request([20 * MB, 20 * MB, 10 * MB + 1]), {} as Env);
  expect(response.status).toBe(413);
});
