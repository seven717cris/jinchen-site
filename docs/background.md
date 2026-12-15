# Background

Why the site looks the way it does, what the owner asked for, which product lines are being considered, and what the factory can make. Read with AGENTS.md; where the two differ, AGENTS.md wins.

> 给老板的一句话：这份是背景资料，记录设计参考、你的要求、候选产品和设备。第 3 节是你 2026-12-15 定的产品方向；其中的生产能力只供内部参考，不上网站。

## 1. Style reference: the friend's site

- Site: wenzhouroller.com (BOWEI, industrial rollers). Also built with Astro.
- Colours: black `#212123`, red `#fe0e0e`, white. Typeface: Die Grotesk.
- Page structure, top to bottom:
  1. Full-screen video hero with a pause button.
  2. Large words scrolling on a red band.
  3. Three figures in columns, divided by thin vertical lines.
  4. Mission statement on white.
  5. Product grid on black: pictures with a pixel dither effect that shows the real surface on hover.
  6. Alternating picture and text rows.
  7. Diagram of how the product works.
  8. Team photo cards.
  9. Client logo wall.
  10. Footer with an oversized wordmark.

What we borrowed (structure only): the scrolling band, the figures, the product list with a picture on hover, the oversized footer wordmark and the page-to-page transition.

What we did not take: its colours, its typeface and its content (text, images, code). We also left out the client logo wall and the video. See AGENTS.md section 2, red line 8.

## 2. Owner's requirements

- No 3D animation.
- The factory is small: no wide workshop shots. Use close-ups instead.
- The factory videos are not sharp enough, so no video for now.
- Low-saturation colours only, nothing harsh on the eye.

## 3. Candidate product lines (owner, 15 Dec 2026)

### Strategy

- Position: a factory for medium and large welded steel structures made to the buyer's drawing. Every product follows that one line, welded structures, and is added in batches. Nothing unrelated.
- A product page shows an example of a kind of part ("we fabricate similar parts"): one page per kind, no separate pages for variants.
- After the first batch is online, inquiries decide the order of the second.

### What we never make

The existing customer is excluded as a whole group: head office, every branch and foreign company, and every division. Their names and countries are not written here (AGENTS.md red line 1); the owner keeps the full list outside the repository. Anything that belongs to these product lines, or is a part or accessory for them, is out, whatever the part looks like:

- ladders, including platform and telescopic ladders;
- scaffolding of every kind (aluminium, mobile, H-frame, modular), its parts and accessories;
- work platforms, including lifting platforms;
- stairs, including temporary stair towers and work stairs;
- access ramps, walkways and temporary access bridges;
- edge protection, enclosures and guardrail systems, including guardrail systems clamped to beam edges;
- construction hoists;
- aircraft boarding and maintenance stands;
- custom maintenance access structures for defence and mining;
- order pickers;
- floor and surface protection products;
- shrink-wrap products.

The earlier red zone stays: temporary fencing, road barriers, steel props, gratings.

Design limits:

- no couplers, base plates or adjustable U-heads that fit 48.3 mm scaffold tube;
- no clamps that grip a beam edge to carry a guardrail;
- no product that people can stand or walk on.

### First batch

1. Solar ground-mount structures: posts, rafters, braces, purlins.
2. Pipe supports and pipe racks: portal and H-shaped frames, made to the drawing.
3. Rooftop equipment supports: base frames for equipment. Never called platforms, never made for people to stand or walk on, no maintenance walkway, no ladder.
4. Anchor bolt cages and foundation templates.
5. Column base plates and embedded plates. Plate of 12 mm and more is cut by an outside shop; we drill and weld it in house.

The site also lists "Custom welded fabrications to your drawing" as a sixth, open category.

### Second batch (planned)

Equipment skids and machine frames; solar carport structures; sign and telecom mounting frames; cable tray support systems; bike racks.

### Small parts that go with the structures

Sold together with the large parts, not promoted on their own: strut channel brackets; beam clamps (only for fixing pipes and strut channel); pipe clamps; light pole clamps; J- and L-shaped anchor bolts; curtain wall brackets; steel connectors for solar structures. No support product is described as "seismic".

### Watching

Only after a lawyer has checked clause 12.6 of the supply agreement and the owner has written consent: post bases; bollards; material cages; stacking stillages; steel pallets (also confirm that the stillage we use now is our own design); welded gabion cages.

### Rules

- Every new product is our own design. Never refer to a customer's drawings, specifications or samples (clauses 11.2 and 12.5).
- Product pictures on the site are 3D renderings (captioned "3D rendering") or photos of our own samples, nothing else. The line drawings on /what-we-make/ are captioned "Illustration, not to scale".
- The site never mentions the customer (clause 14).

### Capacity (internal, never on the site)

- Usual parts: about 3 m long, 65 × 65 square tube.
- Laser tube cutter: tube length 7 to 8 m.
- Plate shear: 12 mm × 2500 mm.

## Later features (owner, 15 Dec 2026)

Planned only. Nothing here is built, and the site shows no automatic price until the first one is.

- **Budget price by weight.** Work out volume and weight from the STEP model, multiply by a price per kilogram (the owner supplies it) and show a range, with the note "Budget estimate only — final price by quotation". The STEP reader on the inquiry page already gives the triangles a volume can be worked out from. The weight and the price would be shown for the buyer's own file only.
- **Parameter configurator** for anchor bolt cages and column base plates. Starts once the factory has confirmed the range of each parameter.

## 4. Machines

- In house: laser tube cutter, plate shear, punch press, press brake, tube bender, thread rolling machine, welding robot, manual welding, spot welder.
- Outsourced: galvanizing, done by partner plants.

The machine list and process steps used on the site live in `src/data/site.ts` (`equipment`, `steps`). Photos exist for the laser tube cutter, plate shear, press brake, tube bender, welding robot and spot welder. The punch press, thread rolling machine and manual welding still need close-ups (AGENTS.md section 5c).
