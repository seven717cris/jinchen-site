import { createInterface } from 'node:readline/promises';
import { productionEnv } from './production-env.mjs';
import { bucket, sql, wrangler } from './cloudflare.mjs';
import { fileLink, retention, validKey } from '../worker/links.ts';

const uuid = /^[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}$/;
const literal = (text) => "CAST(X'" + Buffer.from(text).toString('hex') + "' AS TEXT)";

function attachments(row) {
  let files;
  try { files = JSON.parse(row.files_json); } catch { throw new Error('Invalid file register.'); }
  if (!uuid.test(row.id) || !Number.isFinite(Date.parse(row.created_at))
      || !Array.isArray(files) || files.length > 5 || files.some((f, i) =>
        typeof f?.key !== 'string' || !validKey(row.id, row.created_at, i + 1, f.key))) {
    throw new Error('File register mismatch. Check this inquiry before proceeding.');
  }
  return files;
}

function inquiryId(id) {
  if (!uuid.test(id)) throw new Error('Supply one valid inquiry UUID.');
  return literal(id);
}

export function show(id, { query, print }) {
  const [row] = query('SELECT id, created_at, status, name, email, company, country, message, ' +
    "products, configs_json, files_json FROM inquiries WHERE status <> 'deleting' AND id=" + inquiryId(id));
  if (!row || row.id !== id) throw new Error('Unknown inquiry or deletion in progress.');
  const files = attachments(row).map(({ key, size }) => ({
    // The validated last segment is "<index>-<safe filename>", even on older rows.
    name: key.slice(key.lastIndexOf('/') + 1).replace(/^\d+-/, ''),
    size: Number.isSafeInteger(size) && size >= 0 ? size : null,
  }));
  let products;
  try { products = JSON.parse(row.products); } catch { throw new Error('Invalid product list.'); }
  if (!Array.isArray(products)) throw new Error('Invalid product list.');
  // Escape terminal control characters and never print storage keys or the raw file register.
  print(JSON.stringify({
    id, created_at: row.created_at, status: row.status, name: row.name, email: row.email,
    company: row.company, country: row.country, message: row.message, products,
    configs_json: row.configs_json, files,
  }, null, 2));
}

export function resolve(id, { query, print }) {
  // A concurrent deletion or an earlier resolution must win over a stale operator view.
  const [row] = query("UPDATE inquiries SET status='handled', retry_after=NULL " +
    "WHERE status='failed' AND id=" + inquiryId(id) + ' RETURNING id');
  if (row?.id !== id) throw new Error('Unknown inquiry or status is not failed. Nothing changed.');
  print('Marked as handled: ' + id);
}

export async function links(id, { query, exists, print, origin, secret }) {
  const key = inquiryId(id);
  if (!secret || !URL.canParse(origin) || new URL(origin).protocol !== 'https:') {
    throw new Error('Set FILE_LINK_SECRET in this process and the HTTPS SITE_URL in this process or .env.');
  }
  const [row] = query("SELECT id,created_at,files_json FROM inquiries WHERE status <> 'deleting' AND id=" + key);
  if (!row || row.id !== id || !(Date.parse(row.created_at) > Date.now() - retention
      && Date.parse(row.created_at) <= Date.now())) throw new Error('Unknown inquiry or outside 90-day retention.');
  let count = 0;
  for (const [i, file] of attachments(row).entries()) {
    if (!exists(file.key)) continue;
    print(await fileLink(secret, new URL(origin).origin, id, i + 1));
    count++;
  }
  if (!count) throw new Error('No retained drawings found.');
}

export async function removeCustomer(email, { query, remove, confirm, print }) {
  if (email.length > 254 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) throw new Error('Supply one email address.');
  const match = 'email = ' + literal(email) + ' COLLATE NOCASE';
  const rows = [];
  for (;;) {
    const after = rows.length ? ' AND id > ' + literal(rows.at(-1).id) : '';
    const page = query('SELECT id, created_at, files_json FROM inquiries WHERE ' + match + after + ' ORDER BY id LIMIT 100');
    for (const row of page) {
      const files = attachments(row);
      print(row.id + '  ' + row.created_at + '  drawings: ' + files.length);
      rows.push({ ...row, files });
    }
    if (page.length < 100) break;
  }
  if (!rows.length) return print('No matching inquiries.');
  if (await confirm() !== 'yes') return print('Cancelled. Nothing was deleted.');

  // Only touch the reviewed snapshot. Never delete D1 pointers before R2 succeeds.
  for (const row of rows) {
    const id = literal(row.id);
    const where = 'id=' + id + ' AND ' + match + ' AND files_json=' + literal(row.files_json);
    const claimed = query("UPDATE inquiries SET status='deleting' WHERE " + where +
      " AND (retry_after IS NULL OR retry_after <= strftime('%Y-%m-%dT%H:%M:%fZ','now')) RETURNING id");
    if (claimed[0]?.id !== row.id) throw new Error('Record changed or busy. Review and rerun deletion.');
    for (const file of row.files) remove(file.key);
    query('DELETE FROM inquiry_slots WHERE id=' + id);
    const deleted = query('DELETE FROM inquiries WHERE ' + where + " AND status='deleting' RETURNING id");
    if (deleted[0]?.id !== row.id) throw new Error('Deletion not confirmed. Check D1.');
    print('Deleted ' + row.id);
  }
}

export function pending({ query, print }) {
  let last = '';
  for (;;) {
    const after = last ? ' AND id > ' + literal(last) : '';
    const rows = query("SELECT id, created_at, status, attempts, last_error_at FROM inquiries " +
      "WHERE status IN ('pending','failed')" + after + ' ORDER BY id LIMIT 100');
    if (!last && !rows.length) print('No outstanding notifications.');
    for (const row of rows) {
      print([row.id, row.created_at, row.status, 'attempts=' + row.attempts,
        'last_error_at=' + (row.last_error_at ?? '-')].join('  '));
    }
    if (rows.length < 100) return;
    last = rows.at(-1).id;
  }
}

async function main() {
  const [op, value, flag, ...extra] = process.argv.slice(2);
  if (op === 'pending') {
    if ((value && value !== '--local') || flag || extra.length || process.env.npm_config_local) {
      throw new Error('Use npm run inquiry:pending or npm run inquiry:pending -- --local.');
    }
    return pending({ query: (command) => sql(command, value || '--remote'), print: console.log });
  }
  if (!value || (flag && flag !== '--local') || extra.length) throw new Error('Expected one ID or email and optional --local.');
  if (!flag && process.env.npm_config_local) throw new Error("Pass '--' before the ID/email and --local after it.");
  const target = flag || '--remote';
  const query = (command) => sql(command, target);
  const print = console.log;
  if (op === 'show') {
    // Wrangler otherwise writes the entire D1 result, including contact details, to its debug log.
    process.env.WRANGLER_WRITE_LOGS = 'false';
    return show(value, { query, print });
  }
  if (op === 'resolve') return resolve(value, { query, print });
  if (op === 'links') {
    await links(value, {
      query, print, origin: productionEnv().SITE_URL, secret: process.env.FILE_LINK_SECRET,
      // Wrangler has no object HEAD. Discard stdout at the OS level. No temporary drawing copy.
      exists: (key) => wrangler(['r2', 'object', 'get', bucket + '/' + key, target, '--pipe'], true),
    });
  } else if (op === 'delete') {
    await removeCustomer(value, {
      query, print,
      remove: (key) => wrangler(['r2', 'object', 'delete', bucket + '/' + key, target]),
      async confirm() {
        const rl = createInterface({ input: process.stdin, output: process.stdout });
        try { return await rl.question('Delete the listed records and drawings (' + target + ')? Type yes: '); }
        finally { rl.close(); }
      },
    });
  } else throw new Error('Use pending, show, resolve, links or delete.');
}

if (import.meta.main) main().catch((err) => {
  console.error(err.message);
  process.exitCode = 1;
});
