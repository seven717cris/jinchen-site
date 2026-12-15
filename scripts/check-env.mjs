import { readFileSync } from 'node:fs';
import ts from 'typescript';
import { loadEnv } from 'vite';

function unwrap(expression) {
  while (ts.isAsExpression(expression) || ts.isParenthesizedExpression(expression)
    || ts.isSatisfiesExpression(expression)) {
    expression = expression.expression;
  }
  return expression;
}

// Inspect the same site.email literal used by Astro, without executing site.ts
// or accepting a commented example as the sales address.
function hasSalesEmail() {
  const path = 'src/data/site.ts';
  const source = ts.createSourceFile(path, readFileSync(path, 'utf8'), ts.ScriptTarget.Latest);
  const declarations = source.statements.filter(ts.isVariableStatement)
    .flatMap((statement) => statement.declarationList.declarations);
  const site = declarations.find((decl) => decl.name.text === 'site');
  if (!site?.initializer) return false;
  const object = unwrap(site.initializer);
  if (!ts.isObjectLiteralExpression(object)) return false;
  const email = object.properties.find((prop) => prop.name?.text === 'email');
  if (!email || !ts.isPropertyAssignment(email)) return false;
  const value = unwrap(email.initializer);
  return ts.isStringLiteralLike(value) && /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value.text);
}

function validSiteUrl(value) {
  if (!URL.canParse(value)) return false;
  const url = new URL(value);
  return ['https:', 'http:'].includes(url.protocol) && !/example\.com/i.test(url.hostname);
}

function check() {
  const env = loadEnv('production', process.cwd(), ['SITE_URL', 'PUBLIC_']);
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
