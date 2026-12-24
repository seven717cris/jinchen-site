import { execFileSync } from 'node:child_process';
import { appendFileSync } from 'node:fs';
import { translations } from '../src/i18n/languages.mjs';

const sha = /^[a-f0-9]{40}$/;
const slug = '[a-z0-9]+(?:-[a-z0-9]+)*';
const article = new RegExp('^src/data/news/' + slug + '\\.json$');
const image = new RegExp('^public/images/news/' + slug + '\\.webp$');
const locales = new Set(translations.map(({code}) => 'src/data/news/locales/' + code + '.json'));

export async function canPublish({ repo, base, head, commits, changes, pullFor }) {
  if (!sha.test(base) || !sha.test(head)) throw Error('Missing or invalid release baseline');
  if (base === head) return false;
  if (commits[0] !== head) throw Error('Invalid main history');
  let hasArticle = false;
  for (const line of changes) {
    const [meta, file] = line.split('\t');
    if (!/^:\d{6} 100644 \w+ \w+ [AM]$/.test(meta)) throw Error('Unexpected file type or deletion');
    if (article.test(file)) hasArticle = true;
    else if (!image.test(file) && !locales.has(file)) throw Error('Non-news changes require manual release');
  }
  if (!hasArticle) throw Error('No article changed');
  for (const commit of commits) {
    const pr = await pullFor(commit);
    if (!pr?.merged_at || pr.merge_commit_sha !== commit || pr.base?.ref !== 'main' ||
        pr.base.repo?.full_name !== repo || pr.merged_by?.login !== repo.split('/')[0]) {
      throw Error('Missing owner merge approval for ' + commit);
    }
  }
  return true;
}

export async function lastSuccess(get) {
  const deployments = await get('deployments?environment=jinchen-news-production&per_page=30');
  for (const deployment of deployments) {
    const statuses = await get('deployments/' + deployment.id + '/statuses?per_page=100');
    if (statuses.some(s => s.state === 'success')) return deployment.sha;
  }
  if (deployments.length === 30) throw Error('Review deployment history before retrying');
}

async function run() {
  const { GITHUB_REPOSITORY: repo, GITHUB_SHA: head, NEWS_BASE_SHA: initial, GH_TOKEN, GITHUB_OUTPUT } = process.env;
  if (!sha.test(initial) || !sha.test(head)) throw Error('Check initial deployed SHA and workflow SHA');
  const get = async path => {
    const response = await fetch('https://api.github.com/repos/' + repo + '/' + path, {
      headers: { Authorization:'Bearer ' + GH_TOKEN, Accept:'application/vnd.github+json' },
    });
    if (!response.ok) throw Error('GitHub release check failed ' + response.status);
    return response.json();
  };
  const git = (...args) => execFileSync('git', args, {encoding:'utf8'}).trim().split('\n').filter(Boolean);
  const previous = await lastSuccess(get);
  if (previous && !sha.test(previous)) throw Error('Invalid deployment history');
  // A new manual production release can advance the explicitly configured baseline.
  const history = git('rev-list','--first-parent',head);
  const bases = previous ? [initial, previous] : [initial];
  if (!bases.every(b => history.includes(b))) throw Error('Baseline is not on main');
  const base = history.find(h => bases.includes(h));
  const publish = await canPublish({
    repo, base, head, commits:history.slice(0, history.indexOf(base)),
    changes:git('diff','--raw','--no-renames',base,head),
    pullFor:async commit => {
      const pulls = await get('commits/' + commit + '/pulls');
      const merged = pulls.find(p => p.merge_commit_sha === commit && p.base.ref === 'main');
      return merged && get('pulls/' + merged.number);
    },
  });
  appendFileSync(GITHUB_OUTPUT, 'publish=' + publish + '\n');
}
if (import.meta.main) await run();
