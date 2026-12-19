import { spawnSync } from 'node:child_process';
import { createRequire } from 'node:module';
import { dirname, join } from 'node:path';

const require = createRequire(import.meta.url);
const cli = join(dirname(require.resolve('wrangler/package.json')), 'bin/wrangler.js');
export const bucket = 'jinchen-inquiries';
export const database = 'jinchen-inquiries';

export function wrangler(args, discard = false) {
  const result = spawnSync(process.execPath, [cli, ...args], {
    encoding: 'utf8', stdio: ['ignore', discard ? 'ignore' : 'pipe', 'pipe'],
    maxBuffer: 8 * 1024 * 1024, timeout: 120000,
    env: { ...process.env, WRANGLER_HIDE_BANNER: 'true', NO_COLOR: '1' },
  });
  if (result.status !== 0) {
    if (discard && result.stderr?.includes('The specified key does not exist.')) return false;
    // CLI diagnostics can contain SQL, private object names or configuration.
    throw new Error('Wrangler failed. Check the account, permissions, connection and bindings.');
  }
  return discard ? true : result.stdout;
}

export function sql(command, target = '--remote') {
  const output = wrangler(['d1', 'execute', database, target, '--json', '--command', command]);
  let data;
  try { data = JSON.parse(output); } catch { throw new Error('Invalid Wrangler D1 output.'); }
  if (!Array.isArray(data) || !data.length || data.some((r) => !r.success || !Array.isArray(r.results))) {
    throw new Error('D1 did not confirm the operation.');
  }
  return data.at(-1).results;
}
