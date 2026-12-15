import { defineCollection, reference } from 'astro:content';
import { glob } from 'astro/loaders';
import { z } from 'astro/zod';

/**
 * Data contract for product content. Changing a field here is an architecture
 * change: update AGENTS.md and compliance/rules.json in the same commit.
 */

const image = z.object({
  /** Path under /public, e.g. /drawings/tie-rod.svg */
  src: z.string().startsWith('/'),
  alt: z.string().min(8),
  /**
   * render  = 3D rendering (must be captioned "3D rendering" on the page)
   * drawing = technical illustration, not to scale
   * photo   = real photo of our own product or factory
   */
  kind: z.enum(['render', 'drawing', 'photo']),
  width: z.number().int().positive(),
  height: z.number().int().positive(),
  /** Optional responsive sources for raster images, e.g. "/images/x-800.webp 800w, /images/x-1600.webp 1600w". */
  srcset: z.string().optional(),
  sizes: z.string().optional(),
});

const sizeTable = z.object({
  columns: z
    .array(z.object({ key: z.string(), label: z.string(), unit: z.string().optional() }))
    .min(2),
  rows: z.array(z.record(z.string(), z.union([z.string(), z.number()]))).min(1),
  note: z.string().optional(),
});

/**
 * Performance figures (loads, coating thickness, standards) may only be
 * published with evidence: an ID of a test report or certificate we hold.
 * The compliance lint rejects rating-like wording without this.
 */
const rating = z.object({
  label: z.string(),
  value: z.string(),
  unit: z.string().optional(),
  evidence: z.string().min(3),
});

const categories = defineCollection({
  loader: glob({ pattern: '**/*.md', base: './src/content/categories' }),
  schema: z.object({
    title: z.string(),
    order: z.number().int(),
    summary: z.string().max(220),
    image: image,
    seoTitle: z.string().max(60),
    seoDescription: z.string().max(160),
  }),
});

const products = defineCollection({
  loader: glob({ pattern: '**/*.md', base: './src/content/products' }),
  schema: z.object({
    title: z.string(),
    category: reference('categories'),
    order: z.number().int().default(100),
    summary: z.string().max(220),
    status: z.enum(['made-to-order', 'in-production']).default('made-to-order'),
    images: z.array(image).min(1),
    /** Title-block facts shown next to the drawing. Keep values short. */
    facts: z.array(z.object({ label: z.string(), value: z.string() })).min(2).max(7),
    sizeTable: sizeTable,
    ratings: z.array(rating).default([]),
    /** Shows the "Load ratings" section (with the no-ratings-yet note when ratings is empty). */
    loadBearing: z.boolean().default(true),
    applications: z.array(z.string()).default([]),
    faqs: z.array(z.object({ q: z.string(), a: z.string() })).default([]),
    seoTitle: z.string().max(60),
    seoDescription: z.string().max(160),
    draft: z.boolean().default(false),
  }),
});

export const collections = { categories, products };
