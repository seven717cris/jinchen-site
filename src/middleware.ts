import { defineMiddleware } from 'astro:middleware';
import { translations } from './i18n/languages.mjs';

// Production serves the generated HTML. In development render the same
// English route first, then translate that response without a client script.
export const onRequest = defineMiddleware(async (context, next) => {
  if (!import.meta.env.DEV) return next();
  const code = context.url.pathname.split('/')[1];
  if (!translations.some(lang => lang.code === code)) return next();
  const url = new URL(context.url);
  url.pathname = url.pathname.slice(code.length + 1) || '/';
  if (url.pathname.startsWith('//')) return next();
  const response = await next(url);
  if (!response.headers.get('content-type')?.includes('text/html')) return response;
  const { localize, dictionary } = await import('../scripts/localize.mjs');
  const html = localize(await response.text(), code, dictionary(code), context.site!.href);
  return new Response(html, { status: response.status, headers: response.headers });
});
