import { database, sql, wrangler } from './cloudflare.mjs';

const target = process.argv[2];
if (!['--local', '--remote'].includes(target)) throw new Error('Specify --local or --remote.');
wrangler(['d1', 'execute', database, target, '--file=worker/schema.sql', '--yes']);
// CREATE TABLE IF NOT EXISTS does not upgrade existing installations.
// Check each column so a partially applied migration is safe to resume.
const existing = new Set(sql('PRAGMA table_info(inquiries)', target).map((r) => r.name));
for (const [column, type] of Object.entries({
  attempts: 'INTEGER NOT NULL DEFAULT 0', last_error_at: 'TEXT', retry_after: 'TEXT',
})) {
  if (!existing.has(column)) sql('ALTER TABLE inquiries ADD COLUMN ' + column + ' ' + type, target);
}
console.log('D1 inquiry schema ready (' + target.slice(2) + ').');
