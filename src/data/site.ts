import { FORMATS, MAX_FILES, MAX_TOTAL_MB } from '../scripts/upload/rules';

/**
 * Company facts used across the site. Values set to null are hidden on the
 * page until filled in. Only put facts here that the company can back up.
 */
export const site = {
  brand: 'JINCHEN',
  legalName: 'Nanjing JINCHEN Import & Export Co., Ltd.',
  /**
   * Voice (owner, 20 Dec 2026): "we" is JINCHEN, the factory is "our factory".
   * The relationship is told once, in `home.statement`; the legal name shows
   * only in `home.statementNote`, the seller FAQ, `sellerNote`, the footer and
   * the JSON-LD.
   */
  location: 'Nanjing, China',
  /** The factory is in the same city as the office. */
  factoryLocation: 'Nanjing, China',
  /** One-line description in the JSON-LD Organization. */
  about: 'Construction steel parts made to your drawing in our factory in Nanjing, China.',
  /** Sales mailbox on the company domain (owner, 18 Dec 2026). */
  email: 'sales@jinchenindustrial.com' as string | null,
  /** International format, e.g. +86 180 0000 0000. TODO(owner) */
  whatsapp: null as string | null,
  /** Factory address in English. TODO(owner) */
  address: null as string | null,
  inquiryEndpoint: '/api/inquiry',
  preview: import.meta.env.PUBLIC_PREVIEW === 'true',
  turnstileSiteKey: import.meta.env.PUBLIC_TURNSTILE_SITE_KEY || null,
} as const;

/** A picture placed by the site (not a product picture). */
export type Media = {
  src: string;
  srcset?: string;
  alt: string;
  kind: 'photo' | 'render';
  width: number;
  height: number;
};

const photo = (name: string, width: number, height: number, small: number, alt: string): Media => ({
  src: `/images/factory/${name}-${width}.webp`,
  srcset: `/images/factory/${name}-${small}.webp ${small}w, /images/factory/${name}-${width}.webp ${width}w`,
  alt,
  kind: 'photo',
  width,
  height,
});

/**
 * Photos of our factory, supplied by the owner and listed in
 * compliance/photos.json. Crops keep goods made for other customers,
 * the factory name sign and screens out of frame. Since 21 Dec 2026 the
 * photos are cropped only, never painted out or filled (owner).
 */
export const photos = {
  /* Home page. IMG_0026 is here (robotArc) and, as the owner's AI-retouched
     copy, on the factory page (robot): owner's decision, 20 Dec 2026.
     IMG_6947 is here (laserPlate) and on the factory page (laser): owner's
     decision, 21 Dec 2026. */
  yard: photo(
    'factory-yard-crane',
    1200,
    1500,
    800,
    'Inside our factory: the overhead crane above the steel stock yard',
  ),
  laserPlate: photo(
    'laser-tube-cutter-plate',
    1200,
    675,
    800,
    'Cutting head of our laser tube cutter above a square tube and the slotted support plate',
  ),
  robotArc: photo('welding-robot-arc', 1200, 675, 800, 'Our welding robot at work, with the arc glowing at the torch'),
  /** Beside "Who you deal with": the view from our office window (not a building we own). */
  office: photo(
    'office-window-view',
    1000,
    1250,
    600,
    'City skyline and a footbridge seen from the window of our office in Nanjing',
  ),
  /* Factory page. */
  /* Building, workshop, plate shear, press brake, tube bender, welding robot,
     spot welder and MIG welder: AI-retouched by Gemini, owner-provided
     (compliance/photos.json). */
  exterior: photo('factory-building', 1200, 1599, 800, 'Our factory building: the open hall with its overhead crane and steel stock under a blue sky'),
  interior: photo('workshop-inside', 1200, 1599, 800, 'Inside our workshop: steel roof trusses over the shop floor'),
  laser: photo('laser-tube-cutter-machine', 900, 1500, 560, 'Our laser tube cutter: cutting head, chuck and support plate with a square tube'),
  loader: photo('laser-tube-loader', 960, 720, 480, 'Tube loading rack of our laser tube cutter'),
  shear: photo('plate-shear', 1000, 786, 600, 'Hydraulic plate shear in our factory'),
  brake: photo('press-brake', 700, 755, 480, 'Press brake in our factory'),
  bender: photo('tube-bender', 1600, 650, 800, 'Hydraulic tube bender in our factory'),
  robot: photo('welding-robot', 1000, 1620, 520, 'Welding robot and its positioner in our factory'),
  spot: photo('spot-welder', 775, 1570, 540, 'Resistance spot welder with its controller and water chiller in our factory'),
  mig: photo('manual-mig-welder', 750, 931, 480, 'Manual MIG welder with its wire feeder on a steel cart in our factory'),
  /* Registered but not shown now (19 Dec 2026); kept for later use. */
  laserCard: photo('laser-tube-cutter', 1400, 1050, 700, 'Cutting head of our laser tube cutter above a square tube on the support plate'),
  laserPortrait: photo(
    'laser-tube-cutter-portrait',
    1200,
    1500,
    640,
    'Laser tube cutter in our factory, with a square tube held in the chuck',
  ),
  laserHole: photo('laser-cutting-hole', 660, 495, 400, 'Nozzle of our laser tube cutter cutting a hole in a square tube'),
  wire: photo('welding-wire-spool', 1050, 1400, 540, 'Spool of welding wire in our factory'),
};

/**
 * Kinds of welded structures we make, shown as examples on /what-we-make/, in
 * the header menu, on the home page and as choices in the inquiry form (`id`
 * is the value the form sends). First batch of docs/background.md section 3.
 * No sizes, specifications or certifications, and nothing that people could
 * stand or walk on (AGENTS.md red line 2). Pictures: 3D renderings from
 * renders/build.py (AGENTS.md section 5d, owner approved 18 Dec 2026), and an
 * illustration from tools/drawings.py where there is no rendering.
 */
export type PartImage = {
  src: string;
  alt: string;
  kind: 'render' | 'drawing';
  width: number;
  height: number;
  srcset?: string;
};

export type PartType = {
  id: string;
  name: string;
  text: string;
  image: PartImage;
  /** Added to the picture's required caption. */
  caption?: string;
};

/** Shown with every kind of part (owner's wording). */
export const exampleNote = 'Shown as an example — we fabricate similar parts to your drawing';

const drawing = (id: string, alt: string): PartImage => ({
  src: `/drawings/types/${id}.svg`,
  alt,
  kind: 'drawing',
  width: 800,
  height: 500,
});

/** A rendering listed in compliance/renders.json, in the two widths it is exported at. */
const rendering = (id: string, alt: string): PartImage => ({
  src: `/images/renders/${id}-800.webp`,
  srcset: `/images/renders/${id}-800.webp 800w, /images/renders/${id}-1600.webp 1600w`,
  alt,
  kind: 'render',
  width: 1600,
  height: 1000,
});

export const partTypes: PartType[] = [
  {
    id: 'solar-ground-mount',
    name: 'Solar ground-mount structures',
    text: 'Posts, rafters, braces and purlins for solar arrays on open ground.',
    image: rendering('solar-ground-mount', 'Galvanized steel posts, sloping rafters, braces and purlins carrying solar panels, standing on concrete piers in a grass field'),
    caption: 'Solar panels shown for context only',
  },
  {
    id: 'pipe-supports-racks',
    name: 'Pipe supports & pipe racks',
    text: 'Portal and H-shaped frames that carry pipe runs.',
    image: rendering('pipe-supports-racks', 'Two galvanized steel portal frames carrying two pipes on clamps, bolted to concrete piers in a paved industrial yard'),
  },
  {
    id: 'rooftop-equipment-supports',
    name: 'Rooftop equipment supports',
    text: 'Welded base frames that carry equipment units on a roof.',
    image: rendering('rooftop-equipment-supports', 'Low galvanized steel base frame on six legs, bolted to concrete piers on a flat concrete roof'),
  },
  {
    id: 'anchor-bolt-cages',
    name: 'Anchor bolt cages & foundation templates',
    text: 'Anchor bolts held in position by plates, with templates drilled to the bolt pattern on your drawing.',
    image: rendering('anchor-bolt-cages', 'Anchor bolt cage: a ring of threaded bolts held upright by a template ring and a base ring, standing on a concrete pad on a building site'),
  },
  {
    id: 'base-embedded-plates',
    name: 'Column base plates & embedded plates',
    text: 'Steel plates drilled and welded in our factory, with the stiffeners, studs or anchors on your drawing.',
    image: rendering('base-embedded-plates', 'Galvanized column base plate with stiffeners around a short H-section, held by four anchor bolts on a concrete pedestal'),
  },
  {
    id: 'custom-fabrications',
    name: 'Custom welded fabrications to your drawing',
    text: 'Other welded assemblies of tube, section and plate.',
    image: drawing('custom-fabrications', 'Illustration of a welded saddle with a base plate, two side plates, a cross tube and gussets'),
  },
];

/** Extra choice in the inquiry form, after the part types. */
export const otherPartType = { id: 'other', name: 'Other / my own drawing' };

/**
 * Home page copy. This is the only place outside src/content/ that changes
 * when the product lines change.
 */
export const home = {
  title: 'Construction steel parts made to your drawing | JINCHEN',
  description:
    'Construction steel parts made to your drawing in our factory in Nanjing, China. Ten processes in house; hot-dip galvanizing is done by partner plants.',
  /**
   * Hero headline, one entry per line. Lines never wrap: keep each one about as
   * long as 'made to your' (12 characters), or the longest line will be cut off.
   */
  headline: ['Steel parts,', 'made to your', 'drawing.'],
  lede: 'Construction steel parts made to your drawing in our factory in Nanjing. Ten processes in house; hot-dip galvanizing is done by partner plants.',
  /** Short facts under the hero. Only facts we can back up. */
  heroFacts: [
    { label: 'Office and factory', value: 'Both in Nanjing, China' },
    { label: 'How we sell', value: 'Made to order, quoted per size' },
    { label: 'Samples', value: 'Free samples, shipping included' },
  ],
  /** Photo beside the hero headline. null shows the headline alone. */
  heroPhoto: photos.yard,
  heroPhotoCaption: 'Our factory in Nanjing: overhead crane and steel stock yard',
  /** Words in the scrolling band: the in-house processes (see `figures`). */
  band: [
    'Tube cutting',
    'Plate shearing',
    'Punching',
    'Drilling',
    'Press-brake bending',
    'Tube bending',
    'Thread rolling',
    'Welding',
    'In-house tooling',
    'Packing',
  ],
  statement:
    'JINCHEN and our factory are under the same ownership, in the same city. You get one contact, one contract and one invoice, and questions about your drawing go straight to the people who make the part.',
  /** Small text under the statement: who issues contracts and invoices. Ends with "Ltd.". */
  statementNote: `Contracts and invoices are issued by ${site.legalName}`,
};

/**
 * Figures shown under the statement. The live site shows them only when at
 * least three are listed. Each one is registered in compliance/evidence.json
 * (owner's confirmation, 15 Dec 2026); change both together.
 */
export const figures: {
  value: string;
  unit?: string;
  label: string;
  detail: string;
}[] = [
  {
    value: '10',
    label: 'in-house processes',
    detail:
      'Tube cutting, plate shearing, punching, drilling, press-brake bending, tube bending, thread rolling, welding, in-house tooling and packing.',
  },
  {
    value: '30',
    label: 'machines and handling equipment',
    detail: 'Cutting, forming, threading and welding equipment, plus overhead cranes and forklifts.',
  },
  {
    value: '3,000',
    unit: 'm²',
    label: 'factory floor',
    detail: 'Production, inspection and packing areas.',
  },
  {
    value: '30',
    label: 'export countries',
    detail: 'Shipped to the Middle East, North America, Australia, New Zealand and Europe.',
  },
];

/**
 * Commitments the owner confirmed on 15 Dec 2026, registered in
 * compliance/evidence.json. Use this wording; don't extend it. No zinc
 * thickness figures, standard numbers or instruments; no sizes, loads or
 * stacking heights for the stillages.
 */
export const commitments = {
  inspections: [
    'Incoming material inspection',
    'First-article inspection',
    'Inspection before galvanizing',
    'Inspection before packing',
    'Pre-shipment inspection',
  ],
  zinc: 'We measure the zinc coating thickness ourselves, and the galvanizing plant sends its report with the goods.',
  /** General process note: never tie it to a particular product. */
  threads: 'Threaded parts are cleaned or re-tapped after hot-dip galvanizing.',
  samples: 'Free samples, shipping included',
  approval: 'We make samples first and start volume production after you approve them.',
  photos: 'We send you packing photos and videos before shipment.',
  /** Production orders only: samples don't come in a stillage. */
  packing:
    'Parts ship in galvanized steel stillages (post pallets), included free with every production order. No wooden pallets, no fumigation.',
  documents: ['Material test reports', 'Inspection reports'],
};

/**
 * Two sentences used wherever the site talks about sending a drawing (owner's
 * wording, 15 Dec 2026, registered in compliance/evidence.json). The site
 * never shows an automatic price.
 */
export const replyPromise =
  'An engineer reviews your drawing and replies with a quote within 48 hours.';
/**
 * Owner, 19 Dec 2026: the 90-day deletion covers files uploaded through the
 * form only. `drawingPrivacyForm` sits under the file field ("this form");
 * pages without the form say "the inquiry form". Both are registered.
 */
const drawingUse = 'Your drawings are used only to prepare your quote and are never shared.';
export const drawingPrivacyForm = `${drawingUse} Files uploaded through this form are deleted 90 days after your inquiry unless we go on to work together.`;
export const drawingPrivacy = `${drawingUse} Files uploaded through the inquiry form are deleted 90 days after your inquiry unless we go on to work together.`;
/** Owner, 19 Dec 2026: no 90-day promise for files sent by email. Privacy policy. */
export const emailedFiles =
  'Files you send us by email are kept as part of our business correspondence and deleted when you ask us to.';
/**
 * Owner, 19 Dec 2026: the notification email carries links, not files, and
 * copies downloaded to prepare a quote follow the same 90-day schedule.
 * Shown on the inquiry page and in the privacy policy.
 */
export const fileCopies =
  'Our notification email carries private download links, not the files themselves. Copies we download to our own computers to prepare your quote are deleted on the same schedule, unless we go on to work together.';
/**
 * Owner, 19 Dec 2026: the form takes 2D drawings only, 5 MB in total (Workers
 * Free plan, see rules.ts). Registered in compliance/evidence.json. Pages that
 * can link the address use `largeFilesLead` followed by a mailto link.
 */
export const uploadLimits = `${FORMATS}. Up to ${MAX_FILES} files and ${MAX_TOTAL_MB} MB in total.`;
export const largeFilesLead = `For 3D models or files over ${MAX_TOTAL_MB} MB, please email`;
export const largeFiles = `${largeFilesLead} ${site.email ?? 'us'}.`;
/** Owner, 19 Dec 2026; the Worker deletes inquiry records two years after they are sent. */
export const recordRetention =
  'We keep inquiry records for 24 months from the day you send them, then delete them.';
/**
 * Who signs (owner, 20 Dec 2026): Nanjing JINCHEN Import & Export Co., Ltd. is
 * the seller on every quote, contract, invoice and export document. Registered
 * in compliance/evidence.json. `sellerNote` is on the inquiry and sent pages,
 * `sellerFaq` in the FAQ on /how-we-work/.
 */
export const sellerNote = `Quotes and contracts are issued by ${site.legalName}`;
export const sellerFaq = {
  q: 'Who is the seller on the contract and invoice?',
  a: `${site.legalName} Quotes, contracts, invoices and export documents are issued in this name.`,
};
/**
 * What JINCHEN does for the buyer (owner, 20 Dec 2026), in full on
 * /how-we-work/. Registered in compliance/evidence.json; keep the wording. No
 * inspection agency or forwarder is named.
 */
export const services: string[] = [
  'One English-speaking contact from quote to delivery.',
  'Export customs clearance and freight booking, arranged when you need them.',
  'Export documents, such as the certificate of origin and bill of lading, prepared with our partner forwarding agent.',
  'Galvanizing partners managed and checked by us.',
  'Packing photos and video before shipment.',
  'Payment in USD by T/T or L/C.',
  'Third-party inspection by an agency you appoint is welcome.',
  "Trade terms: EXW, FOB, CFR and CIF. We don't deliver door to door.",
];
/** The four the home page shows under "Who you deal with" (owner, 20 Dec 2026). */
export const servicesShort: string[] = [
  'One English-speaking contact from quote to delivery.',
  'Export documents and freight booking arranged for you.',
  'Payment in USD by T/T or L/C.',
  'Third-party inspection welcome.',
];

/** Answers used in both FAQ lists (registered wording). */
const faqSamplesTime = {
  q: 'How long do samples take?',
  a: `Samples usually take 7–10 days, plus 3–4 days if the sample is galvanized. ${commitments.samples}.`,
};
const faqLeadTime = {
  q: 'What is the lead time?',
  a: 'One container typically ships 25–35 days after sample approval. Larger orders ship in batches, about one more container every 1–2 weeks.',
};
const faqMinimum = {
  q: 'Is there a minimum order quantity?',
  a: 'No fixed minimum. Small orders are welcome and can ship as LCL (shared container).',
};

/** Every question buyers ask, on /how-we-work/ (with FAQPage JSON-LD). */
export const faqs: { q: string; a: string }[] = [
  {
    q: 'Do you sell standard parts?',
    a: 'No. Every part is made to your drawing. Send your drawing for a quote.',
  },
  { q: 'Can we have samples?', a: `${commitments.samples}. ${commitments.approval}` },
  faqSamplesTime,
  faqLeadTime,
  faqMinimum,
  {
    q: 'How do you inspect an order?',
    a: 'At five fixed points: incoming material, first article, before galvanizing, before packing and before shipment.',
  },
  { q: 'How do you check the zinc coating?', a: commitments.zinc },
  { q: 'What happens to threaded parts after hot-dip galvanizing?', a: commitments.threads },
  { q: 'How are the parts packed?', a: commitments.packing },
  { q: 'Can we see the goods before they ship?', a: `Yes. ${commitments.photos}` },
  { q: 'Which documents can you supply?', a: 'Material test reports and inspection reports.' },
  { q: 'Which files can I send?', a: `${uploadLimits} ${largeFiles}` },
  { q: 'What happens after I send a drawing?', a: replyPromise },
  { q: 'Who sees my drawings?', a: drawingPrivacy },
  sellerFaq,
];

/**
 * How an order moves through the company, in order. Steps with `equipment`
 * appear in the process table on the factory page.
 */
export const steps: {
  name: string;
  where: string;
  equipment?: string;
  detail: string;
}[] = [
  {
    name: 'Drawing review',
    where: 'Office, Nanjing',
    detail:
      'We check your drawing, steel grade and finish, and confirm anything unclear in writing before we quote. Tooling is made in house.',
  },
  {
    name: 'Cutting',
    where: 'Factory, Nanjing',
    equipment: 'Laser tube cutter and hydraulic plate shear',
    detail:
      'Tubes cut to length, with holes, slots and notches cut in the same pass. Plate is sheared to size before punching and bending.',
  },
  {
    name: 'Punching and drilling',
    where: 'Factory, Nanjing',
    equipment: 'Punch press',
    detail:
      'Parts punched from steel plate and strip, and drilled where the drawing calls for it.',
  },
  {
    name: 'Bending',
    where: 'Factory, Nanjing',
    equipment: 'Press brake and tube bender',
    detail: 'Plate and strip formed on the press brake; tube bent on the tube bender.',
  },
  {
    name: 'Thread rolling',
    where: 'Factory, Nanjing',
    equipment: 'Thread rolling machine',
    detail: 'Rolled threads on bars and rods.',
  },
  {
    name: 'Welding',
    where: 'Factory, Nanjing',
    equipment: 'Welding robot, manual welding stations and a spot welder',
    detail:
      'Assemblies of tube, plate and bar. The robot handles repeat runs; manual stations handle short runs and samples.',
  },
  {
    name: 'Hot-dip galvanizing',
    where: 'Partner plants',
    equipment: 'Partner hot-dip galvanizing plants',
    detail:
      'Hot-dip galvanizing is done by partner plants. We measure the zinc coating thickness ourselves. Threaded parts are cleaned or re-tapped after hot-dip galvanizing. Other finishes on request.',
  },
  {
    name: 'Checks and packing',
    where: 'Factory, Nanjing',
    detail:
      `Five fixed inspection points, the last three before galvanizing, before packing and before shipment. ${commitments.packing} Export documents are prepared with the goods.`,
  },
];

/**
 * "How an order works" in five steps on the home page (owner, 20 Dec 2026).
 * Titles are the owner's; texts are registered wording.
 */
export const homeOrderSteps: { icon: string; title: string; text: string }[] = [
  {
    icon: 'drawing',
    title: 'Send your drawing',
    text: 'Upload it with the inquiry form on this site, or send it by email.',
  },
  { icon: 'quote', title: 'Quote within 48 hours', text: replyPromise },
  { icon: 'sample', title: 'Free sample, shipping included', text: commitments.approval },
  {
    icon: 'production',
    title: 'Production, checked at five fixed points',
    text: 'Incoming material, first article, before galvanizing, before packing and before shipment.',
  },
  { icon: 'camera', title: 'Packing photos and video, then shipping', text: commitments.packing },
];

/**
 * "How an order works" in full (seven steps) on /how-we-work/. Each text uses
 * the registered wording in compliance/evidence.json; `icon` names a line icon
 * in src/components/OrderIcon.astro.
 */
export const orderSteps: { icon: string; title: string; text: string }[] = [
  {
    icon: 'drawing',
    title: 'Send your drawing',
    text: 'Upload it with the inquiry form on this site, or send it by email.',
  },
  { icon: 'quote', title: 'Quote within 48 hours', text: replyPromise },
  {
    icon: 'sample',
    title: commitments.samples,
    text: 'We make samples first.',
  },
  {
    icon: 'approve',
    title: 'You approve the sample',
    text: 'Volume production starts after you approve the samples.',
  },
  {
    icon: 'production',
    title: 'Production',
    text: 'Checked at five fixed points, from incoming material to shipment.',
  },
  { icon: 'camera', title: 'Packing photos and videos', text: commitments.photos },
  {
    icon: 'container',
    title: 'Container loading',
    text: commitments.packing,
  },
];

/** "Quality checkpoints" on /how-we-work/ (registered wording). */
export const quality = {
  checkpoints: ['Incoming material', 'First article', 'Before galvanizing', 'Before packing', 'Before shipment'],
  documents: commitments.documents,
  zinc: commitments.zinc,
};

/**
 * Short FAQ on the home page: three questions, then a link to the full list
 * on /how-we-work/. Sample time, lead time and minimum order were confirmed by
 * the owner on 20 Dec 2026. Never compare with other suppliers.
 */
export const homeFaqs: { q: string; a: string }[] = [faqSamplesTime, faqLeadTime, faqMinimum];

/**
 * Machines shown on the factory page. Only list machines we have; `media`
 * is a photo of our own machine (see compliance/photos.json). The factory
 * page sets them in rows in this order (see rowLengths there).
 */
export const equipment: { name: string; use: string; media: Media }[] = [
  {
    name: 'Laser tube cutter',
    use: 'Cuts tube to length, with holes, slots and notches in one pass.',
    media: photos.laser,
  },
  {
    name: 'Laser tube cutter loading rack',
    use: 'Holds tube and feeds it into the laser tube cutter.',
    media: photos.loader,
  },
  { name: 'Hydraulic plate shear', use: 'Cuts steel plate to size for punching and bending.', media: photos.shear },
  { name: 'Tube bender', use: 'Bends tube to the radius and angle on your drawing.', media: photos.bender },
  { name: 'Press brake', use: 'Bends plate and strip to the angles on your drawing.', media: photos.brake },
  { name: 'Welding robot', use: 'Welds repeat runs of tube, plate and bar assemblies.', media: photos.robot },
  { name: 'Resistance spot welder', use: 'Spot welds on sheet and strip parts.', media: photos.spot },
  {
    name: 'Manual MIG welder',
    use: 'Manual MIG welding for short runs and welds the robot can\'t reach.',
    media: photos.mig,
  },
];

/** Machines we have but show no photo of here. */
export const otherEquipment = [
  'Punch press',
  'Thread rolling machine',
  'Overhead cranes',
  'Forklifts',
];
