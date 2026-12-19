import { spawnSync } from 'node:child_process';
import { unstable_readConfig } from 'wrangler';
import { productionEnv } from './production-env.mjs';
import { deploymentErrors } from './deploy-check.mjs';

let errors;
try {
  const config = unstable_readConfig({ config: 'wrangler.jsonc' });
  errors = deploymentErrors(config);
  const site = productionEnv().SITE_URL;
  if (!errors.length && (!URL.canParse(site) || new URL(site).protocol !== 'https:' ||
      config.vars.SITE_URL !== new URL(site).origin)) {
    errors.push('Set vars.SITE_URL in wrangler.jsonc to the same HTTPS origin as the production SITE_URL for retry links.');
  }
} catch {
  errors = ['Check wrangler.jsonc syntax and bindings.'];
}
if (errors.length) {
  console.error('Deployment blocked.\n- ' + errors.join('\n- '));
  process.exit(1);
}

// Run the same prebuild checks on Windows and in CI, even after a preview build.
const build = spawnSync(process.execPath, [process.env.npm_execpath, 'run', 'build'], {
  stdio: 'inherit',
  env: { ...process.env, PUBLIC_PREVIEW: 'false' },
});
process.exitCode = build.status ?? 1;
