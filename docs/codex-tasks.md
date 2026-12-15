# Early tasks (history)

Kept as a record; don't start work from this file. Roles are now developer and reviewer (AGENTS.md section 7), and current task instructions are in [docs/tasks/](tasks/).

- Task 1 (inquiry API): done in `17b6018`, with a later contract in [api-inquiry.md](api-inquiry.md).
- Task 2 (compliance lint, link check, CI): open, moved to [tasks/compliance-lint.md](tasks/compliance-lint.md).
- Task 3 (review of v2): done, see [review/v2-review.md](review/v2-review.md).

## Task 1: inquiry API (Worker, D1, Turnstile, email)

```
Read AGENTS.md first, especially section 2 (red lines) and section 6 (Inquiry API contract). Implement the inquiry backend for this Astro 7 static site hosted on Cloudflare Workers with static assets. Check current Cloudflare docs for exact config keys before writing them.

Files (create or modify only these):
- worker/index.ts: entry. POST /api/inquiry goes to the handler; every other request goes to env.ASSETS.fetch(request).
- worker/inquiry.ts: parsing, validation, honeypot, Turnstile, rate limit, D1 insert, response shaping.
- worker/notify.ts: notify(env, inquiry) sends the notification through the SEND_EMAIL binding. Keep the email provider behind this one function so it can be swapped.
- worker/schema.sql: table inquiries(id TEXT PK, created_at TEXT, name, email, company, country, phone, products TEXT (JSON array), quantity, message, ip_hash TEXT NOT NULL, user_agent, notified INTEGER NOT NULL DEFAULT 0) and an index on (ip_hash, created_at).
- worker/test/inquiry.test.ts: tests with vitest and @cloudflare/vitest-pool-workers.
- wrangler.jsonc: name "jinchen-site", main "worker/index.ts", assets { directory "./dist", binding "ASSETS", run_worker_first ["/api/*"], not_found_handling "404-page" }, d1_databases binding DB (database jinchen-inquiries), send_email binding SEND_EMAIL, vars INQUIRY_TO and INQUIRY_FROM as placeholders.
- package.json: devDependencies plus scripts test, deploy ("astro build && wrangler deploy"), db:migrate:local, db:migrate:remote.
- .dev.vars.example: TURNSTILE_SECRET_KEY, IP_HASH_SALT.

Contract: follow AGENTS.md section 6 exactly: fields and limits, status codes, JSON shapes, 303 to /thank-you/ for HTML form posts, fake success for the honeypot.

Core logic, in this order:
1. Method other than POST: 405 with Allow: POST.
2. Body over 32 KB (check Content-Length and the actual body): 413. Content-Type must be application/json or application/x-www-form-urlencoded, else 415. In form posts, products can repeat (use getAll).
3. Normalise: trim strings, empty optional strings become null, dedupe products.
4. Honeypot "website" not empty: return the success shape and do nothing else.
5. Validate. On failure: 400 {ok:false,error:"validation",fields:{...}} with short sentence-case instructions such as "Enter your email address."
6. Turnstile, only when TURNSTILE_SECRET_KEY is set: POST to https://challenges.cloudflare.com/turnstile/v0/siteverify with secret, response and remoteip. Invalid or missing token: 400 {ok:false,error:"turnstile"}. Network error or non-200 from siteverify: 500 {ok:false,error:"server"}. When the secret is unset (local dev), skip with console.warn.
7. ip_hash = hex SHA-256 of IP_HASH_SALT + CF-Connecting-IP ("unknown" when the header is missing). Never store or log the raw IP.
8. Rate limit: 5 or more rows with the same ip_hash in the last 60 minutes gives 429 {ok:false,error:"rate_limited"}.
9. Insert: id crypto.randomUUID(), created_at ISO 8601 UTC, products as JSON text, user_agent cut to 300 chars.
10. notify(): plain-text email to INQUIRY_TO from INQUIRY_FROM, Reply-To the customer's email, subject "New inquiry: <name> (<country or 'country not given'>), <n> product(s)". Strip CR and LF from anything that goes into a header. On success set notified = 1.
11. Failure policy from AGENTS.md: email fails, row kept with notified = 0, still success. Store fails but email works, success plus console.error. Both fail: 500.
12. Response: JSON for JSON requests. For form posts whose Accept includes text/html: 303 to /thank-you/ on success, 303 to /contact/?error=1 on validation or Turnstile failure.

Edge cases to cover: message of exactly 5000 chars passes and 5001 fails; consent as true or "true"; products not an array in JSON gives 400; product id not matching ^[a-z0-9-]{1,64}$ gives 400; Unicode names; header injection attempts in name; D1 unavailable; email binding throwing.

Acceptance criteria:
- Tests cover every case in AGENTS.md section 6 and the edge cases above: valid JSON 200, form post 303, honeypot fake success with no row, each validation rule, Turnstile failure, 6th request within an hour gets 429, 405, 413, 415, email failure gives 200 with notified = 0, D1 failure with email success gives 200.
- No raw IP stored or logged.
- npm test passes, the worker type-checks, npm run build still passes, and wrangler dev serves the static pages at / and /what-we-make/, and /products/ answers with a 301 to /what-we-make/ (public/_redirects).

Test commands:
npm install
npm run build
npm test
npx wrangler d1 execute jinchen-inquiries --local --file=worker/schema.sql
npx wrangler dev
curl -i -X POST http://localhost:8787/api/inquiry -H "content-type: application/json" -d '{"name":"Test","email":"buyer@example.com","message":"Need 5000 pcs D15 tie rods","consent":true}'

Do not touch src/, content or compliance/. When you finish, list the files you changed, and list anything in the contract you think is wrong instead of changing it silently.
```

## Task 2: compliance lint, link check and CI

Moved to [tasks/compliance-lint.md](tasks/compliance-lint.md).

## Task 3: review the v2 redesign (frontend)

The v2 redesign was built by Claude (frontend lead). This is Codex's cross-review. The full change from v1.1 is in docs/review/v1.1-to-v2.diff.

```
Read AGENTS.md (sections 2, 5b, 5c, 9 and 11) and CLAUDE.md, then review the v2 redesign in docs/review/v1.1-to-v2.diff. Frontend only; do not redesign anything.

Check and report each finding with file:line and a suggested fix:
1. Logic holes and edge cases in the client scripts:
   - src/components/Header.astro: dropdown (hover, click, keyboard, focusout, outside click, Escape), mobile menu (inert on main and footer, focus to first link and back to the button, --menu-top under the preview banner), hide on scroll.
   - src/components/Band.astro: motion toggle and storage errors.
   - src/components/LineList.astro: pointer-follow loop starts and stops.
   - src/components/ProcessStory.astro: IntersectionObserver and the data-stage mapping when steps have no photo.
   - src/pages/index.astro: the statement script.
   - the inline script in src/layouts/Base.astro (motion choice from localStorage).
2. Null risks: home.heroPhoto null, steps without media in a production build, fewer than 3 confirmed figures, a category with no products, an empty otherEquipment list.
3. Race conditions: CSS view transitions with scripts, resizing across 900 px while the menu is open, scroll events before fonts load.
4. Accessibility: keyboard order, visible focus, aria-expanded and aria-controls, reduced motion, alt text, contrast in the zinc palette (text 4.5:1, large text 3:1) including the band and the photo captions.
5. Performance: srcset and sizes, the eager hero image, layout shift (font swap, aspect-ratio boxes), JS per page.
6. Compliance: no preview-only content in a production build; every photo registered in compliance/photos.json.

Deliverable: docs/review/v2-review.md, findings ranked blocker / should fix / nit. Fix only blockers that are one line and clearly safe; list everything else for Claude Code.

Commands:
npm ci
npm run check
PUBLIC_PREVIEW=true npm run build && npx astro preview
npx astro build --outDir /tmp/dist-prod
npx lighthouse http://localhost:4321/ --form-factor=mobile --only-categories=performance,accessibility,seo

Acceptance: the report covers all six areas; Lighthouse mobile performance >= 90, accessibility >= 95, SEO >= 95, or a finding that explains the gap.
```
