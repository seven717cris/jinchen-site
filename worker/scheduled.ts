import { GraphNotifier } from './notify';
import type { Env, StoredFile } from './types';

const HOUR = 3600000;
const DAY = 24 * HOUR;
const iso = (ms: number) => new Date(ms).toISOString();

// Use UTC calendar years, clamping Feb 29 to Feb 28 in non-leap years.
export async function cleanup(db: D1Database, now: number) {
  const cutoff = new Date(now);
  const month = cutoff.getUTCMonth();
  cutoff.setUTCFullYear(cutoff.getUTCFullYear() - 2);
  if (cutoff.getUTCMonth() !== month) cutoff.setUTCDate(0);
  await db.batch([
    db.prepare('DELETE FROM inquiry_slots WHERE created_at <= ? OR id IN ' +
      '(SELECT id FROM inquiries WHERE created_at < ?)').bind(now - HOUR, cutoff.toISOString()),
    db.prepare('DELETE FROM inquiries WHERE created_at < ?').bind(cutoff.toISOString()),
    db.prepare("UPDATE inquiries SET files_json = '[]' WHERE files_json <> '[]' AND created_at <= ?")
      .bind(iso(now - 90 * DAY)),
  ]);
}

type Pending = {
  id: string; created_at: string; name: string; email: string; message: string;
  company: string | null; country: string | null; products: string;
  configs_json: string | null; files_json: string; attempts: number;
};

// A lease also covers the initial send. A crashed invocation cannot lock a row forever.
export const leaseUntil = (now: number) => iso(now + 15 * 60000);

export async function recordDelivery(db: D1Database, id: string, attempt: number,
  sent: boolean, now: number) {
  if (sent) {
    await db.prepare("UPDATE inquiries SET status='notified', retry_after=NULL " +
      "WHERE id=? AND status='pending' AND attempts=?").bind(id, attempt).run();
  } else {
    await db.prepare("UPDATE inquiries SET last_error_at=?, retry_after=?, " +
      "status=CASE WHEN created_at<=? THEN 'failed' ELSE 'pending' END " +
      "WHERE id=? AND status='pending' AND attempts=?")
      .bind(iso(now), attempt === 1 ? iso(now) : leaseUntil(now), iso(now - 3 * DAY), id, attempt).run();
  }
}

export async function dailySummary(env: Env) {
  if (env.NOTIFIER !== 'graph') return;
  try {
    const counts = await env.DB.prepare(
      "SELECT COUNT(CASE WHEN status='pending' THEN 1 END) AS pending, " +
      "COUNT(CASE WHEN status='failed' THEN 1 END) AS failed FROM inquiries WHERE status IN ('pending','failed')"
    ).first<{ pending: number; failed: number }>();
    if (counts && (counts.pending || counts.failed)) {
      await new GraphNotifier(env, env.SITE_URL ?? '').summary(counts.pending, counts.failed);
    }
  } catch {
    console.error('Daily inquiry summary failed');
  }
}

export async function retryPending(env: Env, now: number) {
  if (env.NOTIFIER !== 'graph') return;
  const origin = new URL(env.SITE_URL ?? '');
  if (origin.protocol !== 'https:') throw new Error('Set the production SITE_URL binding.');
  const graph = new GraphNotifier(env, origin.origin);
  const current = iso(now);
  await env.DB.prepare("UPDATE inquiries SET status='failed', retry_after=NULL WHERE status='pending' " +
    "AND created_at <= ? AND (retry_after IS NULL OR retry_after <= ?)").bind(iso(now - 3 * DAY), current).run();

  // Claim and read in one D1 statement. A second scheduler cannot send the same batch.
  const batch = await env.DB.prepare(
    "UPDATE inquiries SET attempts=attempts+1, retry_after=? WHERE id IN (" +
    "SELECT id FROM inquiries WHERE status='pending' AND created_at BETWEEN ? AND ? " +
    "AND (retry_after IS NULL OR retry_after <= ?) ORDER BY last_error_at, created_at, id LIMIT 20) " +
    "RETURNING id, created_at, name, email, company, country, message, products, configs_json, files_json, attempts"
  ).bind(leaseUntil(now), iso(now - 7 * DAY), current, current).all<Pending>();
  for (const row of batch.results) {
    let sent = false;
    try {
      const files: StoredFile[] = JSON.parse(row.files_json);
      await graph.send({
        id: row.id, createdAt: row.created_at, name: row.name, email: row.email, company: row.company,
        country: row.country, message: row.message, products: JSON.parse(row.products), configs: row.configs_json,
      }, files);
      sent = true;
    } catch {
      console.error('Graph retry failed', row.id);
    }
    await recordDelivery(env.DB, row.id, row.attempts, sent, now);
  }
}
