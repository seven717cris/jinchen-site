import { test } from 'node:test';
import assert from 'node:assert/strict';
import { deploymentErrors, hasExpiry } from '../deploy-check.mjs';

const config = {
  vars: { NOTIFIER: 'graph' },
  d1_databases: [{ binding: 'DB', database_name: 'jinchen-inquiries', database_id: crypto.randomUUID() }],
  r2_buckets: [{ binding: 'FILES', bucket_name: 'jinchen-inquiries' }],
};
const rule = 'name:     attachments\r\nenabled:  Yes\r\nprefix:   inq/\r\naction:   Expire objects after 90 days';

test('production requires Graph and a real database', () => {
  const bad = structuredClone(config);
  bad.vars.NOTIFIER = 'console';
  bad.d1_databases[0].database_id = '00000000-0000-0000-0000-000000000000';
  const errors = deploymentErrors(bad, () => rule);
  assert.match(errors.join(' '), /NOTIFIER/);
  assert.match(errors.join(' '), /database_id/);
});

test('enabled, exact prefix and age-based expiration must belong to one rule', () => {
  assert.deepEqual(deploymentErrors(config, (args) => {
    assert.deepEqual(args, ['r2', 'bucket', 'lifecycle', 'list', 'jinchen-inquiries']);
    return rule + ', Abort incomplete multipart uploads after 1 days';
  }), []);
  for (const value of ['', rule.replace('90', '190'), rule.replace('Yes', 'No'), rule.replace('inq/', 'INQ/'),
    rule.replace('Expire objects', 'Abort incomplete multipart uploads'),
    rule.replace('90', '30') + '\n\n' + rule.replace('inq/', 'other/')]) {
    assert.equal(hasExpiry(value), false);
    assert.match(deploymentErrors(config, () => value).join(' '), /90 days/);
  }
  assert.match(deploymentErrors(config, () => { throw Error(); }).join(' '), /Could not verify/);
});
