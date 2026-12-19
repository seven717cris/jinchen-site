import { collect, LimitExceeded, multipart } from './multipart';
import type { UploadBatch } from './uploads';
import type { FieldError, Inquiry } from './types';

const MB = 1024 * 1024;
const MAX_TOTAL = 5 * MB; // Also the single-file ceiling.
const MAX_BODY = MAX_TOTAL + 128 * 1024; // Allow form fields and multipart framing.
const decoder = new TextDecoder();

export class Rejection extends Error {
  constructor(readonly status: number, readonly code: string, readonly errors: FieldError[]) {
    super(code);
  }
}

function tooLarge(): never {
  throw new Rejection(413, 'too_large', [{ field: 'files', message: 'Attach up to 5 MB in total.' }]);
}

function matchesHeader(ext: string, bytes: Uint8Array) {
  const starts = (...prefix: number[]) => prefix.every((v, i) => bytes[i] === v);
  switch (ext) {
    case 'png': return starts(137, 80, 78, 71, 13, 10, 26, 10);
    case 'jpg':
    case 'jpeg': return starts(255, 216, 255);
    case 'pdf': return starts(37, 80, 68, 70);
    case 'dwg': return starts(65, 67, 49, 48);
    case 'dxf': return /\bSECTION\b/i.test(decoder.decode(bytes));
    default: return false;
  }
}

function safeName(filename: string, header: Uint8Array) {
  const leaf = filename.normalize('NFKC').split(/[\\/]/).pop()!;
  const dot = leaf.lastIndexOf('.');
  if (dot < 1) return null;
  const ext = leaf.slice(dot + 1).toLowerCase();
  if (!matchesHeader(ext, header)) return null;
  const stem = leaf.slice(0, dot).replace(/[^\p{L}\p{N}_-]+/gu, '_').replace(/^_+|_+$/g, '');
  return (Array.from(stem).slice(0, 80).join('') || 'drawing') + '.' + ext;
}

type Submission = Omit<Inquiry, 'id' | 'createdAt'>;

export async function readSubmission(request: Request, uploads: UploadBatch,
  authorize: (token: string) => Promise<void>): Promise<Submission | null> {
  if (!/^multipart\/form-data\s*;/i.test(request.headers.get('content-type') ?? '')) {
    throw new Rejection(415, 'media_type', [{ field: 'form', message: 'Use multipart/form-data.' }]);
  }
  if (Number(request.headers.get('content-length')) > MAX_BODY) tooLarge();

  const fields = new Map<string, string>();
  const products: string[] = [];
  const errors: FieldError[] = [];
  const invalid = (field: string, message: string) => errors.push({ field, message });
  let total = 0;
  let authorized = false;
  async function checkAccess() {
    if (authorized) return;
    try {
      await authorize(fields.get('cf-turnstile-response') ?? '');
      authorized = true;
    } catch (err) {
      if (err instanceof Rejection) throw err;
      throw new Rejection(500, 'server', [{ field: 'form', message: 'Verification unavailable. Try again.' }]);
    }
  }
  function rejectFile(message: string): never {
    throw new Rejection(400, 'validation', [{ field: 'files', message }]);
  }
  try {
    for await (const { field, filename, body } of multipart(request, MAX_BODY)) {
      if (field === 'files') {
        // Never advance the file iterator before Siteverify and the D1 quota.
        await checkAccess();
        if (uploads.files.length >= 5) rejectFile('Attach up to five files.');
        const chunks: Uint8Array[] = [];
        const header = new Uint8Array(4096);
        let offset = 0;
        let size = 0;
        const invalidFile = 'Choose a PDF, DXF, DWG, PNG or JPEG with matching contents.';
        let name: string | null = null;
        for await (const chunk of body) {
          total += chunk.length;
          if (total > MAX_TOTAL) tooLarge();
          size += chunk.length;
          if (offset < header.length) {
            const slice = chunk.subarray(0, header.length - offset);
            header.set(slice, offset);
            offset += slice.length;
            if (offset === header.length) {
              name = safeName(filename ?? '', header);
              if (!name) rejectFile(invalidFile);
            }
          }
          chunks.push(chunk);
        }
        if (!filename && !size) continue;
        name ??= safeName(filename ?? '', header.subarray(0, offset));
        if (!name) rejectFile(invalidFile);
        uploads.stage(name, size, chunks);
        continue;
      }
      if (!field || filename !== undefined) rejectFile('Use the files field for drawings.');
      const bytes = await collect(body, 32768);
      if (field === 'website' && bytes.length) return null;
      const text = decoder.decode(bytes);
      if (field === 'products') {
        if (text.trim()) products.push(text.trim());
        continue;
      }
      if (field === 'configs' && bytes.length > 8192) invalid('configs', 'Limit configurations to 8 KB.');
      if (fields.has(field)) invalid('form', 'Send each field only once.');
      fields.set(field, field === 'configs' ? text : text.trim());
    }
  } catch (err) {
    if (err instanceof Rejection) throw err;
    if (err instanceof LimitExceeded) tooLarge();
    throw new Rejection(400, 'validation', [{ field: 'form', message: 'Send a complete multipart form.' }]);
  }
  const get = (field: string) => fields.get(field) || '';
  const name = get('name');
  const email = get('email');
  let message = get('message');
  if (!name || name.length > 100) invalid('name', 'Enter your name in 1 to 100 characters.');
  if (email.length > 254 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) invalid('email', 'Enter a valid email address.');
  if (message.length < 10 || message.length > 5000) invalid('message', 'Use 10 to 5000 characters.');
  for (const [field, max] of Object.entries({ company: 150, country: 80, phone: 40, quantity: 200 })) {
    if (get(field).length > max) invalid(field, 'Use at most ' + max + ' characters.');
  }
  if (fields.has('consent') && get('consent') !== 'true') invalid('consent', 'Tick the box so we can reply.');
  if (products.length > 20 || products.some((id) => !/^[a-z0-9-]{1,64}$/.test(id))) {
    invalid('products', 'Choose a listed part type or leave it blank.');
  }
  if (errors.length) throw new Rejection(400, 'validation', errors);

  // Preserve optional fields from the existing browser form without new D1 columns.
  if (get('phone')) message += '\nPhone: ' + get('phone');
  if (get('quantity')) message += '\nQuantity: ' + get('quantity');
  await checkAccess();
  return {
    name, email, message, company: get('company') || null, country: get('country') || null,
    products: [...new Set(products)], configs: get('configs') || null,
  };
}
