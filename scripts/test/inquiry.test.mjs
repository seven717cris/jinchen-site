import assert from 'node:assert/strict';
import { test } from 'node:test';
import { DatabaseSync } from 'node:sqlite';
import { readFileSync } from 'node:fs';
import { links, pending, removeCustomer } from '../inquiry.mjs';
import { folder } from '../../worker/links.ts';

function fixture(t) {
  const db = new DatabaseSync(':memory:');
  t.after(() => db.close());
  db.exec(readFileSync(new URL('../../worker/schema.sql', import.meta.url), 'utf8'));
  const query = (sql) => db.prepare(sql).all();
  const id = crypto.randomUUID();
  const date = new Date(Date.now() - 45 * 86400000).toISOString();
  const files = [1, 2].map((n) => ({ key: folder(id, date) + n + '-drawing.pdf' }));
  const email = "o'brien@site.test";
  const add = db.prepare('INSERT INTO inquiries(id,created_at,name,email,message,ip_hash,files_json) VALUES (?,?,?,?,?,?,?)');
  add.run(id, date, 'A', email, 'test', 'a', JSON.stringify(files));
  add.run(crypto.randomUUID(), date, 'A', email, 'test', 'a', '[]');
  add.run(crypto.randomUUID(), date, 'B', 'other@site.test', 'test', 'b', '[]');
  db.prepare('INSERT INTO inquiry_slots VALUES(?,?,?)').run(id, 'a', Date.now());
  const output = [];
  const removed = [];
  return { query, email, id, files, output, removed, print: (value) => output.push(value),
    confirm: async () => 'yes', remove: (key) => removed.push(key),
    secret: crypto.randomUUID(), origin: 'https://site.test', exists: (key) => files[1].key === key };
}

test('reissue only existing, in-retention files without renumbering', async (t) => {
  const f = fixture(t);
  await links(f.id, f);
  assert.equal(f.output.length, 1);
  const url = new URL(f.output[0]);
  assert.equal(url.pathname, '/api/files/' + f.id + '/2');
  assert.ok(Math.abs(Number(url.searchParams.get('exp')) - Date.now() / 1000 - 604800) < 2);
  f.query("UPDATE inquiries SET created_at='2001-01-01T00:00:00Z'");
  await assert.rejects(links(f.id, f), /90-day/);
});

test('dry listing precedes exact confirmation and deletion preserves other customers', async (t) => {
  const f = fixture(t);
  await removeCustomer(f.email, { ...f, confirm: async () => { assert.equal(f.output.length, 2); return 'YES'; } });
  assert.equal(f.removed.length, 0);
  assert.equal(f.query('SELECT * FROM inquiries').length, 3);
  await removeCustomer(f.email.toUpperCase(), f);
  assert.deepEqual(f.removed, f.files.map((x) => x.key));
  assert.equal(f.query('SELECT * FROM inquiry_slots').length, 0);
  assert.deepEqual(f.query('SELECT email FROM inquiries').map((r) => r.email), ['other@site.test']);
});

test('failed R2 deletion is resumable and mismatched keys fail closed', async (t) => {
  const f = fixture(t);
  await assert.rejects(removeCustomer(f.email, { ...f, remove() { throw Error('offline'); } }), /offline/);
  assert.equal(f.query("SELECT * FROM inquiries WHERE status='deleting'").length, 1);
  f.query("UPDATE inquiries SET files_json='[{\"key\":\"unrelated\"}]'");
  await assert.rejects(removeCustomer(f.email, f), /mismatch/);
  assert.equal(f.removed.length, 0);
});

test('pending lists only pending and failed metadata across pages, without private fields', (t) => {
  const f = fixture(t);
  f.query("UPDATE inquiries SET status='notified'");
  pending(f);
  assert.deepEqual(f.output, ['No outstanding notifications.']);
  f.output.length = 0;
  f.query("UPDATE inquiries SET status='failed' WHERE name='B'");
  f.query("WITH RECURSIVE seq(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM seq WHERE n<101) " +
    "INSERT INTO inquiries(id,created_at,name,email,message,ip_hash) " +
    "SELECT printf('%08d',n),'2026-12-19','Test','buyer@site.test','private','hash' FROM seq");
  pending(f);
  assert.equal(f.output.length, 102);
  assert.equal(new Set(f.output).size, 102);
  assert.equal(f.output.filter((line) => line.includes('failed')).length, 1);
  assert.doesNotMatch(f.output.join(' '), /@|private|notified/);
});
