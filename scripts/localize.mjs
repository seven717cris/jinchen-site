import { parse, serialize } from 'parse5';
import { readFileSync, mkdirSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { localPath, translations } from '../src/i18n/languages.mjs';

const read = file => JSON.parse(readFileSync(new URL('../src/' + file, import.meta.url), 'utf8'));
const attr = (node, name) => node.attrs?.find(a => a.name === name)?.value;
function set(node, name, value) {
  const a = node.attrs.find(a => a.name === name);
  if (a) a.value = value;
  else node.attrs.push({name,value});
}
const normalized = s => s.trim().replace(/\s+/g, ' ');
const content = node => node.value ?? node.childNodes.map(content).join('');
const child = (el, name) => el.childNodes.find(c => c.tagName === name);
const replaceText = (node, value) => {
  node.childNodes = [{nodeName:'#text',value,parentNode:node}];
};

export function dictionary(code) {
  const main = read('i18n/' + code + '.json');
  const news = read('data/news/locales/' + code + '.json');
  for (const [key, value] of Object.entries(news)) {
    if (Object.hasOwn(main, key) || typeof value !== 'string' || !value.trim()) {
      throw Error('Invalid or conflicting news translation in ' + code + ' for ' + key);
    }
  }
  return { ...main, ...news };
}

// Transform only the rendered document. Script, style, SVG, data attributes,
// URLs of assets, form names, API endpoints and product IDs stay untouched.
export function localize(source, code, dict, site) {
  const root = parse(source, { scriptingEnabled:false });
  const absent = new Set();
  const translate = value => {
    const original = normalized(value);
    const key = original.replace(/ \| JINCHEN$/, '');
    if (!/[a-z]/i.test(key) || key === 'm²' || key === 'JINCHEN' ||
        key === 'sales@jinchenindustrial.com' || key === 'Nanjing JINCHEN Import & Export Co., Ltd.' ||
        /^© \d{4} Nanjing JINCHEN /.test(key)) return value;
    const result = dict[key];
    if (typeof result !== 'string' || !result.trim()) {
      absent.add(key);
      return value;
    }
    return value.replace(value.trim(), () => result + original.slice(key.length));
  };
  const link = value => {
    const url = new URL(value, site);
    if (url.origin === new URL(site).origin && (url.pathname.endsWith('/') || url.pathname === '/404.html')) {
      url.pathname = localPath(code,url.pathname);
    }
    return url.href;
  };
  function metadata(obj) {
    if (obj === null || typeof obj !== 'object') return;
    for (const [k,v] of Object.entries(obj)) {
      if (typeof v === 'object') metadata(v);
      else if (typeof v === 'string') {
        if (['url','item','mainEntityOfPage'].includes(k)) obj[k] = link(v);
        else if (k === 'inLanguage') obj[k] = code;
        else if (['headline','name','text','description'].includes(k)) {
          obj[k] = translate(v);
        }
      }
    }
  }
  function visit(node) {
    const tag = node.tagName;
    if (node.nodeName === '#text') {
      node.value = translate(node.value);
      return;
    }
    if (tag === 'script') {
      if (attr(node,'type') === 'application/ld+json') {
        const obj = JSON.parse(content(node));
        metadata(obj);
        replaceText(node,JSON.stringify(obj).replaceAll('<','\\u003c'));
      }
      return;
    }
    if (['style','svg','template'].includes(tag)) return;
    if (tag === 'html') set(node,'lang',code);
    if (tag === 'details' && attr(node,'data-language-menu') !== undefined) {
      const summary = child(node,'summary');
      const nav = child(node,'nav');
      const links = nav.childNodes.filter(c => c.tagName === 'a');
      const current = links.find(a => attr(a,'data-locale') === code);
      for (const a of links) a.attrs = a.attrs.filter(a => a.name !== 'aria-current');
      set(current,'aria-current','page');
      set(child(summary,'img'),'src',attr(child(current,'img'),'src'));
      replaceText(child(summary,'span'),code.toUpperCase());
      set(summary,'aria-label',translate('Language'));
      set(nav,'aria-label',translate('Language'));
      return;
    }
    if (tag === 'meta') {
      const field = attr(node,'property') ?? attr(node,'name');
      if (['description','og:description','og:title'].includes(field)) set(node,'content',translate(attr(node,'content')));
      if (field === 'og:url') set(node,'content',link(attr(node,'content')));
    }
    if (tag === 'link' && attr(node,'rel') === 'canonical') set(node,'href',link(attr(node,'href')));
    if (tag === 'a' && /^\/(?!\/)/.test(attr(node,'href') ?? '')) set(node,'href',localPath(code,attr(node,'href')));
    for (const key of ['alt','aria-label','placeholder','title']) {
      const value = attr(node,key);
      if (value) set(node,key,translate(value));
    }
    if (attr(node, 'data-study') !== undefined) {
      set(node,'data-steel',translate('Steel'));
      set(node,'data-drawing',translate('Drawing'));
    }
    if (tag === 'form' && attr(node,'class') === 'inquiry') {
      set(node, 'data-sent', localPath(code, attr(node, 'data-sent')));
      const messages = Object.fromEntries(formMessages.map(k => [k,translate(k)]));
      set(node,'data-messages',JSON.stringify(messages));
    }
    if (attr(node,'class') === 'cf-turnstile') set(node,'data-language',code);
    // Translate the complete product name even when an English hyphen is wrapped.
    if (['h2','h3'].includes(tag) && node.childNodes.some(c => attr(c,'class') === 'hyphen' ||
        (c.tagName === 'span' && content(c).includes('-'))) && dict[normalized(content(node))]) {
      replaceText(node, translate(content(node)));
      return;
    }
    node.childNodes?.forEach(visit);
  }
  visit(root);
  if (absent.size) throw new Error('Missing ' + code + ' translations: ' + [...absent].join(' | '));
  return serialize(root);
}

const formMessages = [
  '3D models must be sent by email.',
  'Unsupported file type.',
  'This file is empty.',
  'File size limit exceeded.',
  'Total size limit exceeded.',
  'Too many files.',
  'The preview omits hatching and may use different fonts.',
  'Enter your name.', 'Enter your email address.', 'Enter an email address like name@company.com.',
  'Describe what you need in at least 10 characters.', 'Tick the box so we can reply to you.',
  'Check the highlighted fields.', 'Sending…', 'Sending files…', 'Inquiry sent.',
  'Complete the spam check and try again.', "The spam check hasn't loaded. Wait a moment and try again.",
  'The spam check expired. Complete it again and retry.', 'Your files are too large to send. Remove one, then send again.',
  'Your inquiry was not sent. Try again, or email', 'Too many inquiries from this connection. Email',
  'Remove','Preview of','Reading the drawing…',"File added. DWG files can't be previewed online. Our engineer will open it directly.",
  'PDF preview, starting at page 1.', "File added. This browser can't show PDFs on the page.", 'Image', 'pixels',
  'Check the file type, size and number of attachments.', 'This file cannot be previewed.', 'Reload the page or email',
  'File added.', 'File removed.', 'Please check this field.', 'Drawing preview', 'Upload failed.', 'Attached files',
];

// Run before the sitemap integration. Each generated file is a static page,
// including privacy, quote results and the localized 404 fallback.
export function localizedPages(site, localizedUrls) {
  return {
    name: 'jinchen-language-pages',
    hooks: {
      'astro:build:done': ({ dir, pages, logger }) => {
        const out = fileURLToPath(dir);
        localizedUrls.length = 0;
        for (const {code} of translations) {
          const dict = dictionary(code);
          for (const page of pages) {
            const route = page.pathname.replace(/^\//, '');
            const error = /^404(?:\.html|\/)?$/.test(route);
            const file = error ? '404.html' : join(route,'index.html');
            const source = readFileSync(join(out,file),'utf8');
            if (!source.includes('data-language-menu')) continue;
            const dest = join(out,code,file);
            mkdirSync(dirname(dest), {recursive:true});
            writeFileSync(dest,localize(source,code,dict,site));
            if (!error) localizedUrls.push(new URL('/' + code + '/' + route, site).href);
          }
          logger.info('Generated ' + code);
        }
      },
    },
  };
}
