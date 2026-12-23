/**
 * Limits for files attached to an inquiry. The Worker checks them again;
 * keep both in step (docs/api-inquiry.md).
 *
 * Owner, 19 Dec 2026: the site stays on the Workers Free plan (10 ms CPU per
 * request), so the form takes 2D drawings only, 5 MB in total. 3D models and
 * larger files go to the sales address by email (docs/handoff.md).
 */
export const MAX_FILES = 5;
export const MAX_FILE_MB = 5;
export const MAX_TOTAL_MB = 5;
export const EXTENSIONS = ['pdf', 'dxf', 'dwg', 'png', 'jpg', 'jpeg'] as const;
export const FORMATS = 'PDF, DXF, DWG, PNG or JPG';
/** 3D CAD formats: named in the message, so the visitor knows to email them. */
const MODELS = ['step', 'stp', 'iges', 'igs', 'stl', 'sldprt', 'sldasm', 'ipt', 'iam', 'x_t', 'x_b', '3dm', 'prt', 'catpart'];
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

/**
 * Splits newly chosen files into the ones that fit and a message for each one
 * that doesn't. `email` is the sales address, offered for what the form can't take.
 */
export function checkFiles(
  current: File[],
  added: File[],
  email = '',
  localize?: (key: string) => string,
): { accepted: File[]; errors: string[] } {
  const byEmail = (what: string) => (email ? ` Please email ${what} to ${email}.` : '');
  const accepted: File[] = [];
  const errors: string[] = [];
  let total = current.reduce((sum, f) => sum + f.size, 0);
  let over = 0;
  for (const file of added) {
    if ([...current, ...accepted].some((f) => sameFile(f, file))) continue;
    const ext = /\.([^.]+)$/.exec(file.name)?.[1].toLowerCase() ?? '';
    if (MODELS.includes(ext)) {
      errors.push(localize ? file.name + ' · ' + localize('3D models must be sent by email.') + ' ' + email :
        `${file.name}: 3D models can't be sent through this form.` +
          (byEmail('it') || ` Send a ${FORMATS} drawing instead.`),
      );
    } else if (!extensionOf(file.name)) {
      errors.push(localize ? file.name + ' · ' + localize('Unsupported file type.') + ' ' + FORMATS : `${file.name}: this format isn't accepted. Use ${FORMATS}.`);
    } else if (file.size === 0) {
      errors.push(localize ? file.name + ' · ' + localize('This file is empty.') : `${file.name}: this file is empty. Export it again, then add it.`);
    } else if (file.size > MAX_FILE_MB * MB) {
      errors.push(localize ? file.name + ' · ' + localize('File size limit exceeded.') + ' ' + MAX_FILE_MB + ' MB · ' + email :
        `${file.name} is ${formatSize(file.size)}, over the ${MAX_FILE_MB} MB limit.` +
          (byEmail('it') || ' Choose a smaller file.'),
      );
    } else if (current.length + accepted.length >= MAX_FILES) {
      over += 1;
    } else if (total + file.size > MAX_TOTAL_MB * MB) {
      errors.push(localize ? file.name + ' · ' + localize('Total size limit exceeded.') + ' ' + MAX_TOTAL_MB + ' MB · ' + email :
        `${file.name} wasn't added: your files would come to more than ${MAX_TOTAL_MB} MB in total. Remove a file` +
          (email ? `, or email your files to ${email}.` : ' first.'),
      );
    } else {
      accepted.push(file);
      total += file.size;
    }
  }
  if (over) {
    errors.push(localize ? localize('Too many files.') + ' ' + MAX_FILES + ' · +' + over :
      `You can attach up to ${MAX_FILES} files. ${over === 1 ? '1 file was' : `${over} files were`} not added.`,
    );
  }
  return { accepted, errors };
}
