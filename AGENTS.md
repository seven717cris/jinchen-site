# AGENTS.md: JINCHEN website

Read this file before changing anything in the repository. It is the single source of truth for any agent (Claude Code, Codex, Cursor, Antigravity or another tool) and for people working on the site.

> 给老板的一句话：网站按你 2026-12-15 定的 6 类焊接结构件展示，每类都只是同类示例，按图定做。不管以后卖什么，下面的"红线"来自已签的供货协议，任何工具、任何人改网站都必须遵守。

## 1. What this site is

- Company: Nanjing JINCHEN Import & Export Co., Ltd. (brand shown as JINCHEN) is the trading company. Our factory is in the same city, Nanjing. Say it this way on the site; the wording lives in `src/data/site.ts` (`about`).
- Audience: overseas buyers of construction hardware: distributors, contractors' purchasing teams, solar and fencing installers.
- Job of the site: show that we can make the product to the buyer's drawing, and turn visits into quote requests.
- Product lines (owner, 15 Dec 2026): medium and large welded steel structures made to the buyer's drawing. /what-we-make/ shows six kinds as examples (solar ground-mount structures; pipe supports and pipe racks; rooftop equipment supports; anchor bolt cages and foundation templates; column base plates and embedded plates; custom welded fabrications), with illustrations and no sizes. Later batches and the exclusions: [docs/background.md](docs/background.md) section 3. The 8 old example products (formwork accessories, ground screws) were never made by us and are offline: they stay in `src/content/products/` as `draft: true`, and their old URLs redirect to /what-we-make/.
- Status: v2 preview (redesign with real factory photos, 14 Dec 2026). Contact details, domain and Turnstile keys are not set yet (see section 8). Where work stands: section 11.
- Background (the friend's site we took structure from, the owner's requirements, candidate product lines, machines): [docs/background.md](docs/background.md).

## 2. Red lines (do not cross)

These come from a signed supply agreement with an existing OEM customer and from advertising law. A build that breaks them must not ship. `compliance/rules.json` enforces most of them automatically; the rest need judgment.

1. **Never name, show or hint at the existing OEM customer.** No names, logos, photos, renders, drawings, specifications or "we supply an Australian brand" style references. The customer's names are kept out of the repository: the lint reads them from the `COMPLIANCE_PRIVATE_TERMS` secret. Keep this repository private anyway. This rule also covers factory photos and videos: no goods made for that customer may be visible.
2. **Stay out of the customer's product lines, for the whole customer group.** The existing customer counts as one group: head office, every branch and foreign company, every division (supply agreement, clause 12.6). Whatever a part looks like, if it belongs to one of these lines, or is a part or accessory for one, we don't make, show or mention it:
   - ladders; scaffolding of every kind, its parts and accessories; work and lifting platforms; stairs; access ramps, walkways and access bridges;
   - edge protection, enclosures and guardrail systems, including clamps to beam edges; construction hoists; aircraft boarding and maintenance stands; maintenance access structures for defence and mining; order pickers; floor and surface protection; shrink-wrap products;
   - the earlier red zone: temporary fencing, hoarding, crowd control and road barriers, steel props, gratings.

   **Design limits:** no couplers, bases or adjustable U-heads that fit 48.3 mm scaffold tube; no beam-edge clamps that carry a guardrail; no product that people can stand or walk on. Anything on the "Watching" list in docs/background.md needs a lawyer's check of clause 12.6 and the owner's written consent first; the agreement also asks for one month's notice before marketing similar or competing products.
3. **Never use the customer's material.** Their drawings, specifications, samples, tooling and fixture designs, and anything developed while making their goods, stay out of this repository and out of product content. Every new product is our own design (clauses 11.2 and 12.5).
4. **No claim without evidence.** Certifications, standards compliance, load ratings, coating thickness, stock levels, sales figures, superlatives ("leading", "No.1"), years in business and customer counts are only allowed when `compliance/evidence.json` lists a document we hold or the owner's dated confirmation (`basis: owner-confirmation`; the home page figures and the commitments on inspections, zinc thickness, threads, samples, photos and videos, packing, documents, the 48-hour reply and the handling of drawings were confirmed on 15 Dec 2026). Use the registered wording without extending it. Until then, write what we do ("we can test samples"), not what a test would show. Sizes, weights and areas with a unit (mm, kg, m² and so on) count as claims too: none may appear on a public page or in JSON-LD unless `compliance/evidence.json` lists that value (`dimensions` in `compliance/rules.json`).
5. **Label every image honestly.** Renders are captioned "3D rendering". Drawings and illustrations are captioned "Illustration, not to scale". Photos must be of our own products or factory and listed in `compliance/photos.json`. The `ProductImage` and `Photo` components write these captions; don't bypass them.
6. **Check design patents before copying any other company's product appearance**, in China and in the target markets. Prefer generic, standard shapes and our own design details.
7. **Photos show our own factory and machines only.** Crop out goods made for other customers (galvanized panels, posts with base plates, barriers, mesh panels, frames), die and fixture shelves (customer tooling belongs to the customer) and people. Crop out or paint out our factory's name (name signs, nameplates, logos), phone numbers, readable screen content, customer labels, shipping marks and customer brands, vehicle plates and container numbers. **Equipment makers' brands, model numbers and trademarks on our machines may stay** (owner's decision, 14 Dec 2026). No photos of loaded stillages (owner, 15 Dec 2026). Strip location data. See section 5c.
8. **Borrow style, not content.** The site takes its structure from award-winning industrial sites and a friend's site (wenzhouroller.com). Never copy their text, images, code or brand colours (black, red, white).

## 3. Stack and hosting

- Astro 7, static output, TypeScript strict. No UI framework; small vanilla scripts per component (header menu, motion band, statement, process story, inquiry form). No 3D decoration, no video, no scripts from other servers (owner's decision). One exception, asked for by the owner on 15 Dec 2026: the inquiry page previews a buyer's own STEP file in 3D.
- Drawing uploads on the inquiry page (`src/components/FileField.astro`, `src/scripts/upload/`): previews are made in the visitor's browser and nothing is sent before the form is. STEP uses `occt-import-js` (LGPL-2.1, a separate .wasm file) and `three`, DXF uses `dxf-parser`; each loads only when such a file is picked, so other pages carry none of it. Limits live in `rules.ts` and must match the Worker. Licences: `public/licenses/`.
- `occt-import-js` builds functions at run time, so `public/_headers` gives its worker (`/_astro/workers/step.worker/*`) its own policy with 'unsafe-eval'. Never add 'unsafe-eval' to the policy of the pages.
- Fonts: Archivo variable, self-hosted in `public/fonts/` (SIL OFL, licence file included). No third-party font or analytics requests.
- Hosting: Cloudflare Workers with static assets. `dist/` is served as assets; a Worker handles `/api/*`.
- Production deployment must build with `npm run build`. Never invoke `astro build` directly. That bypasses the production checks in `scripts/check-env.mjs`.
- Security and cache headers: `public/_headers`.
- Illustrations: `tools/drawings.py` generates `public/drawings/types/*.svg` (the six kinds on /what-we-make/). Factory photos: `tools/photos.py` (section 5c).

## 4. Directory map

```
src/
  content.config.ts      data contract for categories and products (architect owns)
  content/categories/    one Markdown file per category
  content/products/      one Markdown file per product
  data/site.ts           company facts, part types, figures, commitments, processes; null = hidden
  layouts/Base.astro     <head>, SEO, JSON-LD Organization, preview banner
  components/            Header, Footer, Band (scrolling words), LineList (part types on the home page),
                         ProcessStory, Photo, ProductImage, SizeTable, InquiryForm,
                         ...
  pages/                 routes; what-we-make.astro lists the part types; products/[category]/[slug].astro
                         is the product page template (no pages while every product is a draft)
public/                  fonts, drawings/types, images/factory (photos), favicon, _headers, _redirects
compliance/              rules.json, evidence.json, photos.json
tools/drawings.py        illustration generator
tools/photos.py          photo crop and export (config: tools/photos.config.json)
worker/                  Cloudflare Worker for /api/inquiry (Codex)
scripts/                 compliance lint and link check (Codex)
```

## 5. Data contract (products)

Defined in `src/content.config.ts`. Summary:

- `title`, `category` (reference), `order`, `summary` (max 220 chars), `status`: made-to-order or in-production.
- `images[]`: `src` (under /public), `alt` (min 8 chars), `kind` render, drawing or photo, `width`, `height`.
- `facts[]`: 2 to 7 label/value pairs shown in the title block.
- `sizeTable`: `columns[]` {key, label, unit?}, `rows[]`, `note?`.
- `ratings[]`: label, value, unit?, **evidence (required)**. Leave empty until tests exist.
- `applications[]`, `faqs[]` {q, a}, `seoTitle` (max 60), `seoDescription` (max 160), `draft`.

To add a product: copy an existing file in `src/content/products/`, keep the same fields, add a drawing or render, run `npm run build`, then the compliance lint.

## 5a. Changing the product lineup

Rules for real product pages (owner, 15 Dec 2026):

- A product page shows an example of a kind of part, not an article we stock: one page per kind, no separate pages for variants, with the line "Shown as an example — we fabricate similar parts to your drawing".
- Choose products only from the candidate list in [docs/background.md](docs/background.md) section 3: first batch, then second batch in the order inquiries suggest. The small parts there go with the structures and get no page of their own. "Watching" needs the lawyer's check and written consent first.
- Keep to the exclusions and design limits in red line 2. Rooftop equipment supports are never called platforms. No support product is described as "seismic".
- Show them with 3D renderings captioned "3D rendering" (or photos of our own samples, registered in `compliance/photos.json`).
- Every size, specification and tolerance must be confirmed by the factory first, and every figure with a unit must be listed in `compliance/evidence.json` (red line 4).

The part types on /what-we-make/ live in `partTypes` in `src/data/site.ts`; the inquiry form offers the same list plus "Other / my own drawing". The framework, inquiry flow and compliance checks don't depend on the products. To change the lineup:

1. Delete or replace the files in `src/content/categories/` and `src/content/products/`. Start new ones from `docs/templates/`. A product with `draft: true` gets no page; a category gets a page only when it has a published product.
2. Put renders or photos in `public/images/products/<product-id>/` (WebP or JPEG, 800 and 1600 px wide). Drawings go in `public/drawings/`. Decide the product URLs then: `public/_redirects` and `redirects` in `astro.config.mjs` send the old `/products/` URLs to /what-we-make/.
3. Update `home` in `src/data/site.ts`: headline, lede, description, `heroPhoto` and the band words.
4. Run the build, the compliance lint and the link check. Nothing else in `src/` should need to change.

## 5b. Design system

- Colours in `src/styles/global.css` (`:root`): the `zinc` palette, chosen by the owner on 14 Dec 2026: a light blue-grey ground, one deep tone for dark sections, one muted accent and a band colour. No bright or saturated colours (owner's request). The other two palettes (`stone`, `concrete`) and the preview switcher were removed on 14 Dec 2026.
- Components use semantic variables (`--fg`, `--fg-2`, `--rule`, `--link`, `--btn-*`). Add `class="on-deep"` to a section to switch it to the dark tone.
- Type: Archivo only. Display sizes use the condensed end of the width axis (68–76%), the wordmark the wide end (125%). Sentence case; no all-caps labels.
- Motion: one load movement (hero lines settle from wide to condensed), the scrolling band (with a pause control, remembered per visitor), the statement lighting up word by word, the process story. All of it stops under `prefers-reduced-motion`. Don't add fade-ins to every section.
- Photos get one shared grade (`.photo` in global.css: lower saturation, soft-light tint from the palette). Product pictures sit in plain white frames (`.frame`).
- Preview-only markup, styles and attributes (`PUBLIC_PREVIEW=true`) stay out of production builds: preview styles live in `src/styles/preview.css`, which `Base.astro` inlines in preview builds only; preview text is rendered only behind `site.preview`. In the preview the inquiry form is a demo with no action and a disabled send button.

## 5c. Photos

- Owner originals go in `photos-original/` (ignored by git: some show other customers' goods). Crops live in `tools/photos.config.json`; run `python3 tools/photos.py` to export WebP at two widths. Boxes are measured on a picture with a long side of `boxBasis` (2576 px) and scaled to each original, so full-size iPhone originals (4032 px) and .HEIC files (needs `pillow-heif`) work as they are. `--check` matches files and checks boxes without writing; `--out DIR` exports elsewhere to compare before overwriting.
- Register every exported file in `compliance/photos.json` and reference it from `photos` in `src/data/site.ts`.
- Prefer close-ups (cut edges, threads, welds, galvanized surfaces, hands measuring): they look professional and don't show the size of the workshop. `steps[].shot` holds the shot list; the preview shows it where a photo is missing.
- Used now: laser tube cutter, plate shear, press brake, tube bender, welding robot, spot welder; added 14 Dec 2026: laser nozzle cutting one hole (Cutting step), welding wire spool (Welding step), the laser tube cutter's loading rack (factory page). The empty container photo was added and then removed on 14 Dec 2026 (owner's decision); Checks and packing has no photo again. Not used: wide workshop shots and yard shots (galvanized panels, posts with base plates, red barriers, mesh panels and frames are visible), die shelves (customer tooling); also IMG_8110, 8112, 8113 (tube on the machine), 500_2 and 8114 (printed text, too close to the photos in use).
- Checks for every photo (standard set by the owner on 14 Dec 2026):
  - must not show: people; vehicle plates; container numbers; our factory's name (name signs, nameplates, logos); phone numbers; readable screen content; customer labels, shipping marks or customer brands; finished or part-made goods; customer tooling or fixtures; anything near the red-zone list;
  - **allowed: equipment makers' brands, model numbers and trademarks on our machines** (for example the maker's logo on the plate shear or the controller maker's name on the spot welder). Don't paint these out;
  - files: no EXIF or location data; sRGB WebP at two widths.
- Remove what must not show by cropping first; paint out only what cropping can't reach, with `clean` boxes in `tools/photos.config.json` (modes in `tools/photos.py`). The 7 photos added before 14 Dec 2026 were re-checked against this standard on 14 Dec 2026 and kept as they are. The number printed on the spot welder's controller can't be read at the published size; the owner confirmed on 14 Dec 2026 that it stays untouched.

## 6. Inquiry API contract

`POST /api/inquiry`, implemented in `worker/` (Codex).

Request: `multipart/form-data`, with and without JavaScript. Codex writes the full contract in `docs/api-inquiry.md`; where the two differ, that file wins. Up to 5 files as `files`, 20 MB each and 50 MB in total. With JavaScript the form asks for JSON (`Accept: application/json`).

The site promises that files are deleted 90 days after the inquiry unless the two companies go on to work together, and that they are never shared (`drawingPrivacy` in `src/data/site.ts`). The storage must do this before the form goes live, and copies in email attachments count too.

| Field | Type | Rule |
|---|---|---|
| name | string | required, 1 to 100 chars after trim |
| email | string | required, valid address, max 254 |
| company | string | optional, max 150 |
| country | string | optional, max 80 |
| phone | string | optional, max 40 |
| products | string[] | optional, max 20 items, each `^[a-z0-9-]{1,64}$`: part type ids from `partTypes` in `src/data/site.ts`, or `other`. The form sends one value (a select); a form post sends it as a single field, and as an empty one (`products=`) when nothing is chosen: treat that as no value, not as an error |
| quantity | string | optional, max 200 |
| message | string | required, 10 to 5000 chars |
| files | file[] | optional, max 5: .pdf .dxf .step .stp .dwg .png .jpg .jpeg. Without JavaScript and with nothing chosen, browsers send one empty file with no name: treat it as no file. Put errors for files under `fields.files` |
| consent | "true" | required by the browser form; if sent to the API it must be "true" |
| configs | string | optional, up to 8192 bytes; reserved for the configurator |
| website | string | honeypot; must be empty |
| cf-turnstile-response | string | required when TURNSTILE_SECRET_KEY is set |

Responses:

- 200 `{ "ok": true, "id": "<uuid>" }` for JSON. For a form post whose `Accept` includes `text/html`: 303 to `/thank-you/`.
- Honeypot filled: answer exactly like success, but store and send nothing.
- Errors include `{ "ok": false, "errors": [{ "field": "...", "message": "..." }] }`. HTTP 400 also supplies `error` (validation or turnstile) and `fields` for the current form. HTML POST errors redirect with 303 to `/contact/?error=<code>`.
- 405 for other methods (with `Allow: POST`), 413 over the size limits, 415 other content types.
- 429 after 5 accepted inquiries from the same IP hash in 60 minutes.
- 500 when validation services or storage are unavailable and submission cannot be completed.

Behaviour: reserve a D1 rate-limit slot, write private R2 objects, insert in D1 and notify. If email fails, keep the row with `status = 'pending'` and return 200. If the insert fails but Graph accepts the email, return 200 and log the error.

Bindings: `DB` (D1), `FILES` (private R2), `ASSETS` (static assets). See [the deployment checklist](docs/api-inquiry.md) for Wrangler secrets, Graph, the mandatory 90-day R2 lifecycle rule and the daily cleanup.

## 7. Who does what

- **Claude (architect, frontend lead):** information architecture, data contract, API contract, page design and frontend code, English product copy, compliance rules, architecture review of backend changes.
- **Codex (backend, tests, review):** the Worker and D1 schema, Turnstile and email, compliance lint and link check scripts, CI, deploy config, tests, and strict review of frontend diffs.
- Every change from one goes to the other for review before merge: logic holes, edge cases, race conditions, null risks.

## 8. Before launch (owner)

- Buy the domain, add it to Cloudflare, set `SITE_URL`.
- Create the sales mailbox on the domain, then fill `email` in `src/data/site.ts`; add WhatsApp and the factory address when ready.
- Create a Turnstile widget; set `PUBLIC_TURNSTILE_SITE_KEY` (build) and `TURNSTILE_SECRET_KEY` (Worker secret).
- Confirm with the factory, then correct the copy if needed:
  - the one-line descriptions of the six part types (`partTypes` in `src/data/site.ts`);
  - every size, specification and tolerance, before any real product page goes online (section 5a).
- ~~Confirm the process claims and documents~~ Done 15 Dec 2026: the confirmed wording is in `commitments` in `src/data/site.ts` and in `compliance/evidence.json`. The note on cleaning or re-tapping threads is a general process note: use it word for word and never attach it to a particular product.
- ~~Pick the palette~~ Done 14 Dec 2026: `zinc` (blue-grey), the only palette in `src/styles/global.css`.
- ~~Fill `figures`~~ Done 15 Dec 2026: 10 processes, 30 machines and handling equipment, 3,000 m², 30 export countries (owner's confirmation). Keep the supporting papers, shipping documents above all, in case a buyer or a regulator asks.
- Confirm the machine list: plate shear, tube bender and spot welder were added from the photos. Confirm "Laser tube cutter" and "Hydraulic tube bender" are the right names.
- Shoot close-ups for the steps without photos (punching, thread rolling, galvanizing, checks and packing, drawing review). The preview shows what to shoot.
- Have the privacy policy reviewed and set its date.
- Have a lawyer confirm the product scope against the supply agreement before adding any category near the red-zone list.

## 9. Definition of done for any change

- `npm run build` and `npm run check` pass with 0 errors.
- Compliance lint passes: 0 forbidden matches, 0 unbacked claims, captions correct.
- No broken internal links.
- Mobile Lighthouse: performance ≥ 90, accessibility ≥ 95, SEO ≥ 95.
- The change has been reviewed by the other agent.

## 10. Commands

```
npm install
npm run dev                      # local site at http://localhost:4321
PUBLIC_PREVIEW=true npm run build
npm run check                    # Astro and TypeScript diagnostics
python3 tools/drawings.py         # regenerate illustrations
```

Codex adds: `npm run lint:compliance`, `npm run check:links`, `npm test` (Worker), `npm run deploy`.

## 11. Status and next steps (updated 15 Dec 2026)

Done in v2 (built in a Claude chat, continued in Claude Code):

- New look: light zinc ground, slate dark sections, muted band.
- Home: type-led hero with the laser tube cutter photo, scrolling band, statement that lights up on scroll, figures, the six part types as a list, process story (8 steps, sticky picture), order steps, closing call to action, footer with a large wordmark.
- What we make (/what-we-make/): six kinds of welded structures with illustrations, FAQ, quote links that preselect the type in the inquiry form.
- Inquiry page (15 Dec 2026): drawing upload with drop area, checks and local previews for STEP (3D), DXF, PDF and pictures. The Worker side is open (Codex).
- Factory page: machine photos grid, process table, working-from-drawing, inspection points, documents and samples, made to order.
- Header: What we make dropdown (hover opens, click pins, keyboard), full-screen menu on phones with focus kept inside, hides on scroll down except while it has keyboard focus.
- Codex review of v2 (docs/review/v2-review.md): groups 1, 2, 4 and 5 handled on 15 Dec 2026, apart from the fallback font metrics (group 5). Group 3 (checks in `tools/photos.py`) is handled by Codex in `47ae2f9`. The welding robot photo stays as it is for now (owner).
- Checks run: `astro check` 0 errors; preview and production builds; compliance self-check 0 hits; menu, dropdown, motion pause and reduced motion tested in Chromium at 1440 and 390 px.

Next, for Claude Code (frontend):

1. Palette locked to `zinc` (14 Dec 2026); the switcher and the other two palettes are gone.
2. No product pages yet. Next: one page per kind for the first batch in docs/background.md, following section 5a.
3. Open from the review: fallback font metrics (group 5).
4. Language versions (the friend's site has nine) are not started. Plan routes and content structure before building.
5. After each change, send the diff to Codex for review (docs/codex-tasks.md, Task 3).

Next, for Codex: Tasks 1 to 3 in docs/codex-tasks.md.
