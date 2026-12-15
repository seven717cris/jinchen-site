/**
 * Limits for files attached to an inquiry. The Worker checks them again;
 * keep both in step (docs/api-inquiry.md).
 */
export const MAX_FILES = 5;
export const MAX_FILE_MB = 20;
export const MAX_TOTAL_MB = 50;
export const EXTENSIONS = ['pdf', 'dxf', 'step', 'stp', 'dwg', 'png', 'jpg', 'jpeg'] as const;
export type Extension = (typeof EXTENSIONS)[number];

/** Value for the file input's `accept` attribute. */
export const ACCEPT = EXTENSIONS.map((e) => `.${e}`).join(',');

const MB = 1024 * 1024;

export const extensionOf = (name: string): Extension | null => {
  const ext = /\.([^.]+)$/.exec(name)?.[1].toLowerCase() ?? '';
  return (EXTENSIONS as readonly string[]).includes(ext) ? (ext as Extension) : null;
};

export const formatSize = (bytes: number) =>
  bytes >= MB ? `${(bytes / MB).toFixed(1)} MB` : `${Math.max(1, Math.round(bytes / 1024))} KB`;

const sameFile = (a: File, b: File) =>
  a.name === b.name && a.size === b.size && a.lastModified === b.lastModified;

/** Splits newly chosen files into the ones that fit and a message for each one that doesn't. */
export function checkFiles(current: File[], added: File[]): { accepted: File[]; errors: string[] } {
  const accepted: File[] = [];
  const errors: string[] = [];
  let total = current.reduce((sum, f) => sum + f.size, 0);
  let over = 0;
  for (const file of added) {
    if ([...current, ...accepted].some((f) => sameFile(f, file))) continue;
    if (!extensionOf(file.name)) {
      errors.push(`${file.name}: this format isn't accepted. Use PDF, DXF, STEP, STP, DWG, PNG or JPG.`);
    } else if (file.size === 0) {
      errors.push(`${file.name}: this file is empty. Export it again, then add it.`);
    } else if (file.size > MAX_FILE_MB * MB) {
      errors.push(`${file.name}: this file is over ${MAX_FILE_MB} MB. Choose a smaller file.`);
    } else if (current.length + accepted.length >= MAX_FILES) {
      over += 1;
    } else if (total + file.size > MAX_TOTAL_MB * MB) {
      errors.push(`${file.name}: your files would be over ${MAX_TOTAL_MB} MB in total. Remove one first.`);
    } else {
      accepted.push(file);
      total += file.size;
    }
  }
  if (over) {
    errors.push(
      `You can attach up to ${MAX_FILES} files. ${over === 1 ? '1 file was' : `${over} files were`} not added.`,
    );
  }
  return { accepted, errors };
}
