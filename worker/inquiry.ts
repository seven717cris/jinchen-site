import { readSubmission, Rejection, type Upload } from './form';
import { folder, ipHash } from './links';
import { ConsoleNotifier, GraphNotifier } from './notify';
import type { Env, Inquiry, StoredFile } from './types';

const HOUR = 3600_000;
const cache = { 'Cache-Control': 'no-store' };

async function verify(env: Env, url: URL, token: string) {
  // Local Wrangler may run without a widget. Public requests always fail closed.
  if (!env.TURNSTILE_SECRET_KEY) {
    if (env.NOTIFIER === 'console' && ['127.0.0.1', 'localhost', '[::1]'].includes(url.hostname)) return;
    throw new Error('Turnstile is not configured');
  }
  const denied = new Rejection(400, 'turnstile', [
    { field: 'cf-turnstile-response', message: 'Complete the spam check and try again.' },
  ]);
  if (!token || token.length > 2048) throw denied;
  const response = await fetch('https://challenges.cloudflare.com/turnstile/v0/siteverify', {
    method: 'POST', redirect: 'error', signal: AbortSignal.timeout(8000),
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

async function store(db: D1Database, row: Inquiry, files: StoredFile[], hash: string) {
  await db.prepare(
    'INSERT INTO inquiries (id, created_at, name, email, company, country, message, products, ' +
    'configs_json, files_json, ip_hash) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
  ).bind(row.id, row.createdAt, row.name, row.email, row.company, row.country, row.message,
    JSON.stringify(row.products), row.configs, JSON.stringify(files), hash).run();
}

async function accept(env: Env, origin: string, row: Inquiry, uploads: Upload[], hash: string) {
  const files = uploads.map(({ name, part }, i) => ({
    name, size: part.size, key: folder(row.id, row.createdAt) + (i + 1) + '-' + name,
  }));
  await reserve(env.DB, row.id, hash, Date.parse(row.createdAt));
  let stored = false;
  let delivered = false;
  try {
    for (const [i, file] of files.entries()) {
      // Only one contiguous file buffer at a time, no binary data in D1.
      const saved = await env.FILES.put(file.key, uploads[i].part.arrayBuffer, {
        httpMetadata: { contentType: 'application/octet-stream' },
      });
      if (!saved) throw new Error('Upload failed');
    }
    try {
      await store(env.DB, row, files, hash);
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
    if (stored && (delivered || env.NOTIFIER === 'console')) {
      try {
        await env.DB.prepare('UPDATE inquiries SET status = ? WHERE id = ?')
          .bind(delivered ? 'notified' : 'console', row.id).run();
      } catch {
        console.error('Notification status update failed', row.id);
      }
    }
  } finally {
    if (!stored && !delivered) {
      const results = await Promise.allSettled([
        env.DB.prepare('DELETE FROM inquiry_slots WHERE id = ?').bind(row.id).run(),
        ...(files.length ? [env.FILES.delete(files.map((file) => file.key))] : []),
      ]);
      if (results.some((r) => r.status === 'rejected')) console.error('Cleanup incomplete', row.id);
    }
  }
}

export async function inquiry(request: Request, env: Env) {
  if (request.method !== 'POST') return new Response(null, { status: 405, headers: { Allow: 'POST' } });
  const url = new URL(request.url);
  const acceptHeader = request.headers.get('Accept') ?? '';
  const html = /text\/html/i.test(acceptHeader) && !/application\/json/i.test(acceptHeader);
  const redirect = (path: string) => new Response(null, { status: 303, headers: { ...cache, Location: path } });
  const id = crypto.randomUUID();
  try {
    const form = await readSubmission(request);
    if (form) {
      if (!env.FILE_LINK_SECRET) throw new Error('Missing signing key');
      await verify(env, url, form.token);
      const hash = await ipHash(env.FILE_LINK_SECRET, request.headers.get('CF-Connecting-IP') || 'unknown');
      const row = { id, createdAt: new Date().toISOString(), ...form.inquiry };
      await accept(env, url.origin, row, form.uploads, hash);
    }
    return html ? redirect('/thank-you/') : Response.json({ ok: true, id }, { headers: cache });
  } catch (err) {
    if (!(err instanceof Rejection)) console.error('Inquiry unavailable', id);
    const failure = err instanceof Rejection ? err : new Rejection(500, 'server', [
      { field: 'form', message: 'Your inquiry could not be sent. Try again.' },
    ]);
    if (html) return redirect('/contact/?error=' + failure.code);
    // Keep the current form's field highlighting and challenge reset working.
    const aliases = failure.status === 400 ? {
      error: failure.code,
      fields: Object.fromEntries(failure.errors.map(({ field, message }) => [field, message])),
    } : {};
    return Response.json({ ok: false, errors: failure.errors, ...aliases }, { status: failure.status, headers: cache });
  }
}

export async function cleanup(db: D1Database, now: number) {
  await db.batch([
    db.prepare("UPDATE inquiries SET files_json = '[]' WHERE files_json <> '[]' AND created_at < ?")
      .bind(new Date(now - 90 * 24 * HOUR).toISOString()),
    db.prepare('DELETE FROM inquiry_slots WHERE created_at <= ?').bind(now - HOUR),
  ]);
}
