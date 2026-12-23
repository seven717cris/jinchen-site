import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { canPublish, lastSuccess } from '../news-release.mjs';

const base = 'a'.repeat(40);
const head = 'b'.repeat(40);
const repo = 'owner/site';
const article = ':000000 100644 0000000 1234567 A\tsrc/data/news/order-guide.json';
const approved = {
  merged_at:'2026-12-23', merged_by:{login:'owner'}, merge_commit_sha:head,
  base:{ref:'main',repo:{full_name:repo}},
};
const check = options => canPublish({
  repo, base, head, commits:[head], changes:[article],
  pullFor:async () => approved, ...options,
});

test('owner merge of news content can publish, including locales and original artwork', async () => {
  assert.equal(await check({changes:[article, article.replace('order-guide','locales/ja'),
    article.replace('src/data/news/order-guide.json','public/images/news/order-guide.webp')]}), true);
});
test('reject direct pushes, unmerged, wrong owner, wrong target or unapproved earlier commit', async () => {
  for (const pr of [null, {...approved, merged_at:null}, {...approved,merged_by:{login:'other'}},
    {...approved,base:{ref:'test',repo:{full_name:repo}}}, {...approved,merge_commit_sha:base}]) {
    await assert.rejects(check({pullFor:async () => pr}), /approval/);
  }
  await assert.rejects(check({commits:[head, 'c'.repeat(40)]}), /approval/);
});
test('reject unrelated edits, symlinks, deletions, missing baseline and artwork alone', async () => {
  for (const row of ['worker/index.ts','src/data/site.ts','src/data/news/locales/admin.json']) {
    await assert.rejects(check({changes:[article, article.split('\t')[0] + '\t' + row]}));
  }
  for (const change of [article.replace('100644','120000'), article.replace(' A',' D'),
    article.replace('order-guide','locales/es')]) {
    await assert.rejects(check({changes:[change]}));
  }
  await assert.rejects(check({base:''}));
});
test('skip a deployed SHA, ignore failed attempts when finding the last release', async () => {
  const get = async path => path.includes('environment=') ? [{id:2,sha:head},{id:1,sha:base}]
    : [{state:path.includes('/1/') ? 'success' : 'failure'}];
  assert.equal(await lastSuccess(get), base);
  assert.equal(await check({base:head}), false);
});
test('workflow defaults off, has no push or PR trigger and requires passing build before deployment', () => {
  const yml = readFileSync('.github/workflows/publish-news.yml','utf8');
  assert.match(yml, /NEWS_PUBLISH_ENABLED == 'true'/);
  assert.match(yml, /refs\/heads\/main/);
  assert.match(yml, /0 2 \* \* 2,4,6/);
  assert.doesNotMatch(yml, /push:|pull_request:|continue-on-error|always\(\)/);
  assert.match(yml, /needs.gate.outputs.publish == 'true'[\s\S]*run: npm run build\s+[\s\S]*node --test scripts\/test-site.mjs[\s\S]*npm run deploy/);
});
