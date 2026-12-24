import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { parse } from 'parse5';

const languages = ['en','es','it','fr','tr','hi','vi','ko','ja'];
const base = lang => lang === 'en' ? '' : '/' + lang;
const out = process.env.SITE_TEST_DIR || 'dist';
const load = name => fs.readFileSync(path.join(out, name), 'utf8');
const siteMap = load('sitemap-0.xml');
const attr = (node, name) => node.attrs?.find(a => a.name === name)?.value;
const text = node => node.value ?? node.childNodes?.map(text).join('') ?? '';
function elements(root) {
  return [root, ...(root.childNodes ?? []).flatMap(elements)];
}
const news = fs.readdirSync(path.join(out,'news'), { withFileTypes:true }).filter(e => e.isDirectory()).map(e => '/news/' + e.name + '/');
const routes = ['/', '/what-we-make/', '/factory/', '/how-we-work/', '/contact/', '/privacy/', '/news/', ...news, '/inquiry/sent/', '/inquiry/failed/'];
test('Each guide has its own URL', () => assert.ok(news.length >= 4));
test('Obsolete animation exports are excluded without removing the active cage', () => {
  for (const file of ['column/cage.mp4', 'column/cage.webm', 'column/cage.webp', 'studio/stack.webp']) {
    assert.equal(fs.existsSync(path.join(out,'images',file)), false, file);
  }
  assert.ok(fs.existsSync(path.join(out,'images/studio/cage.webp')));
});

test('The approved welding robot photo stays on both the factory cover and home page', () => {
  const photos = JSON.parse(fs.readFileSync('compliance/photos.json', 'utf8')).entries;
  const cover = elements(parse(load('factory/index.html'))).find(n => attr(n,'fetchpriority') === 'high' && attr(n,'data-kind') === 'photo');
  const src = attr(cover, 'src');
  assert.ok(photos.some(p => p.files.includes('public' + src)));
  assert.equal(src, '/images/factory/welding-robot-arc-1200.webp');
  assert.ok(load('index.html').includes(src));
  assert.ok(load('factory/index.html').includes('welding-robot-1000.webp'));
});

test('The inquiry confirmation URL is local to the form and independent of browser translation', () => {
  for (const lang of languages) {
    const form = elements(parse(load(base(lang) + '/contact/index.html'))).find(n => n.tagName === 'form' && attr(n,'class') === 'inquiry');
    assert.equal(attr(form,'data-sent'), base(lang) + '/inquiry/sent/');
    assert.ok(load(attr(form,'data-sent') + 'index.html'));
  }
});

test('News list and detail identify the solar example in every language', () => {
  for (const lang of languages) {
    const key = 'Solar panels shown for context only';
    const expected = lang === 'en' ? key : JSON.parse(fs.readFileSync('src/i18n/' + lang + '.json','utf8'))[key];
    for (const page of ['/news/', '/news/solar-steel-parts-list/']) {
      const nodes = elements(parse(load(base(lang) + page + 'index.html')));
      const frame = nodes.find(n => n.tagName === 'figure' && elements(n).some(i => attr(i,'src')?.includes('solar-ground-mount-')));
      assert.ok(frame && elements(frame).some(n => n.tagName === 'figcaption' && text(n).includes(expected)), lang + page);
    }
  }
});

test('Organization description is localized on every language page', () => {
  const english = 'Construction steel parts made to your drawing in our factory in Nanjing, China.';
  for (const lang of languages) {
    const expected = lang === 'en' ? english : JSON.parse(fs.readFileSync('src/i18n/' + lang + '.json','utf8'))[english];
    for (const file of [...routes.map(p => p + 'index.html'), '/404.html']) {
      const scripts = elements(parse(load(base(lang) + file))).filter(n => attr(n,'type') === 'application/ld+json');
      const organization = scripts.map(n => JSON.parse(text(n))).find(o => o['@type'] === 'Organization');
      assert.equal(organization.description, expected, lang + file);
      if (lang !== 'en') assert.notEqual(organization.description, english);
    }
  }
});

for (const lang of languages) {
  test(lang + ' static pages, links, metadata and quote path', () => {
    const urls = new Set();
    for (const route of routes) {
      const url = base(lang) + route;
      const html = load(url + 'index.html');
      const nodes = elements(parse(html));
      const tags = name => nodes.filter(n => n.tagName === name);
      assert.equal(attr(tags('html')[0], 'lang'), lang, url);
      assert.equal(tags('h1').length, 1, url);
      const title = text(tags('title')[0]);
      assert.ok(title && !urls.has(title), url);
      urls.add(title);
      const canonical = attr(tags('link').find(n => attr(n, 'rel') === 'canonical'), 'href');
      assert.equal(new URL(canonical).pathname, url);
      assert.equal(siteMap.includes('<loc>' + canonical + '</loc>'), !route.includes('/inquiry/'), url);
      const alternatives = tags('link').filter(n => attr(n,'hreflang'));
      for (const l of [...languages,'x-default']) {
        const a = alternatives.find(n => attr(n,'hreflang') === l);
        assert.equal(attr(a,'href'), new URL(base(l === 'x-default' ? 'en' : l) + route, canonical).href);
      }
      const links = tags('a').map(n => attr(n,'href')).filter(Boolean);
      for (const href of links.filter(h => h.startsWith('/'))) {
        const pathname = new URL(href,canonical).pathname;
        assert.ok(fs.existsSync(path.join(out, pathname, pathname.endsWith('/') ? 'index.html' : '')), href);
      }
      assert.ok(links.includes(base(lang) + '/news/'));
      for (const img of tags('img')) {
        const src = attr(img,'src');
        if (src?.startsWith('/')) assert.ok(fs.existsSync(path.join(out,src)), src);
      }
      if (route === '/contact/') {
        assert.equal(tags('option').length,8);
        assert.ok(links.includes(base(lang) + '/privacy/'));
        const form = tags('form').find(n => attr(n, 'class') === 'inquiry');
        const demo = tags('meta').some(n => attr(n,'name') === 'robots' && attr(n,'content').includes('nofollow'));
        assert.equal(attr(form,'action'),demo ? undefined : '/api/inquiry');
        assert.equal(elements(form).some(n => n.tagName === 'button' && attr(n,'type') === 'submit' && attr(n,'disabled') !== undefined), demo);
        if (lang !== 'en') {
          assert.ok(!html.includes('>Your name<'));
          const messages = JSON.parse(attr(form, 'data-messages'));
          assert.ok(messages['Enter your name.'] && messages['Enter your name.'] !== 'Enter your name.');
        }
      }
      if (route === '/privacy/' && lang !== 'en') assert.ok(!html.includes('>Who we are<'));
      if (news.includes(route)) {
        const article = tags('script').filter(n => attr(n,'type') === 'application/ld+json').map(n => JSON.parse(text(n))).find(o => o['@type'] === 'Article');
        assert.equal(article.headline,text(tags('h1')[0]));
        assert.equal(article.inLanguage,lang);
        assert.equal(article.mainEntityOfPage,canonical);
        const slug = route.split('/')[2];
        const data = JSON.parse(fs.readFileSync('src/data/news/' + slug + '.json', 'utf8'));
        assert.ok(links.includes(base(lang) + '/contact/?type=' + data.part));
        const src = new URL(article.image).pathname;
        assert.ok(tags('img').some(n => attr(n,'src') === src));
        if (data.image) assert.equal(src, data.image.src);
        assert.ok(tags('article').length);
      }
    }
  });
}
