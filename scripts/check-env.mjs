import { readFileSync } from 'node:fs';
import { isIP } from 'node:net';
import { parseEnv } from 'node:util';

function productionEnv() {
  const env = {};
  for (const file of ['.env', '.env.local', '.env.production', '.env.production.local']) {
    try {
      Object.assign(env, parseEnv(readFileSync(file, 'utf8')));
    } catch (error) {
      if (error.code !== 'ENOENT') throw error;
    }
  }
  return { ...env, ...process.env };
}

// site.ts declares one literal email on its own line. Skip comments but keep
// quoted strings intact (for example, URLs can contain two slashes).
function hasSalesEmail() {
  const source = readFileSync('src/data/site.ts', 'utf8')
    .replace(/"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|\/\*[\s\S]*?\*\/|\/\/[^\n]*/g,
      (token) => token.startsWith('/') ? ' ' : token);
  const site = source.match(/export\s+const\s+site\s*=\s*\{([\s\S]*?)^\}/m)?.[1] ?? '';
  return /^\s*email\s*:\s*(['"])[^\s@'"]+@[^\s@'"]+\.[^\s@'"]+\1\s*(?:as\s+string\s*\|\s*null\s*)?,?\s*$/m.test(site);
}

function validSiteUrl(value) {
  if (!URL.canParse(value)) return false;
  const url = new URL(value);
  const host = url.hostname.replace(/\.$/, '');
  if (url.protocol !== 'https:' || url.username || url.password || isIP(host)) return false;
  if (!/^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$/.test(host)) return false;
  return !/(^|\.)(?:example\.(?:com|net|org)|your-domain\.com|localhost|local|internal|lan|home|test|example|invalid)$/.test(host);
}

function check() {
  const env = productionEnv();
  // Keep the default in sync with site.preview and compliance/rules.json.
  if (env.PUBLIC_PREVIEW === 'true') return;

  const errors = [];
  if (!validSiteUrl(env.SITE_URL?.trim())) {
    errors.push('SITE_URL: set the real site URL, including https://.');
  }
  if (!hasSalesEmail()) {
    errors.push('site.email: set the sales email address in src/data/site.ts.');
  }
  if (!env.PUBLIC_TURNSTILE_SITE_KEY?.trim()) {
    errors.push('PUBLIC_TURNSTILE_SITE_KEY: set the public Turnstile site key.');
  }
  if (errors.length) {
    console.error('Production build blocked:\n- ' + errors.join('\n- '));
    process.exitCode = 1;
  }
}

try {
  check();
} catch {
  // A parser error could contain configuration values.
  console.error('Build configuration check failed. Check the environment files and src/data/site.ts.');
  process.exitCode = 1;
}
