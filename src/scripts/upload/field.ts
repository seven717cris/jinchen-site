/**
 * Turns the plain file input of the inquiry form into a drop area with a
 * list and local previews. Nothing is uploaded until the form is sent: the
 * chosen files stay in the input itself, so the form posts them as `files`
 * with or without this script.
 */
import { msg, translated } from '../messages';
import { checkFiles, extensionOf, formatSize, MAX_FILES } from './rules';
import { FAILED, NOT_LOADED, PreviewNote, type PreviewContext } from './shared';

interface Item {
  file: File;
  row: HTMLLIElement;
  abort: AbortController;
}

export function setUpFileField(root: HTMLElement) {
  const input = root.querySelector<HTMLInputElement>('input[type="file"]')!;
  const zone = root.querySelector<HTMLElement>('.up-zone')!;
  const list = root.querySelector<HTMLUListElement>('.up-list')!;
  const error = root.querySelector<HTMLElement>('#e-files')!;
  const live = root.querySelector<HTMLElement>('.up-live')!;
  const email = root.dataset.email ?? '';
  let items: Item[] = [];

  const announce = (text: string) => (live.textContent = text);
  const sync = () => {
    const transfer = new DataTransfer();
    items.forEach((item) => transfer.items.add(item.file));
    input.files = transfer.files;
  };
  const showErrors = (messages: string[]) => {
    error.hidden = false;
    error.replaceChildren(
      ...messages.map((message) => {
        const line = document.createElement('span');
        line.textContent = message;
        return line;
      }),
    );
    if (messages.length) input.setAttribute('aria-invalid', 'true');
    else input.removeAttribute('aria-invalid');
  };

  const remove = (item: Item) => {
    const at = items.indexOf(item);
    item.abort.abort();
    item.row.remove();
    items = items.filter((i) => i !== item);
    list.hidden = items.length === 0;
    sync();
    showErrors([]);
    announce(translated ? `${item.file.name} ${msg('File removed.')} ${count()}` : `${item.file.name} removed. ${count()}`);
    const next = items[Math.min(at, items.length - 1)]?.row.querySelector<HTMLElement>('.up-remove');
    (next ?? input).focus();
  };
  const count = () => translated ? `${msg('Attached files')} ${items.length}/${MAX_FILES}` : `${items.length} of ${MAX_FILES} files attached.`;

  const add = (files: File[]) => {
    const { accepted, errors } = checkFiles(items.map((i) => i.file), files, email, translated ? msg : undefined);
    const added = accepted.map((file): Item => {
      const item: Item = { file, row: document.createElement('li'), abort: new AbortController() };
      buildRow(item, () => remove(item), announce);
      return item;
    });
    items.push(...added);
    list.append(...added.map((i) => i.row));
    list.hidden = items.length === 0;
    sync();
    showErrors(errors);
    if (added.length) announce(translated ? `${msg('File added.')} ${count()}` : `${added.map((i) => i.file.name).join(', ')} added. ${count()}`);
  };

  input.addEventListener('change', () => add(Array.from(input.files ?? [])));
  // Space opens the file dialog everywhere; Enter doesn't in every browser.
  input.addEventListener('keydown', (event) => {
    if (event.key !== 'Enter') return;
    event.preventDefault();
    input.click();
  });

  // Files dropped beside the area must not replace the page.
  const hasFiles = (event: DragEvent) => event.dataTransfer?.types.includes('Files');
  for (const type of ['dragover', 'drop'] as const) {
    addEventListener(type, (event) => {
      if (hasFiles(event)) event.preventDefault();
    });
  }
  let depth = 0;
  const over = (on: boolean) => zone.toggleAttribute('data-over', on);
  zone.addEventListener('dragenter', (event) => {
    if (!hasFiles(event)) return;
    depth++;
    over(true);
  });
  zone.addEventListener('dragleave', (event) => {
    if (!hasFiles(event)) return;
    depth = Math.max(0, depth - 1);
    over(depth > 0);
  });
  zone.addEventListener('drop', (event) => {
    depth = 0;
    over(false);
    if (!hasFiles(event)) return;
    event.preventDefault();
    add(Array.from(event.dataTransfer!.files));
  });

  root.dataset.ready = '';
  // Some browsers keep the chosen files when the page is reloaded.
  if (input.files?.length) add(Array.from(input.files));
}

function buildRow({ file, row, abort }: Item, onRemove: () => void, announce: (text: string) => void) {
  const el = <K extends keyof HTMLElementTagNameMap>(tag: K, className: string, text = '') => {
    const node = document.createElement(tag);
    node.className = className;
    node.textContent = text;
    return node;
  };
  const extension = extensionOf(file.name)!;
  row.className = 'up-item';
  const head = el('div', 'up-head');
  const name = el('span', 'up-name', file.name);
  const size = el('span', 'up-size', `${extension.toUpperCase()}, ${formatSize(file.size)}`);
  const button = el('button', 'up-remove', msg('Remove'));
  button.type = 'button';
  button.setAttribute('aria-label', `${msg('Remove')} ${file.name}`);
  button.addEventListener('click', onRemove);
  head.append(name, size, button);
  const host = el('div', 'up-view');
  host.dataset.kind = extension;
  const bar = el('progress', 'up-progress');
  bar.setAttribute('aria-label', `${msg('Preview of')} ${file.name}`);
  bar.hidden = true;
  const note = el('p', 'up-note');
  row.append(head, host, bar, note);

  const context: PreviewContext = {
    host,
    file,
    signal: abort.signal,
    progress: (text, share) => {
      note.textContent = share === null ? msg(text) : `${msg(text)} ${Math.round(share * 100)}%`;
      bar.hidden = false;
      if (share === null) bar.removeAttribute('value');
      else bar.value = share;
    },
  };
  preview(extension, context)
    .then((text) => {
      note.textContent = msg(text);
    })
    .catch((reason: unknown) => {
      if (abort.signal.aborted) return;
      host.replaceChildren();
      note.textContent = translated ? msg('This file cannot be previewed.') + ' ' + msg('File added.')
        : reason instanceof PreviewNote ? reason.message : FAILED;
      row.dataset.failed = '';
    })
    .finally(() => {
      bar.remove();
      if (!abort.signal.aborted) announce(`${file.name}: ${note.textContent}`);
    });
}

async function preview(extension: string, context: PreviewContext): Promise<string> {
  // The DXF reader is a separate file, fetched only here.
  const load = <T>(module: Promise<T>) =>
    module.catch(() => {
      throw new PreviewNote(NOT_LOADED);
    });
  switch (extension) {
    case 'dxf': {
      context.progress('Reading the drawing…', null);
      const { dxfPreview } = await load(import('./dxf'));
      return dxfPreview(context);
    }
    case 'pdf':
      return pdfPreview(context);
    case 'dwg':
      return "File added. DWG files can't be previewed online. Our engineer will open it directly.";
    default:
      return imagePreview(context);
  }
}

/** A blob URL that lives as long as the file is in the list. */
function localUrl({ file, signal }: PreviewContext, type: string) {
  const url = URL.createObjectURL(new Blob([file], { type }));
  signal.addEventListener('abort', () => URL.revokeObjectURL(url));
  return url;
}

async function pdfPreview(context: PreviewContext): Promise<string> {
  const { file, host } = context;
  const start = await file.slice(0, 1024).text();
  if (!start.includes('%PDF-')) throw new Error(FAILED);
  if (!navigator.pdfViewerEnabled) return "File added. This browser can't show PDFs on the page.";
  const frame = document.createElement('iframe');
  frame.title = `${msg('Preview of')} ${file.name}`;
  frame.src = `${localUrl(context, 'application/pdf')}#page=1&toolbar=0&navpanes=0&view=FitH`;
  host.append(frame);
  return 'PDF preview, starting at page 1.';
}

async function imagePreview(context: PreviewContext): Promise<string> {
  const { file, host } = context;
  const image = new Image();
  image.alt = `${msg('Preview of')} ${file.name}`;
  image.src = localUrl(context, /\.png$/i.test(file.name) ? 'image/png' : 'image/jpeg');
  await image.decode().catch(() => {
    throw new Error(FAILED);
  });
  host.append(image);
  return `${msg('Image')}, ${image.naturalWidth} × ${image.naturalHeight} ${msg('pixels')}.`;
}
