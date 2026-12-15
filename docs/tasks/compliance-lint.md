# 任务：正式的合规检查、断链检查和自动构建

负责：**审查方**。状态：未开始，上线前必须完成。

现在每轮跑的"合规自检"是开发方放在 `.cache/scratch/selfcheck.mjs` 的临时脚本，不进仓库，换电脑就没有了。这个任务把它变成正式工具。规则以 `compliance/rules.json` 为准。

把下面整段交给审查方：

```
Read AGENTS.md (sections 2, 5d, 5e, 7 and 9), docs/handoff.md and compliance/rules.json. Implement the automated checks and CI for this Astro 7 site.

Files (create or modify only these):
- scripts/compliance-lint.mjs: implements compliance/rules.json.
  a) forbidden patterns: scan the source globs as raw text, and dist HTML with tags stripped but keeping alt and title attributes, meta content and JSON-LD text. Decode HTML entities before matching. Any match is an error with file, line (for source files) and a 60-character excerpt.
  b) entries with "fromEnv" read a JSON array of regex strings from that environment variable (COMPLIANCE_PRIVATE_TERMS). In CI (CI=true) a missing or invalid value is an error; locally it is a warning. Never print the patterns' values in output.
  c) claims patterns: an error unless compliance/evidence.json has an entry with the same claim id whose files include the source file. For dist pages, map /products/<category>/<id>/ to src/content/products/<id>.md, category pages to src/content/categories/<id>.md, and other pages to their .astro file. Entries may also back a claim with an owner's confirmation ("basis": "owner-confirmation", with "confirmedOn"); treat them like documents.
  h) dimensions (added 15 Dec 2026): in dist HTML text, alt, title and aria-label text, meta content and JSON-LD (not CSS, not other scripts), every match of rules.json dimensions.pattern is an error unless an evidence.json entry with claim "dimension" lists the same text in "values" (compare with whitespace collapsed). Report the page and a 60-character excerpt.
  d) images in dist: <img data-kind="render"> must sit in a <figure> whose <figcaption> matches ^3D rendering; data-kind="drawing" captions must contain "not to scale"; data-kind="photo": the src and every srcset URL must be listed in compliance/photos.json (entries list files as public/... paths, so prefix the URL with public).
  g) production mode: no file in dist (HTML, CSS or JS) may contain preview-only markup or styles: photo-slot, preview-banner, preview-note, the text "Preview build". The contact page form must have action="/api/inquiry" and an enabled submit button; in a preview build it must have no action and a disabled submit button.
  e) no file under public/ whose path matches a forbidden pattern.
  f) production mode (PUBLIC_PREVIEW is not "true"): SITE_URL set and not containing example.com; the email field in src/data/site.ts not null (a regex on the file is enough); PUBLIC_TURNSTILE_SITE_KEY set.
  i) renders: every file in rules.json renders.folder must be listed in renders.register with all requiredFields, and every <img> in dist whose src is in that folder needs a <figcaption> that contains renders.caption.
  j) spelling: matches of rules.json spelling.patterns are hints. Print file, line, a 60-character excerpt and "use"; never change the exit code because of them. Skip file names, paths and URLs.
  Output a readable list and exit 1 on any error; --json prints machine-readable results.
- scripts/check-links.mjs: every internal href and src in dist (root-relative or relative) must resolve to a file in dist, with directories resolving to index.html. Ignore http(s), mailto, tel and pure #fragments. Exit 1 on any broken link.
- scripts/test/*.test.mjs: node:test unit tests using small fixture folders, including a forbidden word in alt text, a claim with and without evidence, a render without the caption, a broken link, an unlisted render, a British spelling (hint, exit 0).
- package.json scripts: lint:compliance, check:links, test:scripts, verify (check, build, lint:compliance, check:links, test:scripts, test).
- .github/workflows/ci.yml: Node 22, npm ci. Pull requests: PUBLIC_PREVIEW=true build, then verify. Main: production build with secrets SITE_URL, PUBLIC_TURNSTILE_SITE_KEY and COMPLIANCE_PRIVATE_TERMS, then verify. Add a deploy job with CLOUDFLARE_API_TOKEN, gated by if: vars.DEPLOY_FROM_ACTIONS == 'true', and document in README that Cloudflare Workers Builds connected to the repo is the default way to deploy.

Edge cases: always use the i and u regex flags; multiline text; Chinese characters; CRLF line endings; a pattern that matches inside a URL is still reported.

Acceptance criteria:
- On the current repo, with PUBLIC_PREVIEW=true and COMPLIANCE_PRIVATE_TERMS set to a test value, lint and link check pass with 0 errors.
- Each fixture proves its rule fails when it should.
- The workflow file is valid (run actionlint if available).

Test commands:
npm ci
PUBLIC_PREVIEW=true npm run build
COMPLIANCE_PRIVATE_TERMS='["\\bexample customer\\b"]' npm run lint:compliance
npm run check:links
npm run test:scripts

Keep what is in package.json and scripts/ now (prebuild, check-env, production-deploy). Temporary files go in .cache/. Do not change the patterns in compliance/rules.json or any frontend file. If you think a rule is wrong, say so in your summary.
```
