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

export async function fileLink(secret: string, origin: string, id: string, n: number, issuedAt = new Date().toISOString()) {
  const exp = Math.floor(Date.parse(issuedAt) / 1000) + WEEK;
  const path = '/api/files/' + id + '/' + n;
  const sig = hex(await crypto.subtle.sign('HMAC', await key(secret), payload(path, exp)));
  return origin + path + '?exp=' + exp + '&sig=' + sig;
}

export const retention = 90 * 86400000;

export function validKey(id: string, date: string, n: number, key: string) {
  const prefix = folder(id, date) + n + '-';
  return key.startsWith(prefix) && /^[\p{L}\p{N}_-]{1,80}\.(pdf|dxf|step|stp|dwg|png|jpe?g)$/u.test(key.slice(prefix.length));
}

async function locate(env: Env, id: string, n: number, now: number) {
  // Graph can still deliver when D1 insertion fails. Look only under this
  // UUID and the months intersecting the 90-day window in that case.
  const row = await env.DB.prepare('SELECT status, created_at, files_json FROM inquiries WHERE id=?')
    .bind(id).first<{ status: string; created_at: string; files_json: string }>().catch(() => null);
  if (row) {
    if (row.status === 'deleting') return;
    const date = Date.parse(row.created_at);
    if (!(date > now - retention && date <= now)) return;
    const key = JSON.parse(row.files_json)[n - 1]?.key;
    if (typeof key === 'string' && validKey(id, row.created_at, n, key)) return key;
    return;
  }
  const month = new Date(now);
  month.setUTCDate(1);
  const oldest = new Date(now - retention).toISOString().slice(0, 7);
  while (month.toISOString().slice(0, 7) >= oldest) {
    const prefix = folder(id, month.toISOString()) + n + '-';
    const { objects } = await env.FILES.list({ prefix, limit: 2 });
    if (objects.length) {
      const file = objects[0];
      if (objects.length === 1 && file.uploaded.getTime() > now - retention
        && validKey(id, month.toISOString(), n, file.key)) return file.key;
      return;
    }
    month.setUTCMonth(month.getUTCMonth() - 1);
  }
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

  const keyName = await locate(env, match[1], Number(match[2]), Date.now());
  if (!keyName) return deny(404);
  const object = await env.FILES.get(keyName);
  if (!object) return deny(404);
  const filename = encodeURIComponent(keyName.slice(keyName.lastIndexOf('/') + 3));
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
