import { env } from 'cloudflare:workers';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import worker from '../index';
import { cleanup, retryPending } from '../scheduled';
import { fileLink } from '../links';
import schema from '../schema.sql?raw';
import type { Env, StoredFile } from '../types';

const origin = 'https://site.test';
const bindings = env as unknown as Pick<Env, 'DB' | 'FILES'>;
const db = bindings.DB;
const bucket = bindings.FILES;
const pdf = '%PDF-1.7\nTest';
const day = 86400000;
let config: Env;
let network: ReturnType<typeof vi.fn>;
let loggedError: (...args: unknown[]) => void;
let logged: (...args: unknown[]) => void;
let mail: { message: { subject: string; body: { content: string } } } | undefined;

function form(count = 0) {
  const data = new FormData();
  data.set('name', '  李明  ');
  data.set('email', 'buyer@site.test');
  data.set('message', 'Please quote our drawing');
  data.set('products', '');
  data.set('website', '');
  data.set('cf-turnstile-response', crypto.randomUUID());
  for (let i = 0; i < count; i++) data.append('files', new File([pdf], 'part.pdf'));
  return data;
}

function submit(body = form(), html = false) {
  return worker.fetch(new Request(origin + '/api/inquiry', {
    method: 'POST', body, headers: { Accept: html ? 'text/html' : 'application/json', 'CF-Connecting-IP': '192.0.2.4' },
  }), config);
}

async function row() {
  return db.prepare('SELECT * FROM inquiries').first<{
    id: string; name: string; created_at: string; files_json: string; ip_hash: string;
    products: string; status: string; configs_json: string;
  }>();
}

async function objects() {
  return (await bucket.list()).objects.map((item) => item.key);
}

beforeEach(async () => {
  for (const sql of schema.split(';').filter((s) => s.trim())) await db.prepare(sql).run();
  await db.exec('DELETE FROM inquiries;\nDELETE FROM inquiry_slots;');
  const keys = await objects();
  if (keys.length) await bucket.delete(keys);
  config = {
    DB: db, FILES: bucket, NOTIFIER: 'console', FILE_LINK_SECRET: crypto.randomUUID(),
    TURNSTILE_SECRET_KEY: crypto.randomUUID(),
  } as Env;
  mail = undefined;
  network = vi.fn(async (input: string, init: RequestInit) => {
    // Exercise workerd's Request validation even when outbound calls are mocked.
    const url = new URL(new Request(input, init).url);
    if (init.redirect !== 'manual') throw new Error('Never follow external redirects');
    if (url.hostname === 'challenges.cloudflare.com') {
      return Response.json({ success: true, hostname: 'site.test' });
    }
    if (url.hostname === 'login.microsoftonline.com') return Response.json({ access_token: crypto.randomUUID() });
    if (url.hostname === 'graph.microsoft.com' && url.pathname.endsWith('/sendMail')) {
      mail = JSON.parse(String(init.body));
      return new Response(null, { status: 202 });
    }
    throw new Error('Unexpected outbound request');
  });
  vi.stubGlobal('fetch', network);
  logged = vi.fn();
  vi.spyOn(console, 'info').mockImplementation(logged);
  loggedError = vi.fn();
  vi.spyOn(console, 'error').mockImplementation(loggedError);
});

afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

function graph() {
  Object.assign(config, {
    NOTIFIER: 'graph', SITE_URL: origin, INQUIRY_TO: 'sales@site.test', GRAPH_TENANT_ID: crypto.randomUUID(),
    GRAPH_CLIENT_ID: crypto.randomUUID(), GRAPH_CLIENT_SECRET: crypto.randomUUID(), GRAPH_SENDER: 'sender@site.test',
  });
}

describe('multipart inquiry', () => {
  it.each([0, 1, 5])('stores %i drawings and the normalized row', async (n) => {
    const data = form(n);
    if (!n) data.append('files', new File([], ''));
    const response = await submit(data);
    expect(response.status).toBe(200);
    const record = (await row())!;
    expect(await response.json()).toEqual({ ok: true, id: record.id });
    expect(record).toMatchObject({ name: '李明', products: '[]', status: 'console' });
    expect(record.ip_hash).toMatch(/^[a-f0-9]{64}$/);
    expect(JSON.stringify(record)).not.toContain('192.0.2.4');
    const files: StoredFile[] = JSON.parse(record.files_json);
    expect(files).toHaveLength(n);
    expect(await objects()).toEqual(files.map((item) => item.key));
    if (n) expect(files[0].key).toMatch(/^inq\/\d{4}\/\d{2}\/[\da-f-]+\/1-part.pdf$/);
    expect(logged).toHaveBeenCalledWith('ConsoleNotifier', record.id, 'files:', n);
  });

  it('keeps configs opaque, measures UTF-8 bytes, and deduplicates selected types', async () => {
    const data = form();
    data.set('configs', 'é'.repeat(4096));
    data.append('products', 'other');
    data.append('products', 'other');
    expect((await submit(data)).status).toBe(200);
    expect(await row()).toMatchObject({ products: '["other"]', configs_json: data.get('configs') });
    data.set('configs', 'é'.repeat(4097));
    expect((await submit(data)).status).toBe(400);
  });

  it('returns field errors, even for several invalid values', async () => {
    const data = form();
    data.set('name', '   ');
    data.set('email', 'bad');
    data.set('message', 'a'.repeat(5001));
    data.set('products', '../');
    const response = await submit(data);
    expect(response.status).toBe(400);
    const json = await response.json<{ errors: { field: string }[]; fields: Record<string, string> }>();
    expect(json.errors.map((item) => item.field)).toEqual(['name', 'email', 'message', 'products']);
    expect(json.fields.name).toBeTruthy();
    expect(network).not.toHaveBeenCalled();
  });

  it('handles the exact message boundary and optional empty values', async () => {
    const data = form();
    data.set('message', 'a'.repeat(5000));
    data.delete('products');
    expect((await submit(data)).status).toBe(200);
  });

  it('rejects more than five files, unsupported formats and mismatched headers', async () => {
    expect((await submit(form(6))).status).toBe(400);
    for (const name of ['file.png', 'file.pdf.exe', 'file.dwg', 'file.step', 'file.jpeg', 'file.dxf']) {
      const data = form();
      data.append('files', new File([pdf], name));
      expect((await submit(data)).status).toBe(400);
    }
    expect(await objects()).toEqual([]);
    expect(network.mock.calls.every(([url]) => new URL(url).hostname === 'challenges.cloudflare.com')).toBe(true);
    expect(await db.prepare('SELECT * FROM inquiry_slots').first()).toBeNull();
    for (const ext of ['step', 'STP']) {
      const data = form();
      data.append('files', new File(['ISO-10303-21;'], 'part.' + ext));
      expect((await submit(data)).status).toBe(400);
    }
  });

  it('checks the header for every allowed extension and cleans storage names', async () => {
    const data = form();
    data.append('files', new File([pdf], '../a b.PDF'));
    data.append('files', new File(['0\r\nSECTION\r\n'], 'part.dxf'));
    data.append('files', new File(['AC1027'], 'part.dwg'));
    data.append('files', new File([new Uint8Array([137,80,78,71,13,10,26,10])], 'part.png'));
    data.append('files', new File([new Uint8Array([255,216,255])], 'part.jpg'));
    expect((await submit(data)).status).toBe(200);
    expect((await objects())[0]).toMatch(/\/1-a_b\.pdf$/);
    const more = form();
    more.append('files', new File([new Uint8Array([255,216,255])], 'part.jpeg'));
    expect((await submit(more)).status).toBe(200);
  });

  it('silently discards honeypots with no validation, network, quota or storage', async () => {
    const data = form(1);
    data.set('website', 'bot');
    data.set('name', '');
    expect((await submit(data)).status).toBe(200);
    expect((await submit(data, true)).headers.get('Location')).toBe('/inquiry/sent/');
    expect(vi.mocked(logged).mock.calls).toEqual([['Inquiry honeypot hit'], ['Inquiry honeypot hit']]);
    expect(loggedError).not.toHaveBeenCalled();
    expect(network).not.toHaveBeenCalled();
    expect(await row()).toBeNull();
    expect(await objects()).toEqual([]);
    expect(await db.prepare('SELECT * FROM inquiry_slots').first()).toBeNull();
  });

  it('rejects missing tokens, failed challenges, wrong hosts, and service outages', async () => {
    const empty = form();
    empty.delete('cf-turnstile-response');
    expect((await submit(empty)).status).toBe(400);
    network.mockResolvedValueOnce(Response.json({ success: false }));
    expect((await submit(form(1))).status).toBe(400);
    network.mockResolvedValueOnce(Response.json({ success: true, hostname: 'elsewhere.test' }));
    expect((await submit()).status).toBe(400);
    network.mockRejectedValueOnce(new Error('offline'));
    expect((await submit()).status).toBe(500);
    delete config.TURNSTILE_SECRET_KEY;
    expect((await submit()).status).toBe(500);
    expect(await row()).toBeNull();
    expect(await objects()).toEqual([]);
  });

  it('sends HTML clients to the appropriate page', async () => {
    const ok = await submit(form(1), true);
    expect(ok.status).toBe(303);
    expect(ok.headers.get('Location')).toBe('/inquiry/sent/');
    const bad = await submit(new FormData(), true);
    expect(bad.status).toBe(303);
    expect(bad.headers.get('Location')).toBe('/inquiry/failed/');
    network.mockResolvedValueOnce(Response.json({ success: false }));
    expect((await submit(form(), true)).headers.get('Location')).toBe('/inquiry/failed/');
  });

  it('redirects browser navigations while an explicit JSON request keeps the API response', async () => {
    for (const accept of ['*/*', 'text/html, application/json']) {
      const response = await worker.fetch(new Request(origin + '/api/inquiry', {
        method: 'POST', body: form(), headers: { Accept: accept, 'Sec-Fetch-Mode': 'navigate' },
      }), config);
      if (accept === '*/*') {
        expect(response.status).toBe(303);
        expect(response.headers.get('Location')).toBe('/inquiry/sent/');
      } else {
        expect(response.status).toBe(200);
        expect(await response.json()).toMatchObject({ ok: true });
      }
    }
  });

  it('accepts only POST multipart requests', async () => {
    const get = await worker.fetch(new Request(origin + '/api/inquiry'), config);
    expect(get.status).toBe(405);
    expect(get.headers.get('Allow')).toBe('POST');
    const post = await worker.fetch(new Request(origin + '/api/inquiry', { method: 'POST', body: '{}' }), config);
    expect(post.status).toBe(415);
  });

  it('admits only five simultaneous requests and frees expired slots', async () => {
    const responses = await Promise.all(Array.from({ length: 6 }, () => submit()));
    expect(responses.map((r) => r.status).sort()).toEqual([200, 200, 200, 200, 200, 429]);
    expect((await submit(form(), true)).headers.get('Location')).toBe('/inquiry/failed/');
    await db.prepare('UPDATE inquiry_slots SET created_at = created_at - 3600001').run();
    expect((await submit()).status).toBe(200);
  });
});

it('sends links via Graph, streams private downloads and rejects tampering and expiry', async () => {
  graph();
  const data = form(2);
  data.set('name', 'Buyer\r\nExtra');
  expect((await submit(data)).status).toBe(200);
  const record = (await row())!;
  expect(record.status).toBe('notified');
  expect(mail!.message).not.toHaveProperty('attachments');
  expect(JSON.stringify(mail)).not.toContain('contentBytes');
  expect(mail!.message.subject).not.toMatch(/[\r\n]/);
  const links = mail!.message.body.content.match(/https:\/\/site\.test\/api\/files\/\S+/g)!;
  expect(links).toHaveLength(2);
  const read = (url: string) => worker.fetch(new Request(url), config);
  const file = await read(links[0]);
  expect(file.status).toBe(200);
  expect(file.headers.get('Content-Disposition')).toContain('attachment');
  expect(new TextDecoder().decode(await file.arrayBuffer())).toBe(pdf);
  const expired = await fileLink(config.FILE_LINK_SECRET, origin, record.id, 1, new Date(Date.now() - 8 * day).toISOString());
  for (const link of [expired, links[0].replace('/1?', '/2?'), links[0].replace(record.id, crypto.randomUUID()),
    links[0].replace('exp=', 'exp=1'), links[0].replace(/sig=./, 'sig=x'), links[0] + '&sig=bad']) {
    expect((await read(link)).status).toBe(403);
  }
});

it('keeps a pending row when mail fails and rolls back partial R2 writes', async () => {
  graph();
  delete config.GRAPH_CLIENT_ID;
  expect((await submit(form(1))).status).toBe(200);
  expect((await row())!.status).toBe('pending');
  const before = await objects();
  const put = bucket.put.bind(bucket);
  let calls = 0;
  config.FILES = {
    put: async (key: string, value: ReadableStream) => {
      if (++calls === 2) throw new Error('offline');
      return put(key, value);
    },
    delete: bucket.delete.bind(bucket),
  } as R2Bucket;
  expect((await submit(form(2))).status).toBe(500);
  expect(await objects()).toEqual(before);
});

it('keeps working Graph links when only the inquiry insert fails', async () => {
  graph();
  await db.exec('DROP TABLE inquiries');
  expect((await submit(form(1))).status).toBe(200);
  const link = mail!.message.body.content.match(/https:\/\/site\.test\/api\/files\/\S+/)![0];
  expect((await worker.fetch(new Request(link), config)).status).toBe(200);
  config.NOTIFIER = 'console';
  expect((await submit(form(1))).status).toBe(500);
  expect(await objects()).toHaveLength(1);
});

it('removes old references without deleting newer references or contact records', async () => {
  await submit(form(1));
  const record = (await row())!;
  const created = Date.parse(record.created_at);
  await cleanup(db, created + 89 * day);
  expect((await row())!.files_json).toBe(record.files_json);
  await cleanup(db, created + 91 * day);
  expect((await row())!.files_json).toBe('[]');
});

it('claims a failed notification once across concurrent cron events', async () => {
  graph();
  delete config.GRAPH_CLIENT_ID;
  expect((await submit(form(1))).status).toBe(200);
  expect(await row()).toMatchObject({ status: 'pending', attempts: 1, last_error_at: expect.any(String) });
  graph();
  const now = Date.now() + 3600000;
  await Promise.all([retryPending(config, now), retryPending(config, now)]);
  expect(await row()).toMatchObject({ status: 'notified', attempts: 2 });
  expect(network.mock.calls.filter(([url]) => String(url).includes('sendMail'))).toHaveLength(1);
  expect(mail!.message.body.content).toContain(origin + '/api/files/');
});

it('limits each run to 20, excludes old inquiries and stops after three days', async () => {
  graph();
  const now = Date.now();
  const insert = db.prepare("INSERT INTO inquiries (id,created_at,name,email,message,ip_hash) VALUES(?,?,'A','a@site.test','Quote this','h')");
  for (let i = 0; i < 23; i++) {
    const age = i === 22 ? 8 : i === 21 ? 3 : 1;
    await insert.bind(crypto.randomUUID(), new Date(now - age * day).toISOString()).run();
  }
  await retryPending(config, now);
  const counts = await db.prepare('SELECT status, count(*) AS n FROM inquiries GROUP BY status ORDER BY status').all();
  expect(counts.results).toEqual([{ status: 'failed', n: 2 }, { status: 'notified', n: 20 }, { status: 'pending', n: 1 }]);
  delete config.GRAPH_CLIENT_ID;
  await retryPending(config, now + day);
  expect(await db.prepare("SELECT attempts,last_error_at FROM inquiries WHERE status='pending'").first())
    .toEqual({ attempts: 1, last_error_at: new Date(now + day).toISOString() });
  await retryPending(config, now + 2 * day);
  expect(await db.prepare("SELECT id FROM inquiries WHERE status='pending'").first()).toBeNull();
});

it('removes only records older than two calendar years and their slots', async () => {
  await submit();
  await db.prepare("UPDATE inquiries SET created_at='2024-02-28T12:00:00.000Z'").run();
  const now = Date.parse('2026-02-28T12:00:00Z');
  await db.prepare('UPDATE inquiry_slots SET created_at=?').bind(now).run();
  await cleanup(db, now);
  expect(await row()).not.toBeNull();
  await cleanup(db, now + 1);
  expect(await row()).toBeNull();
  expect(await db.prepare('SELECT * FROM inquiry_slots').first()).toBeNull();
});

it('reissues for an earlier month and checks both age and maximum expiry', async () => {
  await submit(form(1));
  const { id } = (await row())!;
  const created = new Date(Date.now() - 45 * day).toISOString();
  const key = 'inq/' + created.slice(0, 7).replace('-', '/') + '/' + id + '/1-part.pdf';
  await bucket.put(key, pdf);
  await db.prepare('UPDATE inquiries SET created_at=?,files_json=?').bind(created, JSON.stringify([{ key }])).run();
  const link = await fileLink(config.FILE_LINK_SECRET, origin, id, 1);
  const response = await worker.fetch(new Request(link), config);
  expect(response.status).toBe(200);
  expect(new TextDecoder().decode(await response.arrayBuffer())).toBe(pdf);
  const future = await fileLink(config.FILE_LINK_SECRET, origin, id, 1, new Date(Date.now() + day).toISOString());
  expect((await worker.fetch(new Request(future), config)).status).toBe(403);
  await db.prepare("UPDATE inquiries SET created_at='2001-01-01T00:00:00.000Z'").run();
  expect((await worker.fetch(new Request(link), config)).status).toBe(404);
});

it('preserves an file with an uneven final chunk byte for byte', async () => {
  const data = form();
  const content = pdf + 'a'.repeat(4 * 1024 * 1024 + 41);
  data.append('files', new File([content], 'drawing.pdf'));
  expect((await submit(data)).status).toBe(200);
  const file = await bucket.get((await objects())[0]);
  expect(await file!.text()).toBe(content);
});

it('avoids R2 writes on a late honeypot or failed verification', async () => {
  const data = form();
  data.append('files', new File([pdf, new Uint8Array(100000)], 'drawing.pdf'));
  data.delete('website');
  data.append('website', 'trap');
  expect((await submit(data)).status).toBe(200);
  expect(vi.mocked(logged).mock.calls).toEqual([['Inquiry honeypot hit']]);
  data.delete('website');
  data.delete('cf-turnstile-response');
  expect((await submit(data)).status).toBe(400);
  expect(await db.prepare('SELECT * FROM inquiry_slots').first()).toBeNull();
  expect(await objects()).toEqual([]);
  expect(await row()).toBeNull();
});

it('rejects a file before the token, invalid tokens and full quotas without pulling file bytes', async () => {
  const put = vi.fn();
  const createMultipartUpload = vi.fn();
  config.FILES = { put, createMultipartUpload } as unknown as R2Bucket;
  for (const [mode, expected] of [['late', 400], ['bad', 400], ['quota', 429]] as const) {
    if (mode === 'bad') network.mockResolvedValueOnce(Response.json({ success: false }));
    if (mode === 'quota') {
      for (let i = 0; i < 5; i++) expect((await submit()).status).toBe(200);
    }
    const token = '--x\r\nContent-Disposition: form-data; name="cf-turnstile-response"\r\n\r\ntest\r\n';
    const file = '--x\r\nContent-Disposition: form-data; name="files"; filename="a.pdf"\r\n\r\n';
    let pulls = 0;
    const request = new Request(origin + '/api/inquiry', {
      method: 'POST',
      headers: { 'Content-Type': 'multipart/form-data; boundary=x', 'CF-Connecting-IP': '192.0.2.4' },
      body: new ReadableStream({
        pull(controller) {
          pulls++;
          if (pulls === 1) controller.enqueue(new TextEncoder().encode((mode === 'late' ? '' : token) + file));
          else controller.error(new Error('Unexpected read before authorization'));
        },
      }, { highWaterMark: 0 }),
    });
    const response = await worker.fetch(request, config);
    expect(response.status).toBe(expected);
    if (mode !== 'quota') expect(await response.json()).toMatchObject({ error: 'turnstile' });
    expect(pulls).toBe(1);
    if (mode === 'late') expect(network).not.toHaveBeenCalled();
  }
  expect(put).not.toHaveBeenCalled();
  expect(createMultipartUpload).not.toHaveBeenCalled();
});

it('fails closed on a challenge redirect, duplicate token or localhost without keys', async () => {
  network.mockResolvedValueOnce(Response.redirect(origin + '/other', 302));
  expect((await submit(form(1))).status).toBe(500);
  const duplicate = form(1);
  duplicate.append('cf-turnstile-response', 'another');
  expect((await submit(duplicate)).status).toBe(400);
  delete config.TURNSTILE_SECRET_KEY;
  const req = new Request('http://localhost/api/inquiry', { method: 'POST', body: form(1) });
  expect((await worker.fetch(req, config)).status).toBe(500);
  expect(await objects()).toEqual([]);
  expect(await db.prepare('SELECT * FROM inquiry_slots').first()).toBeNull();
});

const tick = (cron = '30 0 * * *') => worker.scheduled({ cron, scheduledTime: Date.now() } as ScheduledController, config);

it('sends the daily counts only for outstanding deliveries, with no personal data or attachment', async () => {
  await submit();
  graph();
  await submit();
  network.mockClear();
  await tick();
  expect(network).not.toHaveBeenCalled();
  await db.prepare("UPDATE inquiries SET status='pending' WHERE status='console'").run();
  await db.prepare("UPDATE inquiries SET status='failed' WHERE status='notified'").run();
  await tick();
  expect(network).toHaveBeenCalledTimes(2);
  expect(mail!.message.body.content).toContain('Pending: 1');
  expect(mail!.message.body.content).toContain('Failed: 1');
  expect(mail!.message).not.toHaveProperty('replyTo');
  expect(mail!.message).not.toHaveProperty('attachments');
  expect(JSON.stringify(mail)).not.toContain('buyer@site.test');
  await db.prepare("UPDATE inquiries SET status='handled' WHERE status='failed'").run();
  await tick();
  expect(mail!.message.body.content).toContain('Pending: 1');
  expect(mail!.message.body.content).toContain('Failed: 0');
  await db.prepare("UPDATE inquiries SET status='notified' WHERE status='pending'").run();
  network.mockClear();
  await tick();
  expect(network).not.toHaveBeenCalled();
  await db.prepare("UPDATE inquiries SET status='failed' WHERE status='notified'").run();
  await tick();
  expect(network).toHaveBeenCalledTimes(2);
  config.NOTIFIER = 'console';
  await tick();
  expect(network).toHaveBeenCalledTimes(2);
});

it('logs a failed digest without changing delivery state or blocking hourly work', async () => {
  graph();
  delete config.GRAPH_CLIENT_ID;
  await submit();
  await expect(tick()).resolves.toBeUndefined();
  expect(loggedError).toHaveBeenCalledWith('Daily inquiry summary failed');
  expect(await row()).toMatchObject({ status: 'pending', attempts: 1 });
  graph();
  await tick('12 * * * *');
  expect(await row()).toMatchObject({ status: 'notified', attempts: 2 });
  expect(network.mock.calls.filter(([url]) => String(url).includes('sendMail'))).toHaveLength(1);
});
