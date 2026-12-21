# AGENTS.md: JINCHEN website

Read this file before changing anything in the repository. It is the only place where rules live, for any AI tool and for people working on the site. `CLAUDE.md`, `GEMINI.md` and `.cursor/rules/project.mdc` only point here: change rules in this file, never in those.

> 给老板的一句话：网站按你 2026-12-15 定的 6 类焊接结构件展示，每类都只是同类示例，按图定做。不管以后卖什么，下面的"红线"来自已签的供货协议，任何工具、任何人改网站都必须遵守。

## 0. 接手须知（每个代理开工前必读）

1. **开工顺序**：读 AGENTS.md → [docs/handoff.md](docs/handoff.md) → [docs/background.md](docs/background.md) → 最近 10 条提交（`git log -10`）。
2. **先自检，再动手**：按"问题 + 回答"的格式，先用自己的话逐条回答 docs/handoff.md 里的"接手自检"，再自己和标准答案逐条比对，在开头写一行"自检：通过"或"自检：不通过，已重读 X 节"。不通过就重读相关文档再答，直到通过才能开工；通过之前只读不改。自检由代理自己核对，不需要业主确认。
3. **角色只有三种**：业主、开发方、审查方。角色不绑定任何工具，谁接手谁就担任业主指定的那个角色。不清楚自己是哪一方，先问业主。同一个代理不得审查自己写的代码。分工见第 7 节。
4. **每轮结束**：先更新 docs/handoff.md（进度、待确认事项、决策记录），再提交。
5. **必须停下来问业主**（自检通过也不例外）：凡是涉及合同、客户、对外承诺的事，不得自行判断。包括新增产品品类、改动承诺类文案（时限、免费、保密、检验、单证等）、新增数字、提到任何客户。
6. **推送**：先 `git pull --rebase`，有冲突就停下来报告，不要强推。两个代理可能同时在同一个文件夹里工作：只提交自己改的文件，不碰对方没提交的改动。
7. **磁盘**：业主电脑的 C 盘快满了。缓存、临时文件、测试输出一律放在项目里的 `.cache/`（git 已忽略），不要放系统临时目录。未经业主同意，不要安装软件。
8. **语言**：业主看中文，用中文回复，说人话，少用术语；网站文案用英文（写作规范见 5e）。
9. 业主的要求如果和第 2 节的红线冲突，先停下来说明，不要照做。

## 1. What this site is

- Company: Nanjing JINCHEN Import & Export Co., Ltd. (brand shown as JINCHEN) quotes, signs the contract, invoices and exports; our factory, under the same ownership and in the same city (Nanjing), makes the parts. The seller on every quote, contract, invoice and export document is Nanjing JINCHEN Import & Export Co., Ltd.
- **One voice on every page (owner, 20 Dec 2026):** "we" is JINCHEN; the factory is "our factory". Write "made to your drawing in our factory in Nanjing"; don't keep calling JINCHEN a "trading company", and never write "our own factory", "JINCHEN's factory", "JINCHEN manufactures" or anything else that makes JINCHEN read as the factory, also in meta descriptions and JSON-LD. The relationship is told once, under "Who you deal with" on the home page (`home.statement`, with "same ownership", no legal name in the large type). The legal name appears only in the small line under it (`home.statementNote`), in the seller FAQ (`sellerFaq`, on /how-we-work/), in `sellerNote` (inquiry page and sent page), in the footer and in the JSON-LD. The factory's name never appears. What JINCHEN does for the buyer is the `services` list (all eight on /how-we-work/; the home page shows `servicesShort`, four lines; registered wording, no inspection agency or forwarder named).
- Audience: overseas buyers of construction hardware: distributors, contractors' purchasing teams, solar and fencing installers.
- Job of the site: show that we can make the product to the buyer's drawing, and turn visits into quote requests.
- Product lines (owner, 15 Dec 2026): medium and large welded steel structures made to the buyer's drawing. /what-we-make/ shows six kinds as examples (solar ground-mount structures; pipe supports and pipe racks; rooftop equipment supports; anchor bolt cages and foundation templates; column base plates and embedded plates; custom welded fabrications), with pictures and no sizes; five of them are shown with 3D renderings, custom welded fabrications with an illustration. Later batches and the exclusions: [docs/background.md](docs/background.md) section 3. The 8 old example products (formwork accessories, ground screws) were never made by us and are offline: they stay in `src/content/products/` as `draft: true`, and their old URLs redirect to /what-we-make/.
- Status: v2 preview, not online yet. Where work stands, what is next and the launch checklist: [docs/handoff.md](docs/handoff.md).
- Background (the friend's site we took structure from, the owner's requirements, candidate product lines, machines): [docs/background.md](docs/background.md).

## 2. Red lines (do not cross)

These come from a signed supply agreement with an existing OEM customer and from advertising law. A build that breaks them must not ship. `compliance/rules.json` enforces most of them automatically; the rest need judgment.

1. **Never name, show or hint at the existing OEM customer.** No names, logos, photos, renders, drawings, specifications or "we supply a well-known brand" style references. The customer's names and the original list of the group's product lines are not in this repository: the owner keeps them, and no agent may write them here, in commits, file names, comments or documents. The lint reads the names from the `COMPLIANCE_PRIVATE_TERMS` secret. Keep this repository private anyway. This rule also covers factory photos and videos: no goods made for that customer may be visible.
2. **Stay out of the customer's product lines, for the whole customer group.** The existing customer counts as one group: head office, every branch and foreign company, every division (supply agreement, clause 12.6). Whatever a part looks like, if it belongs to one of these lines, or is a part or accessory for one, we don't make, show or mention it:
   - ladders; scaffolding of every kind, its parts and accessories; work and lifting platforms; stairs; access ramps, walkways and access bridges;
   - edge protection, enclosures and guardrail systems, including clamps to beam edges; construction hoists; aircraft boarding and maintenance stands; maintenance access structures for defense and mining; order pickers; floor and surface protection; shrink-wrap products;
   - the earlier red zone: temporary fencing, hoarding, crowd control and road barriers, steel props, gratings.

   **Design limits:** no couplers, bases or adjustable U-heads that fit 48.3 mm scaffold tube; no beam-edge clamps that carry a guardrail; no product that people can stand or walk on. Anything on the "Watching" list in docs/background.md needs a lawyer's check of clause 12.6 and the owner's written consent first; the agreement also asks for one month's notice before marketing similar or competing products.
3. **Never use the customer's material.** Their drawings, specifications, samples, tooling and fixture designs, and anything developed while making their goods, stay out of this repository and out of product content. Every new product is our own design (clauses 11.2 and 12.5).
4. **No claim without evidence.** Certifications, standards compliance, load ratings, coating thickness, stock levels, sales figures, superlatives ("leading", "No.1"), years in business and customer counts are only allowed when `compliance/evidence.json` lists a document we hold or the owner's dated confirmation (`basis: owner-confirmation`; the home page figures and the commitments on inspections, zinc thickness, threads, samples, photos and videos, packing, documents, the 48-hour reply and the handling of drawings were confirmed on 15 Dec 2026). Use the registered wording without extending it. Until then, write what we do ("we can test samples"), not what a test would show. Sizes, weights and areas with a unit (mm, kg, m² and so on) count as claims too: none may appear on a public page or in JSON-LD unless `compliance/evidence.json` lists that value (`dimensions` in `compliance/rules.json`).
5. **Label every image honestly.** Renders are captioned "3D rendering — example design", are our own design and are listed in `compliance/renders.json` (section 5d). Drawings and illustrations are captioned "Illustration, not to scale". Photos must be of our own products or factory and listed in `compliance/photos.json`. The `ProductImage` and `Photo` components write these captions; don't bypass them.
6. **Check design patents before copying any other company's product appearance**, in China and in the target markets. Prefer generic, standard shapes and our own design details.
7. **Photos show our own factory and machines only**, plus the view from our office window beside "Who you deal with" (owner, 20 Dec 2026; captioned so it never suggests the building is ours). Crop out goods made for other customers (galvanized panels, posts with base plates, barriers, mesh panels, frames), die and fixture shelves (customer tooling belongs to the customer) and people. Crop out or paint out our factory's name (name signs, nameplates, logos), phone numbers, readable screen content, customer labels, shipping marks and customer brands, vehicle plates and container numbers. **Equipment makers' brands, model numbers and trademarks on our machines may stay** (owner's decision, 14 Dec 2026). No photos of loaded stillages (owner, 15 Dec 2026). Strip location data. See section 5c.
8. **Borrow style, not content.** The site takes its structure from award-winning industrial sites and a friend's site (wenzhouroller.com). Never copy their text, images, code or brand colors (black, red, white).

## 3. Stack and hosting

- Astro 7, static output, TypeScript strict. No UI framework; small vanilla scripts per component (header menu, motion band, statement, inquiry form). No 3D decoration, no video, no stock photos, no scripts from other servers (owner's decision). The 3D preview of STEP files (added 15 Dec 2026) was removed on 19 Dec 2026: the site stays on the Workers Free plan, and 3D models go to the sales address by email.
- Drawing uploads on the inquiry page (`src/components/FileField.astro`, `src/scripts/upload/`): previews are made in the visitor's browser and nothing is sent before the form is. DXF uses `dxf-parser`, loaded only when a DXF file is picked, so other pages carry none of it; PDF and images use the browser itself; DWG is accepted without a preview. Limits live in `rules.ts` (5 files, 5 MB in total, no 3D models; owner, 19 Dec 2026) and must match the Worker. Licenses: `public/licenses/`.
- Never add 'unsafe-eval' to the content security policy in `public/_headers`.
- Fonts: Archivo variable, self-hosted in `public/fonts/` (SIL OFL, license file included). No third-party font or analytics requests.
- Hosting: Cloudflare Workers with static assets. `dist/` is served as assets; a Worker handles `/api/*`.
- Production deployment must build with `npm run build`. Never invoke `astro build` directly. That bypasses the production checks in `scripts/check-env.mjs`.
- Security and cache headers: `public/_headers`.
- Pictures on /what-we-make/: 3D renderings for five kinds (approved by the owner 18 Dec 2026), the illustration from `tools/drawings.py` for custom welded fabrications. `tools/drawings.py` still generates all six `public/drawings/types/*.svg`. Factory photos: `tools/photos.py` (section 5c). 3D renderings: `renders/build.py` (section 5d).

## 4. Directory map

```
src/
  content.config.ts      data contract for categories and products (developer owns)
  content/categories/    one Markdown file per category
  content/products/      one Markdown file per product
  data/site.ts           company facts, part types, figures, commitments, processes; null = hidden
  layouts/Base.astro     <head>, SEO, JSON-LD Organization, preview banner
  components/            Header, Footer, Band (scrolling words), LineList (part types on the home page,
                         with picture thumbnails), OrderIcon (line icons for "How an order works"),
                         ProcessTable, Photo, ProductImage, SizeTable, InquiryForm,
                         ...
  pages/                 routes; what-we-make.astro lists the part types; how-we-work.astro holds the
                         services, order steps, quality checkpoints and every FAQ; products/[category]/[slug].astro
                         is the product page template (no pages while every product is a draft)
public/                  fonts, drawings/types, images/factory (photos), images/renders (3D renderings),
                         favicon (made from brand/), _headers, _redirects
compliance/              rules.json, evidence.json, photos.json, renders.json, brand.json
brand/                   company logo: designer's source (.ai), the SVGs the site uses, build scripts (see 5f)
docs/handoff.md          where work stands: read first, update at the end of every round
docs/tasks/              ready-made instructions for common tasks
docs/secrets-checklist.md  which keys and accounts are needed, and who keeps them (no values)
renders/                 Blender scripts for the 3D renderings
tools/drawings.py        illustration generator
tools/photos.py          photo crop and export (config: tools/photos.config.json)
worker/                  Cloudflare Worker for /api/inquiry (reviewer builds it)
scripts/                 build checks; later the compliance lint and link check (reviewer builds them)
.cache/                  caches, temporary files and test output (ignored by git)
```

## 5. Data contract (products)

Defined in `src/content.config.ts`. Summary:

- `title`, `category` (reference), `order`, `summary` (max 220 chars), `status`: made-to-order or in-production.
- `images[]`: `src` (under /public), `alt` (min 8 chars), `kind` render, drawing or photo, `width`, `height`.
- `facts[]`: 2 to 7 label/value pairs shown in the title block.
- `sizeTable`: `columns[]` {key, label, unit?}, `rows[]`, `note?`.
- `ratings[]`: label, value, unit?, **evidence (required)**. Leave empty until tests exist.
- `applications[]`, `faqs[]` {q, a}, `seoTitle` (max 60), `seoDescription` (max 160), `draft`.

To add a product, follow [docs/tasks/new-product-page.md](docs/tasks/new-product-page.md).

## 5a. Changing the product lineup

Rules for real product pages (owner, 15 Dec 2026):

- A product page shows an example of a kind of part, not an article we stock: one page per kind, no separate pages for variants, with the line "Shown as an example — we fabricate similar parts to your drawing".
- Choose products only from the candidate list in [docs/background.md](docs/background.md) section 3: first batch, then second batch in the order inquiries suggest. The small parts there go with the structures and get no page of their own. "Watching" needs the lawyer's check and written consent first.
- Keep to the exclusions and design limits in red line 2. Rooftop equipment supports are never called platforms. No support product is described as "seismic".
- Show them with 3D renderings captioned "3D rendering — example design" (or photos of our own samples, registered in `compliance/photos.json`).
- Every size, specification and tolerance must be confirmed by the factory first, and every figure with a unit must be listed in `compliance/evidence.json` (red line 4).

The part types on /what-we-make/ live in `partTypes` in `src/data/site.ts`; the inquiry form offers the same list plus "Other / my own drawing". The framework, inquiry flow and compliance checks don't depend on the products. To change the lineup:

1. Delete or replace the files in `src/content/categories/` and `src/content/products/`. Start new ones from `docs/templates/`. A product with `draft: true` gets no page; a category gets a page only when it has a published product.
2. Renders come from `renders/build.py` and land in `public/images/renders/` (section 5d). Photos go in `public/images/products/<product-id>/` (WebP, 800 and 1600 px wide). Drawings go in `public/drawings/`. Decide the product URLs then: `public/_redirects` and `redirects` in `astro.config.mjs` send the old `/products/` URLs to /what-we-make/.
3. Update `home` in `src/data/site.ts`: headline, lede, description, `heroPhoto` and the band words.
4. Run the build, the compliance lint and the link check. Nothing else in `src/` should need to change.

## 5b. Design system

- Colors in `src/styles/global.css` (`:root`): the `zinc` palette, chosen by the owner on 14 Dec 2026: a light blue-gray ground, one deep tone for dark sections and a band color. Buttons, links and focus rings use the logo blue (section 5f, owner, 19 Dec 2026). The dark tones stay blue-gray but lean toward the logo blue: `--band` and `--tint` at hue about 224° (HSL), `--deep`, `--deep-2` and `--deep-line` at about 214°, the text colors `--ink` and `--ink-2` (and the unlit words of the home statement) at about 215°, each with the same perceived lightness and chroma (OKLCH) as before (owner, 19 Dec 2026). No other bright or saturated colors (owner's request). The other two palettes (`stone`, `concrete`) and the preview switcher were removed on 14 Dec 2026.
- Components use semantic variables (`--fg`, `--fg-2`, `--rule`, `--link`, `--btn-*`). Add `class="on-deep"` to a section to switch it to the dark tone.
- Type: Archivo only. Display sizes use the condensed end of the width axis (68–76%). Sentence case; no all-caps labels. The name in the header and footer is the logo (section 5f), never typed text.
- Motion: one load movement (hero lines settle from wide to condensed), the scrolling band (with a pause control, remembered per visitor), the statement lighting up word by word. The home process story was removed on 19 Dec 2026. All of it stops under `prefers-reduced-motion`. Don't add fade-ins to every section.
- Photos get one shared grade (`.photo` in global.css: lower saturation, soft-light tint from the palette). Product pictures sit in plain white frames (`.frame`).
- Home page order (owner, 20 Dec 2026: kept short, details live on /how-we-work/): hero (the hall with the crane), band, "What we make" with a thumbnail per part type, "Who you deal with" (the statement, the view from our office beside it and under it on phones, then `servicesShort` with ticks and a "How we work" link), "Our factory" (the four figures, two 16:9 photos and a "See the factory" text link; no factory photo block), "How an order works" (`homeOrderSteps`, 5 steps with line icons from `OrderIcon.astro`, no photos), three FAQ (`homeFaqs`: samples, lead time, minimum order) with a "More questions" link, and the closing CTA "Send your drawing for a quote" with the sales address. /how-we-work/ (in the header, the mobile menu, the footer and the sitemap) has "What JINCHEN handles" (`services`, 8), "How an order works" (`orderSteps`, 7), "Quality checkpoints" (the 5 points, the documents, the zinc note) and every FAQ (`faqs`, ending with `sellerFaq`; FAQPage JSON-LD). /what-we-make/ links to it instead of repeating the FAQ. Shared pieces: `ServiceList.astro`, `OrderSteps.astro`, `FaqList.astro`. Every text there is registered wording from `compliance/evidence.json`. Real photos (`.photo`, `data-kind="photo"`) and renderings or drawings (`.frame` with the required caption) never share a frame. The FAQ figures (sample time, lead time, no minimum order) were confirmed by the owner on 20 Dec 2026; never compare them with other suppliers.
- Preview-only markup, styles and attributes (`PUBLIC_PREVIEW=true`) stay out of production builds: preview styles live in `src/styles/preview.css`, which `Base.astro` inlines in preview builds only; preview text is rendered only behind `site.preview`. In the preview the inquiry form is a demo with no action and a disabled send button.

## 5c. Photos

- Owner originals go in `photos-original/` (ignored by git: some show other customers' goods). Only the retouching script `photos-original/retouch.py` is tracked (owner, 20 Dec 2026); keep customer, brand and factory names out of it. Crops live in `tools/photos.config.json`; run `python3 tools/photos.py` to export WebP at two widths. Boxes are measured on a picture with a long side of `boxBasis` (2576 px) and scaled to each original, so full-size iPhone originals (4032 px) and .HEIC files (needs `pillow-heif`) work as they are. `--check` matches files and checks boxes without writing; `--out DIR` exports elsewhere to compare before overwriting.
- Register every exported file in `compliance/photos.json` and reference it from `photos` in `src/data/site.ts`.
- **Machine photos show the whole machine first; things that must not show are painted out by retouching where possible** (owner, 20 Dec 2026; replaces "keep the existing framing" of 19 Dec 2026). Every machine stands whole in its frame, not cut at any side, with a little room round it; photos of the building keep the whole roof trusses, the crane and the depth of the floor. Paint out what must not show (list below) by copying the background round it, so that no trace shows when checked at 2× and 3×; never blur or cover it. Only where retouching can't be made to look natural, move the nearest edge in, and tell the owner which photo and why. Photos keep their own proportions (no common ratio forced on the cards), and are exported at the original's own resolution at most, never enlarged. Prefer close-ups (cut edges, threads, welds, galvanized surfaces, hands measuring) for new photos.
- **No original appears on both the home page and the factory page** (owner, 19 Dec 2026), with one exception: the welding robot card uses the owner's AI-retouched copy of IMG_0026 while the home page keeps `welding-robot-arc` (IMG_0026 itself) (owner, 20 Dec 2026). Home: hero `factory-yard-crane` (IMG_0035, lifts painted out); beside "Who you deal with" `office-window-view` (IMG_9228, the view from the office window, caption "View from our office in Nanjing": never suggest the building or the skyline is ours; a ceiling light strip and other reflections in the glass painted out; other companies' signs on far buildings and the building-site boards stay as they are); beside the figures under "Our factory" `laser-tube-cutter-plate` (IMG_6947, 16:9, framed like the old portrait: cutting head, square tube, support plate with the slotted hole; the screen is out of frame) and `welding-robot-arc` (IMG_0026). **No masking** (owner, 20 Dec 2026): don't blur or cover anything to make a photo usable; crop it out, or pick another photo. Painting out reflections and things in the way (the lifts in IMG_0035) is allowed. Factory (owner, 20 Dec 2026): the head is the title and text only, full width; under it `factory-building` (IMG_0034, 1:1, whole roof, crane and floor; scooters, lifts and clutter by the column painted out; the racks at its lower left hold plain cut steel tube, our raw material: the owner confirmed on 20 Dec 2026 that they are not loaded stillages, so the photo stays as it is and is not reshot) and `workshop-roof-trusses` (IMG_0033, from the top of the picture; its right edge stays left of the blue shelf and two galvanized frames) side by side at the same height, no empty space (the wide plate shear and press brake photo was dropped on 20 Dec 2026: it repeated the two machine cards); machine cards, each photo at its own proportions, in rows where the photos are the same height and fill the width (`rowLengths` in `src/pages/factory.astro`; one column up to 860 px wide, so the narrowest card always fits its title, also with text at 125%), `rowLengths = [3, 2, 3]`: the laser tube cutter (`laser-tube-cutter-side`, the right part of IMG_7536, 4:3, no screen in frame), loading rack and plate shear; the tube bender and the press brake; the welding robot, spot welder and manual MIG welder. **AI-retouched photos** (owner, 20 Dec 2026): the plate shear, press brake, welding robot, spot welder and manual MIG welder use the owner's copies retouched with Gemini (`shear-press-brake-gemini.jpg`, split into the two machines, `welding-robot-gemini.jpg`, `spot-welder-gemini.jpg`, `manual-mig-welder-gemini.jpg` in `photos-original/`); they replace the real photos used before (IMG_0032, IMG_0030 and the straightened MIG photo; the plate shear's wall patch went with them). Each is registered with `source` "AI-retouched by Gemini, owner-provided 2026-12-20". AI lettering is handled only where it is plainly garbled at normal size or in the enlarged view (the spot welder's controller, the robot's power source panel and gas cylinder); small labels and far lettering stay; makers' real names (ZWM, 中压重工, 未来之星) stay. What must not show is still painted out or cropped out (people, sacks, cartons, oil drums, QR labels, factory names such as the yellow cabinet beside the robot). Captions are the machine names only, with no note on the retouching (owner). Registered but not shown: the laser portrait and the old 4:3 laser card (IMG_6947), the laser nozzle (IMG_7534) and the welding wire. Before reusing a photo, check which original it comes from in `tools/photos.config.json` and where both pages use it.
- Retouching that `tools/photos.py` can't do (clone a background over an object or a reflection) is done on a copy of the original: `photos-original/retouch.py` writes `IMG_0035-retouched.png`, `IMG_9228-retouched.png`, `IMG_0031-retouched.png` (tube bender), `IMG_0034-retouched.png` (factory building), `shear-press-brake-gemini-retouched.png` (plate shear and press brake), `spot-welder-gemini-retouched.png` and `manual-mig-welder-gemini-retouched.png` next to the originals (`python photos-original/retouch.py <job>`) (the copies are ignored by git, the script is not), and the config points at the copy. Every retouched area is listed in the photo's `crop` note in `compliance/photos.json`. Check retouching at 2× and 3× before publishing.
- Used now: laser tube cutter, plate shear, press brake, tube bender, welding robot, spot welder; added 14 Dec 2026: laser nozzle cutting one hole (Cutting step), welding wire spool (Welding step), the laser tube cutter's loading rack (factory page). The empty container photo was added and then removed on 14 Dec 2026 (owner's decision); Checks and packing has no photo again. Not used: wide workshop shots and yard shots (galvanized panels, posts with base plates, red barriers, mesh panels and frames are visible), die shelves (customer tooling); also IMG_8110, 8112, 8113 (tube on the machine), 500_2 and 8114 (printed text, too close to the photos in use); added 19 Dec 2026 and not used: laser-cutting-sparks.png (a blurred video frame of the scene in IMG_7534, which is sharper), galvanized-tubes-wrapped.jpg (finished goods). Things found round the machines that every crop keeps out (checked 19 Dec 2026): the factory name on the yellow cabinet beside the welding robot; the machine screen of the laser tube cutter (a person is reflected in it); cut-off square tube rings on the floor under the laser (they may be parts); a rack of punched parts and a mesh storage cage beside the plate shear, and a punched perforated strip on the wall behind it (all painted out since 20 Dec 2026, so the shear shows whole); mesh panels at the edges of the robot and bender photos (painted out in the bender photo); a woven sack with printed labels behind the spot welder (painted out); a step ladder behind the MIG welder's wire feeder (painted out, red line 2) and the person at its left (outside the crop); a small open white carton on the plate shear's table (painted out). In the AI copies the punched strip and the mesh panel by the shear's right cylinder were painted out again (20 Dec 2026).
- Checks for every photo (standard set by the owner on 14 Dec 2026):
  - must not show: people; vehicle plates; container numbers; our factory's name (name signs, nameplates, logos); phone numbers; readable screen content; customer labels, shipping marks or customer brands; finished or part-made goods; customer tooling or fixtures; anything near the red-zone list;
  - **allowed: equipment makers' brands, model numbers and trademarks on our machines** (for example the maker's logo on the plate shear, the controller maker's name on the spot welder, 未来之星 on the MIG welder, JIN SHI on the robot controller, TDIM and BOCHU on the laser tube cutter, 三韵重工 on the overhead crane; owner, 19 Dec 2026). Don't paint these out;
  - files: no EXIF or location data; sRGB WebP at two widths.
- Remove what must not show by painting it out first (`photos-original/retouch.py`, or `clean` boxes in `tools/photos.config.json`, modes in `tools/photos.py`); crop it out only where painting out can't be made natural, so machines stay whole (owner, 20 Dec 2026). The 7 photos added before 14 Dec 2026 were re-checked against this standard on 14 Dec 2026 and kept as they are. The number printed on the spot welder's controller can't be read at the published size; the owner confirmed on 14 Dec 2026 that it stays untouched.

## 5d. 3D renderings

- `python renders/build.py` models and renders every product in Blender 5 and writes `public/images/renders/<id>-1600.webp` and `-800.webp` plus `compliance/renders.json`. `--draft <id>` gives a quick look in `.cache/renders/`. Numbers and camera angles are in `renders/products.py`, shapes and light in `renders/scene.py`. Never edit an exported picture or the register by hand: change the script and run it again.
- Look: hot-dip galvanized steel as dull mid-gray metal, with spangle that is stronger in some places than others, a few drain runs, uneven roughness and a thin highlight on 1–2 mm edge chamfers; never white or bright silver (in daylight the zinc is taken down per scene, `zinc` in `products.py`). Every welded joint gets a fillet weld with ripples; bolts have threads and chamfered tips, nuts are chamfered hexagons with their own washers. No people, brands or text in the picture.
- Place (owner, 18 Dec 2026; replaces the light gray studio ground): every product stands in a real, clean, working place, never a derelict one. Solar ground mounts on an overcast grass field, seen three-quarter from behind so posts and braces show, panels covering the whole frame; pipe racks in a clean industrial yard on concrete paving; rooftop supports on a clean flat concrete roof; anchor bolt cages on a lean-concrete pad on a tidy building site; column base plates on a concrete pedestal on a workshop floor. Nothing floats: each scene sets it in `scene` in `products.py`.
- Background: a CC0 HDRI from Poly Haven is both the visible background and the light (8K, downloaded once into `.cache/hdri/`, checked against its checksum). Before use, look at the whole panorama and point the camera only at a part that shows no ladders, scaffold, guardrails, platforms, stairs, temporary fences or other excluded products, no one who could be recognized, no number plates and no brands; then check the rendered picture again at full size. Register source, author, license, checksum, the part of the panorama used (`faces`) and what was checked in `HDRIS` in `products.py`; `build.py` copies it into `compliance/renders.json` (`lighting` and `backgrounds`). Any other HDRI or texture must be CC0 or similar and registered the same way.
- Grounding: every foot plate sits on a concrete pier showing 100–150 mm above ground (square or round), held by 4 anchor bolts with washer and nut, 2–3 turns of thread above the nut. The concrete has slight color variation, worn edges and soil at the foot; on grass, blades of grass hide the pier's foot; on concrete or paving, dust and fine cracks round it. A narrow dark line where plate meets pier and pier meets ground (contact shadow). The ground plane is the shadow catcher at height 0, the camera stands at the panorama's eye height (1.6 m, no roll) with a 35–50 mm lens, so the ground and the horizon of the HDRI line up; slight depth of field focused on the product.
- Page caption: "3D rendering — example design"; where solar panels appear, add "Solar panels shown for context only". No sizes: the numbers in `products.py` only set the proportions of a picture.
- Every shape is our own design from common practice. Never work from a customer's drawing, sample or product, or from another company's product (red lines 2, 3 and 6). Nothing that looks like scaffold, a guardrail, a ladder or a platform.
- New or changed renderings go to the owner for approval before they appear on a page.

## 5e. Writing

- Site copy is in English, American spelling: galvanized, color, center, organization, aluminum, license, gray, "December 15, 2026". Units stay metric (mm).
- First mention on a page: "steel stillages (post pallets)"; after that "stillages" is fine. Say "wooden", not "timber". Avoid "catalog" and "catalogue": say "standard parts".
- Packing, word for word: "Parts ship in galvanized steel stillages (post pallets), included free with every production order. No wooden pallets, no fumigation." The free stillage comes with production orders, not with samples.
- Plain, short sentences, sentence case. Say what we do; no slogans and no claims without evidence (red line 4). Keep registered wording as it is in `compliance/evidence.json`.
- `spelling` in `compliance/rules.json` lists British spellings and words to avoid. The check prints them as hints; it doesn't fail the build.

## 5f. Brand

The logo is company-owned (registered in `compliance/brand.json`). Files and how to rebuild them: [brand/README.md](brand/README.md).

- **Files.** `brand/source/` holds the designer's `.ai` file and the SVG converted from it: never edit those two. The site uses `brand/jinchen-logo.svg` (full color), `brand/jinchen-logo-white.svg` (one color) and `brand/jinchen-mark.svg` (the two J shapes), through `src/components/Logo.astro` (`variant="color"` or `"mono"`; mono takes `currentColor`). Icons and sharing images in `public/` are generated by `node brand/build/icons.mjs`; don't edit them by hand. Never trace, redraw or retype the logo; the old typed wordmark is gone.
- **Colors.** JINCHEN blue `#0B1784` (`--brand`): logo, buttons (white text, hover `#08105e`), links, focus rings and text selection on light grounds. JINCHEN red `#B20909` appears only inside the logo: not for buttons, links, errors, highlights or decoration (form errors use `--danger`, a different red). On dark sections the blue is invisible (1.02:1 on `--deep`), so links and focus rings there use its light tint `#afb6f4` (`--accent-on-deep`) and buttons stay light.
- **Contrast (WCAG AA, checked 19 Dec 2026).** Blue on the ground `#e9ecee` 12.0:1, on `--surface` 13.3:1, on white 14.3:1; white on blue 14.3:1; white on the hover blue 16.9:1; `#afb6f4` on `--deep` 7.6:1, on `--deep-2` 6.5:1, on `--band` 4.8:1; on dark sections, text 12.5:1, secondary text 6.9:1, light buttons 12.5:1; band text 7.9:1. Keep every new pairing at 4.5:1 or more for text and 3:1 for focus rings and borders.
- **Use.** Full-color logo on light grounds only; on dark grounds the one-color logo. Don't recolor, stretch, rotate, crop, add effects or place it on photos. Keep clear space of at least half the letter height.
- **Sizes.** Header: 44 px high on desktop, 34 px below 520 px wide (about 114 px wide; it must not push the Menu button). Footer: 40 px, plus the large one-color logo as a background mark. Smallest: full logo 24 px high, the two-J mark 16 px (favicon, on a white tile so it shows on dark browser tabs).
- **Where it appears.** Header, footer, favicon (`.ico` 16/32/48 px and `.svg`), `apple-touch-icon.png` (180 px), the sharing image `images/og/jinchen.png` (1200 × 630, `og:image` in `Base.astro`) and `images/jinchen-logo.png` (`logo` in the JSON-LD Organization).

## 6. Inquiry API contract

`POST /api/inquiry`, implemented in `worker/`.

Request: `multipart/form-data`, with and without JavaScript. The full contract is in [docs/api-inquiry.md](docs/api-inquiry.md); where the two differ, that file wins. Up to 5 files as `files`, 5 MB each and in total, where 1 MB is 1024² bytes (owner, 19 Dec 2026: Workers Free plan); `src/scripts/upload/rules.ts` and `worker/form.ts` use the same numbers. With JavaScript the form asks for JSON (`Accept: application/json`).

**Field order:** every text field, the honeypot and `cf-turnstile-response` come before the first `files` part. The form's submit handler re-appends the files last; the controls stay where they are on the page. The Worker checks the token and reserves the rate-limit slot when the first file arrives, before reading any file bytes; a file that arrives before a valid token is refused with 400 `turnstile`. Without JavaScript there is no token, so a plain form post always ends on `/inquiry/failed/` (the `<noscript>` note gives the sales address).

The site promises that files uploaded through the inquiry form are deleted 90 days after the inquiry unless the two companies go on to work together, and that drawings are never shared (`drawingPrivacy` and `drawingPrivacyForm` in `src/data/site.ts`). Files sent by email carry no 90-day promise: they are kept as business correspondence and deleted on request (`emailedFiles`, owner, 19 Dec 2026). The deletion must work before the form goes live. Notification emails carry links that expire, not files, but any copy someone downloads to a computer falls under the same promise.

| Field | Type | Rule |
|---|---|---|
| name | string | required, 1 to 100 chars after trim |
| email | string | required, valid address, max 254 |
| company | string | optional, max 150 |
| country | string | optional, max 80 |
| phone | string | optional, max 40 |
| products | string[] | optional, max 20 items, each `^[a-z0-9-]{1,64}$`: part type ids from `partTypes` in `src/data/site.ts`, or `other`. The form sends one value (a select); a form post sends it as a single field, and as an empty one (`products=`) when nothing is chosen: treat that as no value, not as an error |
| quantity | string | optional, max 200 |
| message | string | required, 10 to 5000 chars after trim; phone and quantity are appended to it when stored |
| files | file[] | optional, max 5, each and all together at most 5 MB: .pdf .dxf .dwg .png .jpg .jpeg, extension in any case. The first bytes must match the extension (`%PDF`, the PNG and JPEG signatures, `SECTION` in a DXF, `AC10` at the start of a DWG); anything else, .step and .stp included (dropped on 19 Dec 2026), is refused. Without JavaScript and with nothing chosen, browsers send one empty file with no name: treat it as no file. Put errors for files under `fields.files` |
| consent | "true" | required by the browser form; if sent to the API it must be "true" |
| configs | string | optional, up to 8192 bytes; reserved for the configurator |
| website | string | honeypot; must be empty. Filled in: answer as success, store and send nothing, take no rate-limit slot |
| cf-turnstile-response | string | required, max 2048 chars, before the first file; checked with Siteverify (success and this host name). It works once: after any answer except success the form must get a new one. If TURNSTILE_SECRET_KEY is missing the Worker answers 500 (it never skips the check) |

Responses:

- 200 `{ "ok": true, "id": "<uuid>" }` for JSON. For a form post whose `Accept` includes `text/html`: 303 to `/inquiry/sent/` (`/thank-you/` still works: it 301s there).
- Honeypot filled: answer exactly like success, but store and send nothing.
- Errors include `{ "ok": false, "errors": [{ "field": "...", "message": "..." }] }`. HTTP 400 also supplies `error` (validation or turnstile) and `fields` for the current form. HTML POST errors redirect with 303 to `/inquiry/failed/`, with no query string: a static page that gives the sales address.
- 405 for other methods (with `Allow: POST`), 413 over the size limits (also more than 48 parts or a body sent in more than 4096 pieces), 415 other content types.
- 429 after 5 accepted inquiries from the same IP hash in 60 minutes.
- 500 when validation services or storage are unavailable and submission cannot be completed.

Behavior: verify the token and reserve a D1 rate-limit slot (at the first file, or after the fields are checked when there is none), keep the files in memory until the whole form is valid, then write private R2 objects one by one, insert in D1 and notify. A request refused before that point (fields, files, size, token, rate limit, honeypot) writes nothing to R2. Once writing has started, a failure can leave some of the files in R2: if a write fails, or if both the D1 insert and the email fail, the Worker then tries to delete every object of that inquiry and answers 500, and a failed deletion is only logged (`Cleanup incomplete`). If the run is cut off during writing (CPU limit, visitor gone), no cleanup runs at all. Leftovers have no D1 row and are removed by the 90-day R2 lifecycle rule. A failed request also tries to release its rate-limit slot; if that fails, the slot runs out after an hour. If email fails, keep the row with `status = 'pending'` and return 200. If the insert fails but Graph accepts the email, return 200 and log the error. Notification states: `console`, `notified`, `pending` (retried hourly for 72 hours), `failed`; `deleting` while `npm run inquiry:delete` runs.

Bindings: `DB` (D1), `FILES` (private R2), `ASSETS` (static assets). See [the deployment checklist](docs/api-inquiry.md) for Wrangler secrets, Graph, the mandatory 90-day R2 lifecycle rule, hourly retries and cleanup.

## 7. Who does what

Roles belong to the work, not to a tool. The owner says which agent takes which role.

- **Developer (开发方):** information architecture, data contract, page design and frontend code, English copy, compliance rules, 3D renderings, documentation; reviews the reviewer's code.
- **Reviewer (审查方):** reviews every change the developer makes; builds and maintains the Worker, D1 and R2 (`worker/`), tests, CI and deploy config, build and lint scripts (`scripts/`), and the photo and drawing tools (`tools/`).
- **Owner (业主):** decides on products, commitments, customers and contracts; keeps the keys, accounts and customer names; approves pictures and the launch.
- Each side leaves the other's folders alone unless the owner asks. Every change is reviewed by the other side before launch, for logic holes, edge cases, race conditions and null risks: [docs/tasks/review-change.md](docs/tasks/review-change.md). An agent never reviews its own code.

## 8. Before launch

The checklist, with who does what, is in [docs/handoff.md](docs/handoff.md) section 4; the steps are in [docs/tasks/pre-launch-check.md](docs/tasks/pre-launch-check.md). Keys and accounts: [docs/secrets-checklist.md](docs/secrets-checklist.md).

## 9. Definition of done for any change

- `npm run build` and `npm run check` pass with 0 errors.
- Compliance lint passes: 0 forbidden matches, 0 unbacked claims, captions correct.
- No broken internal links.
- Mobile Lighthouse: performance ≥ 90, accessibility ≥ 95, SEO ≥ 95.
- The change has been reviewed by the other side (section 7).
- docs/handoff.md is up to date.

## 10. Commands

```
npm ci
npm run dev                        # local site at http://localhost:4321
npm run check                      # Astro and TypeScript diagnostics
npm run check:worker               # Worker types
npm test                           # Worker tests
npm run test:scripts               # tests of scripts/
npm run build                      # production; stops until the launch settings are there
python tools/drawings.py           # regenerate illustrations
python renders/build.py            # regenerate 3D renderings (needs Blender 5 and Pillow)
python brand/build/split.py brand/source/jinchen-logo-source.svg brand   # logo SVGs from the source
node brand/build/icons.mjs         # favicon, apple-touch-icon and sharing images from brand/
```

Preview build: set `PUBLIC_PREVIEW=true`, then `npm run build`. In PowerShell: `$env:PUBLIC_PREVIEW='true'; npm run build`. A `--outDir` for a test build goes under `.cache/` or `.astro/`.

Not written yet: `npm run lint:compliance` and `npm run check:links` ([docs/tasks/compliance-lint.md](docs/tasks/compliance-lint.md)).

## 11. Status and next steps

Kept in [docs/handoff.md](docs/handoff.md) only. Update it at the end of every round, before the commit.
