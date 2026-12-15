import {
  MaxFileSizeExceededError, MaxHeaderSizeExceededError, MaxPartsExceededError,
  MaxTotalSizeExceededError, parseMultipartRequest, type MultipartPart,
} from '@remix-run/multipart-parser';
import type { FieldError, Inquiry } from './types';

const MB = 1024 * 1024;
const MAX_TOTAL = 50 * MB;
const MAX_FILE = 20 * MB;
const decoder = new TextDecoder();

export class Rejection extends Error {
  constructor(readonly status: number, readonly code: string, readonly errors: FieldError[]) {
    super(code);
  }
}

function tooLarge(): never {
  throw new Rejection(413, 'too_large', [{ field: 'files', message: 'Keep each file under 20 MB and the total within 50 MB.' }]);
}

function matchesHeader(ext: string, bytes: Uint8Array) {
  const starts = (...prefix: number[]) => prefix.every((v, i) => bytes[i] === v);
  switch (ext) {
    case 'png': return starts(137, 80, 78, 71, 13, 10, 26, 10);
    case 'jpg':
    case 'jpeg': return starts(255, 216, 255);
    case 'pdf': return starts(37, 80, 68, 70);
    case 'dwg': return starts(65, 67, 49, 48);
    case 'stp':
    case 'step': return decoder.decode(bytes).trimStart().startsWith('ISO-10303-21');
    case 'dxf': return /\bSECTION\b/i.test(decoder.decode(bytes));
    default: return false;
  }
}

// Only inspect the header. Keep chunks until the request has passed every gate.
function safeName(part: MultipartPart) {
  const leaf = (part.filename ?? '').normalize('NFKC').split(/[\\/]/).pop()!;
  const dot = leaf.lastIndexOf('.');
  if (dot < 1) return null;
  const ext = leaf.slice(dot + 1).toLowerCase();
  const header = new Uint8Array(Math.min(part.size, 4096));
  let offset = 0;
  for (const chunk of part.content) {
    const slice = chunk.subarray(0, header.length - offset);
    header.set(slice, offset);
    offset += slice.length;
    if (offset === header.length) break;
  }
  if (!matchesHeader(ext, header)) return null;
  const stem = leaf.slice(0, dot).replace(/[^\p{L}\p{N}_-]+/gu, '_').replace(/^_+|_+$/g, '');
  return (Array.from(stem).slice(0, 80).join('') || 'drawing') + '.' + ext;
}

export interface Upload {
  name: string;
  part: MultipartPart;
}

type Submission = {
  inquiry: Omit<Inquiry, 'id' | 'createdAt'>;
  token: string;
  uploads: Upload[];
};

export async function readSubmission(request: Request): Promise<Submission | null> {
  if (!/^multipart\/form-data\s*;/i.test(request.headers.get('content-type') ?? '')) {
    throw new Rejection(415, 'media_type', [{ field: 'form', message: 'Use multipart/form-data.' }]);
  }
  if (Number(request.headers.get('content-length')) > MAX_TOTAL + MB) tooLarge();

  const fields = new Map<string, string>();
  const products: string[] = [];
  const uploads: Upload[] = [];
  const errors: FieldError[] = [];
  const invalid = (field: string, message: string) => errors.push({ field, message });
  let total = 0;
  let count = 0;
  try {
    const parts = parseMultipartRequest(request, {
      maxFileSize: MAX_FILE, maxTotalSize: MAX_TOTAL + 65536, maxParts: 48, maxHeaderSize: 8192,
    });
    for await (const part of parts) {
      const field = part.name;
      if (field === 'website' && part.size) return null;
      if (field === 'files') {
        if (!part.filename && !part.size) continue; // Browser with no file selected.
        total += part.size;
        if (part.size > MAX_FILE || total > MAX_TOTAL) tooLarge();
        if (++count > 5) {
          if (count === 6) invalid('files', 'Attach up to five files.');
          continue;
        }
        const name = safeName(part);
        if (!name) invalid('files', 'Choose a PDF, DXF, STEP, STP, DWG, PNG or JPEG with matching contents.');
        else uploads.push({ name, part });
        continue;
      }
      if (!field || part.filename !== undefined) {
        invalid('files', 'Use the files field for drawings.');
        continue;
      }
      if (part.size > 32768) tooLarge();
      if (field === 'products') {
        if (part.text.trim()) products.push(part.text.trim());
        continue;
      }
      if (field === 'configs' && part.size > 8192) invalid('configs', 'Limit configurations to 8 KB.');
      if (fields.has(field)) invalid('form', 'Send each field only once.');
      fields.set(field, field === 'configs' ? part.text : part.text.trim());
    }
  } catch (err) {
    if (err instanceof Rejection) throw err;
    if (err instanceof MaxFileSizeExceededError || err instanceof MaxTotalSizeExceededError
      || err instanceof MaxHeaderSizeExceededError || err instanceof MaxPartsExceededError) tooLarge();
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
  return {
    inquiry: {
      name, email, message, company: get('company') || null, country: get('country') || null,
      products: [...new Set(products)], configs: get('configs') || null,
    },
    token: get('cf-turnstile-response'), uploads,
  };
}
