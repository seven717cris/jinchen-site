import { spawnSync } from 'node:child_process';
import { readFileSync } from 'node:fs';

if (readFileSync('wrangler.jsonc', 'utf8').includes('00000000-0000-0000-0000-000000000000')) {
  console.error('Deployment blocked. Set the D1 database_id in wrangler.jsonc first.');
  process.exit(1);
}

// Run the same prebuild checks on Windows and in CI, even after a preview build.
const build = spawnSync(process.execPath, [process.env.npm_execpath, 'run', 'build'], {
  stdio: 'inherit',
  env: { ...process.env, PUBLIC_PREVIEW: 'false' },
});
process.exitCode = build.status ?? 1;
