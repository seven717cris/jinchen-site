import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';

const script = fileURLToPath(new URL('../check-env.mjs', import.meta.url));
const siteUrl = 'https://factory.jinchen-check.org';
const siteKey = 'test-public-key';
const mailbox = 'sales@factory.invalid';

function check(t, { email = null, vars = {}, file = '' } = {}) {
  const cwd = mkdtempSync(join(tmpdir(), 'jinchen-env-'));
  t.after(() => rmSync(cwd, { recursive: true, force: true }));
  mkdirSync(join(cwd, 'src/data'), { recursive: true });
  writeFileSync(join(cwd, 'src/data/site.ts'), [
    "// email: 'comment@factory.invalid',",
    'export const site = {',
    '  /*',
    '  email: "comment@factory.invalid",',
    '  */',
    '  email: ' + JSON.stringify(email) + ' as string | null,',
    '} as const;',
  ].join('\n'));
  writeFileSync(join(cwd, '.env'), file);
  const env = { ...process.env };
  for (const name of ['SITE_URL', 'PUBLIC_TURNSTILE_SITE_KEY', 'PUBLIC_PREVIEW', 'NODE_ENV']) {
    delete env[name];
  }
  const result = spawnSync(process.execPath, [script], {
    cwd, encoding: 'utf8', env: { ...env, ...vars },
  });
  assert.ifError(result.error);
  for (const value of [siteUrl, siteKey, mailbox, 'hidden.example.com']) {
    assert.ok(!(result.stdout + result.stderr).includes(value), 'configuration value leaked');
  }
  return result;
}

test('production reports all missing settings without exposing values', (t) => {
  const result = check(t, { vars: { PUBLIC_PREVIEW: 'false' } });
  assert.equal(result.status, 1);
  for (const field of ['SITE_URL', 'site.email', 'PUBLIC_TURNSTILE_SITE_KEY']) {
    assert.ok(result.stderr.includes(field));
  }
});

test('rejects non-HTTPS, local, IP and placeholder site URLs', (t) => {
  for (const SITE_URL of [
    'http://factory.jinchen-check.org', 'https://example.com', 'https://shop.your-domain.com',
    'https://localhost:8787', 'https://app.localhost.', 'https://factory.local',
    'https://127.0.0.1', 'https://[::1]:443', 'https://192.168.1.12',
    'https://intranet', 'https://example.org', 'https://factory.invalid',
  ]) {
    const result = check(t, { email: mailbox, vars: { SITE_URL, PUBLIC_TURNSTILE_SITE_KEY: siteKey } });
    assert.equal(result.status, 1);
    assert.match(result.stderr, /SITE_URL/);
    assert.ok(!result.stderr.includes(SITE_URL));
  }
});

test('unset preview defaults to production and rejects placeholders and blank fields', (t) => {
  const result = check(t, {
    email: '  ',
    file: 'SITE_URL=https://hidden.example.com\nPUBLIC_TURNSTILE_SITE_KEY="  "\n',
  });
  assert.equal(result.status, 1);
  assert.match(result.stderr, /SITE_URL/);
  assert.match(result.stderr, /site\.email/);
  assert.match(result.stderr, /PUBLIC_TURNSTILE_SITE_KEY/);
});

test('a commented-out address cannot enable production', (t) => {
  const result = check(t, { vars: { SITE_URL: siteUrl, PUBLIC_TURNSTILE_SITE_KEY: siteKey } });
  assert.equal(result.status, 1);
  assert.match(result.stderr, /site\.email/);
  assert.doesNotMatch(result.stderr, /SITE_URL|PUBLIC_TURNSTILE_SITE_KEY/);
});

test('reads the project env file and respects shell overrides', (t) => {
  const result = check(t, {
    email: mailbox,
    file: 'SITE_URL=https://hidden.example.com\nPUBLIC_TURNSTILE_SITE_KEY=' + siteKey,
    vars: { SITE_URL: siteUrl, PUBLIC_PREVIEW: 'false' },
  });
  assert.equal(result.status, 0);
});

test('only an explicit preview skips the production gate', (t) => {
  assert.equal(check(t, { file: 'PUBLIC_PREVIEW=true' }).status, 0);
  const result = check(t, { file: 'PUBLIC_PREVIEW=true', vars: { PUBLIC_PREVIEW: 'false' } });
  assert.equal(result.status, 1);
  assert.match(result.stderr, /SITE_URL/);
});
