import { stripVTControlCharacters } from 'node:util';
import { bucket, database, wrangler } from './cloudflare.mjs';

export function hasExpiry(output) {
  // Wrangler prints labelled records, not JSON. Never combine fields from different rules.
  return stripVTControlCharacters(output).split(/^name:[ \t]*/m).slice(1).some((block) => {
    const lines = block.trim().split(/\r?\n/).map((line) => line.trim());
    return lines.length === 4 && /^enabled:\s+Yes$/.test(lines[1])
      && /^prefix:\s+inq\/$/.test(lines[2])
      && /^action:\s+/.test(lines[3])
      && lines[3].replace(/^action:\s+/, '').split(/,\s*/).includes('Expire objects after 90 days');
  });
}

export function deploymentErrors(config, run = wrangler) {
  const errors = [];
  if (config.vars?.NOTIFIER !== 'graph') {
    errors.push('NOTIFIER must be graph. Configure Microsoft 365 secrets and change wrangler.jsonc. Console mode cannot send mail.');
  }
  const db = config.d1_databases?.find((entry) => entry.binding === 'DB');
  if (db?.database_name !== database || !db.database_id || /^0+$/.test(db.database_id.replaceAll('-', ''))) {
    errors.push('Set DB.database_id in wrangler.jsonc to the real jinchen-inquiries D1 UUID and run npm run db:migrate:remote.');
  }
  if (!config.r2_buckets?.some((b) => b.binding === 'FILES' && b.bucket_name === bucket)) {
    errors.push('Bind FILES to the private jinchen-inquiries R2 bucket in wrangler.jsonc.');
  }
  if (errors.length) return errors;
  try {
    if (!hasExpiry(run(['r2', 'bucket', 'lifecycle', 'list', bucket]))) {
      errors.push('Enable the jinchen-inquiries rule to expire objects under inq/ after 90 days. Run npm run r2:lifecycle or correct the rule in R2.');
    }
  } catch {
    errors.push('Could not verify R2. Check Wrangler login and permissions, then run wrangler r2 bucket lifecycle list jinchen-inquiries.');
  }
  return errors;
}
