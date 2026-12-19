import { readFileSync } from 'node:fs';
import { parseEnv } from 'node:util';

export function productionEnv() {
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
