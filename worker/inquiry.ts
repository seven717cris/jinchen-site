import { readSubmission, Rejection } from './form';
import { UploadBatch } from './uploads';
import { leaseUntil, recordDelivery } from './scheduled';
import { ipHash } from './links';
import { ConsoleNotifier, GraphNotifier } from './notify';
import type { Env, Inquiry, StoredFile } from './types';

const HOUR = 3600_000;
const cache = { 'Cache-Control': 'no-store' };

async function verify(env: Env, url: URL, token: string) {
  if (!env.TURNSTILE_SECRET_KEY) throw new Error('Turnstile is not configured');
  const denied = new Rejection(400, 'turnstile', [
    { field: 'cf-turnstile-response', message: 'Complete the spam check and try again.' },
  ]);
  if (!token || token.length > 2048) throw denied;
  const response = await fetch('https://challenges.cloudflare.com/turnstile/v0/siteverify', {
    method: 'POST', redirect: 'manual', signal: AbortSignal.timeout(8000),
    body: new URLSearchParams({ secret: env.TURNSTILE_SECRET_KEY, response: token }),
  });
  if (!response.ok) throw new Error('Turnstile unavailable');
  const result = await response.json<{ success: boolean; hostname: string }>();
  if (result.success !== true || result.hostname !== url.hostname) throw denied;
}

async function reserve(db: D1Database, id: string, hash: string, now: number) {
  // D1 serializes this single statement. A separate count followed by an insert
  // would allow simultaneous requests to all take the last remaining slot.
  const result = await db.prepare(
    'INSERT INTO inquiry_slots (id, ip_hash, created_at) SELECT ?, ?, ? ' +
    'WHERE (SELECT COUNT(*) FROM inquiry_slots WHERE ip_hash = ? AND created_at > ?) < 5',
  ).bind(id, hash, now, hash, now - HOUR).run();
  if (!result.meta.changes) {
    throw new Rejection(429, 'rate_limited', [{ field: 'form', message: 'Try again in an hour.' }]);
  }
}

async function store(db: D1Database, row: Inquiry, files: StoredFile[], hash: string, graph: boolean) {
  await db.prepare(
    'INSERT INTO inquiries (id, created_at, name, email, company, country, message, products, ' +
    'configs_json, files_json, ip_hash, attempts, retry_after) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
  ).bind(row.id, row.createdAt, row.name, row.email, row.company, row.country, row.message,
    JSON.stringify(row.products), row.configs, JSON.stringify(files), hash,
    graph ? 1 : 0, leaseUntil(Date.now())).run();
}

async function accept(env: Env, origin: string, row: Inquiry, uploads: UploadBatch, hash: string) {
  const files = uploads.files;
  let stored = false;
  let delivered = false;
  try {
    await uploads.commit();
    try {
      await store(env.DB, row, files, hash, env.NOTIFIER === 'graph');
      stored = true;
    } catch {
      console.error('Inquiry insert failed', row.id);
    }

    const notifier = env.NOTIFIER === 'graph' ? new GraphNotifier(env, origin) : new ConsoleNotifier();
    try {
      await notifier.send(row, files);
      delivered = env.NOTIFIER === 'graph';
    } catch {
      console.error('Notification pending', row.id);
    }
    // A console entry alone cannot recover a lost inquiry.
    if (!stored && !delivered) throw new Error('No durable delivery');
    if (stored) {
      try {
        if (env.NOTIFIER === 'graph') await recordDelivery(env.DB, row.id, 1, delivered, Date.now());
        else await env.DB.prepare("UPDATE inquiries SET status='console', retry_after=NULL WHERE id=?").bind(row.id).run();
      } catch {
        console.error('Notification status update failed', row.id);
      }
    }
  } finally {
    if (!stored && !delivered) {
      if (files.length) await env.FILES.delete(files.map((file) => file.key))
        .catch(() => console.error('Cleanup incomplete', row.id));
    }
  }
}

export async function inquiry(request: Request, env: Env) {
  if (request.method !== 'POST') return new Response(null, { status: 405, headers: { Allow: 'POST' } });
  const url = new URL(request.url);
  const acceptHeader = request.headers.get('Accept') ?? '';
  const html = !/application\/json/i.test(acceptHeader) &&
    (/text\/html/i.test(acceptHeader) || request.headers.get('Sec-Fetch-Mode') === 'navigate');
  const redirect = (path: string) => new Response(null, { status: 303, headers: { ...cache, Location: path } });
  const id = crypto.randomUUID();
  const createdAt = new Date().toISOString();
  const uploads = new UploadBatch(env.FILES, id, createdAt);
  let reserved = false;
  let hash = '';
  try {
    const form = await readSubmission(request, uploads, async (token) => {
      if (!env.FILE_LINK_SECRET) throw new Error('Missing signing key');
      await verify(env, url, token);
      hash = await ipHash(env.FILE_LINK_SECRET, request.headers.get('CF-Connecting-IP') || 'unknown');
      await reserve(env.DB, id, hash, Date.now());
      reserved = true;
    });
    if (form) {
      await accept(env, url.origin, { id, createdAt, ...form }, uploads, hash);
      reserved = false; // An accepted submission counts toward the hourly quota.
    } else {
      // Count hits without logging an identifier or any submitted value.
      console.info('Inquiry honeypot hit');
    }
    return html ? redirect('/inquiry/sent/') : Response.json({ ok: true, id }, { headers: cache });
  } catch (err) {
    if (!(err instanceof Rejection)) console.error('Inquiry unavailable', id);
    const failure = err instanceof Rejection ? err : new Rejection(500, 'server', [
      { field: 'form', message: 'Your inquiry could not be sent. Try again.' },
    ]);
    if (html) return redirect('/inquiry/failed/');
    // Keep the current form's field highlighting and challenge reset working.
    const aliases = failure.status === 400 ? {
      error: failure.code,
      fields: Object.fromEntries(failure.errors.map(({ field, message }) => [field, message])),
    } : {};
    return Response.json({ ok: false, errors: failure.errors, ...aliases }, { status: failure.status, headers: cache });
  } finally {
    if (reserved) await env.DB.prepare('DELETE FROM inquiry_slots WHERE id = ?').bind(id).run()
      .catch(() => console.error('Slot cleanup failed', id));
  }
}
