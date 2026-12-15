import type { Env } from './types';

const WEEK = 7 * 86400;
const encoder = new TextEncoder();
const hex = (bytes: ArrayBuffer) =>
  Array.from(new Uint8Array(bytes), (byte) => byte.toString(16).padStart(2, '0')).join('');

async function key(secret: string) {
  return crypto.subtle.importKey('raw', encoder.encode(secret), { name: 'HMAC', hash: 'SHA-256' },
    false, ['sign', 'verify']);
}

// Separate MAC domains so the IP digest cannot be used as a file signature.
export async function ipHash(secret: string, ip: string) {
  return hex(await crypto.subtle.sign('HMAC', await key(secret), encoder.encode('ip:' + ip)));
}

export function folder(id: string, date: string) {
  return 'inq/' + date.slice(0, 4) + '/' + date.slice(5, 7) + '/' + id + '/';
}

const payload = (path: string, exp: number) => encoder.encode('file:' + path + ':' + exp);

export async function fileLink(secret: string, origin: string, id: string, n: number, createdAt: string) {
  const exp = Math.floor(Date.parse(createdAt) / 1000) + WEEK;
  const path = '/api/files/' + id + '/' + n;
  const sig = hex(await crypto.subtle.sign('HMAC', await key(secret), payload(path, exp)));
  return origin + path + '?exp=' + exp + '&sig=' + sig;
}

export async function download(request: Request, env: Env) {
  const url = new URL(request.url);
  const match = /^\/api\/files\/([a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12})\/([1-5])$/.exec(url.pathname);
  const params = url.searchParams;
  const expiry = params.get('exp') ?? '';
  const sig = params.get('sig') ?? '';
  const exp = Number(expiry);
  const now = Math.floor(Date.now() / 1000);
  const deny = (status: number) => new Response(null, { status, headers: { 'Cache-Control': 'no-store' } });
  if (!match || !env.FILE_LINK_SECRET || params.size !== 2 || !/^\d{10}$/.test(expiry)
      || !/^[a-f0-9]{64}$/.test(sig) || exp <= now || exp > now + WEEK) return deny(403);
  const signature = Uint8Array.from(sig.match(/../g)!, (pair) => parseInt(pair, 16));
  if (!await crypto.subtle.verify('HMAC', await key(env.FILE_LINK_SECRET), signature,
    payload(url.pathname, exp))) return deny(403);

  // The signed expiry encodes the UTC creation month. This also works for
  // Graph fallback mail when D1 could not store the inquiry.
  const date = new Date((exp - WEEK) * 1000).toISOString();
  const prefix = folder(match[1], date) + match[2] + '-';
  const { objects } = await env.FILES.list({ prefix, limit: 2 });
  if (objects.length !== 1) return deny(404);
  const object = await env.FILES.get(objects[0].key);
  if (!object) return deny(404);
  const filename = encodeURIComponent(object.key.slice(prefix.length));
  return new Response(object.body, {
    headers: {
      'Content-Type': 'application/octet-stream',
      'Content-Disposition': "attachment; filename*=UTF-8''" + filename,
      'X-Content-Type-Options': 'nosniff',
      'Cache-Control': 'private, no-store',
      'Referrer-Policy': 'no-referrer',
      'Content-Security-Policy': "default-src 'none'; sandbox",
    },
  });
}
