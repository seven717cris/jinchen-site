import { rmSync } from 'node:fs';
import { defineConfig } from 'astro/config';
import { localizedPages } from './scripts/localize.mjs';
import sitemap from '@astrojs/sitemap';
import { loadEnv } from 'vite';

// SITE_URL must be set to the real domain for production builds
// (canonical URLs, sitemap, Open Graph). CI fails without it — see AGENTS.md.
// A SITE_URL in the shell or CI wins over the one in .env.
const env = loadEnv(process.env.NODE_ENV ?? 'production', process.cwd(), '');
const site = process.env.SITE_URL || env.SITE_URL || 'https://www.example.com';

// Old URLs of the example products, taken offline on 15 Dec 2026. On
// Cloudflare, public/_redirects answers these with a 301 first; the pages
// Astro writes for them are the fallback on any other static host.
const redirects = {
  '/products': '/what-we-make/',
  '/products/formwork-accessories': '/what-we-make/',
  '/products/ground-screws': '/what-we-make/',
  // The Worker answered form posts with /thank-you/ until the reviewer moves it to /inquiry/sent/.
  '/thank-you': '/inquiry/sent/',
};

// The old animation exports remain available to the rendering tools only.
// Exclude exactly these copies from the build, including custom output folders.
const excludeLegacyExports = {
  name: 'exclude-legacy-exports',
  hooks: {
    'astro:build:done': ({ dir }) => {
      if (dir.href === new URL('./public/', import.meta.url).href) throw Error('Invalid build directory');
      for (const file of ['column/cage.mp4', 'column/cage.webm', 'column/cage.webp', 'studio/stack.webp']) {
        rmSync(new URL('images/' + file, dir), { force: true });
      }
    },
  },
};

const localizedUrls = [];

export default defineConfig({
  site,
  redirects,
  trailingSlash: 'always',
  // The dev server's floating toolbar sits on top of photos in the preview.
  devToolbar: { enabled: false },
  build: { format: 'directory' },
  vite: {
    worker: {
      format: 'es',
      // One folder per worker (the DXF reader), so a worker can get its own headers if needed.
      rollupOptions: { output: { entryFileNames: '_astro/workers/[name]/[hash].js' } },
    },
  },
  integrations: [
    excludeLegacyExports,
    localizedPages(site, localizedUrls),
    sitemap({
      customPages: localizedUrls,
      filter: (page) => !page.includes('/thank-you/') && !page.includes('/inquiry/'),
    }),
  ],
});
