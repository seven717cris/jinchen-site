import { z } from 'astro/zod';
import { partTypes } from './site';

const copy = z.string().trim().min(1);
const article = z.object({
  title: copy,
  summary: copy,
  topic: z.enum(['Drawings', 'Ordering']),
  updated: z.iso.date(),
  part: copy,
  image: z.object({
    src: z.string().regex(/^\/images\/news\/[a-z0-9]+(?:-[a-z0-9]+)*\.webp$/),
    alt: copy,
    width: z.number().int().positive(),
    height: z.number().int().positive(),
  }).strict().optional(),
  sections: z.array(z.object({ heading: copy, body: copy }).strict()).min(1),
}).strict();
const sources = import.meta.glob('./news/*.json', { eager: true, import: 'default' });

export const news = Object.entries(sources).map(([file, source]) => {
  const slug = file.slice('./news/'.length, -5);
  if (!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(slug)) throw Error('Invalid article path ' + file);
  const data = article.parse(source);
  const product = partTypes.find(p => p.id === data.part);
  if (!product) throw Error('Unknown article product ' + data.part);
  const image = data.image ? { ...data.image, kind: 'render' as const, srcset: undefined } : product.image;
  return { ...data, image, product, slug, href: '/news/' + slug + '/' };
}).sort((a,b) => b.updated.localeCompare(a.updated) || a.slug.localeCompare(b.slug));

if (new Set(news.map(n => n.title.toLowerCase())).size !== news.length) {
  throw Error('Duplicate article title');
}
export const topics = ['All', ...new Set(news.map(n => n.topic))];
