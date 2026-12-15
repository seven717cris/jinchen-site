/** Messages and helpers shared by the file previews. */
export const FAILED =
  "This file can't be previewed. It may be damaged: check it and export it again. You can still send it.";
export const NOT_LOADED = "The preview didn't load. Your file is still attached and will be sent.";
export const TOO_SLOW = 'This file is too complex to preview here. It is still attached and will be sent.';

/** Thrown by a preview when the reason isn't a damaged file. */
export class PreviewNote extends Error {}

export interface PreviewContext {
  /** Where the picture goes. */
  host: HTMLElement;
  file: File;
  /** Aborted when the visitor removes the file. */
  signal: AbortSignal;
  /** Progress line; `share` is 0 to 1, or null when it can't be measured. */
  progress: (text: string, share: number | null) => void;
}

/**
 * Runs a worker until it answers, the time is up or the file is removed.
 * Replies of type 'failed' and 'not-loaded' end it with the matching message.
 */
export function runWorker<Reply extends { type: string }>(
  worker: Worker,
  data: ArrayBuffer,
  signal: AbortSignal,
  seconds: number,
  onReply: (reply: Reply, finish: () => void) => void,
): Promise<void> {
  return new Promise<void>((resolve, reject) => {
    const end = (settle: () => void) => {
      clearTimeout(timer);
      signal.removeEventListener('abort', onAbort);
      worker.terminate();
      settle();
    };
    const onAbort = () => end(() => reject(signal.reason));
    const timer = setTimeout(() => end(() => reject(new PreviewNote(TOO_SLOW))), seconds * 1000);
    if (signal.aborted) return onAbort();
    signal.addEventListener('abort', onAbort);
    worker.onmessage = (event: MessageEvent<Reply>) => {
      if (event.data.type === 'failed') end(() => reject(new Error(FAILED)));
      else if (event.data.type === 'not-loaded') end(() => reject(new PreviewNote(NOT_LOADED)));
      else onReply(event.data, () => end(resolve));
    };
    worker.onerror = () => end(() => reject(new PreviewNote(NOT_LOADED)));
    worker.postMessage(data, [data]);
  });
}
