# Background

Why the site looks the way it does, what the owner asked for, which product lines are being considered, and what the factory can make. Read with AGENTS.md; where the two differ, AGENTS.md wins.

> 给老板的一句话：这份是背景资料，记录设计参考、你的要求、候选产品和设备。产品还没定，这里的清单不代表网站上要卖什么。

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

## 3. Candidate product lines (not decided)

Directions only. No sizes, loads or other figures until the factory has confirmed them.

Basis (processes we already run):

- welded mesh panels on square-tube frames;
- steel plate laser cut, punched or slotted, then bent into U- and L-shaped brackets;
- flat bar rolled into clamps;
- bent tube with a welded base plate or connector;
- thread-rolled rods with base plates;
- welded tube assemblies.

Priority (outside the red zone):

- Seismic bracing and utility tunnel fittings: strut channel fittings, pipe clamps, angle brackets, U-brackets, slotted connector plates. On the site these are shown as support fittings only: no "seismic" and no performance claims unless we hold the certification documents (AGENTS.md red line 4).
- Solar mounting parts: roof hooks, rail connectors, bases.
- Embedded parts and connectors for curtain walls and steel structures: embed plates, anchor bolts, angle brackets.
- Clamps: clamps for light poles and sign posts, pipe hangers.

Watching (before anything goes on the site, check the supply agreement and get written confirmation):

- post bases;
- bollards;
- site material cages and stacking stillages: stackable stillages, material cages, tool cages. For storing and moving material only; never sold or shown as barriers, hoarding or protection.

Excluded (red zone): guardrails and edge protection; scaffolding and its parts, including adjustable U-head jacks and screw base jacks; ladders; stairs; platforms; temporary fencing; road barriers; steel props; gratings.

Rules:

- Every new product is our own design. Never start from a customer's drawings, tooling or samples and change them.
- Product pictures on the site are 3D renderings (captioned "3D rendering") or photos of our own samples, nothing else.

## 4. Machines

- In house: laser tube cutter, plate shear, punch press, press brake, tube bender, thread rolling machine, welding robot, manual welding, spot welder.
- Outsourced: galvanizing, done by partner plants.

The machine list and process steps used on the site live in `src/data/site.ts` (`equipment`, `steps`). Photos exist for the laser tube cutter, plate shear, press brake, tube bender, welding robot and spot welder. The punch press, thread rolling machine and manual welding still need close-ups (AGENTS.md section 5c).
