import { folder } from './links';
import type { StoredFile } from './types';

const CHUNK = 64 * 1024;
const BLOCK = 5 * 1024 * 1024;

// R2 needs a known byte count even for streams. Drain one bounded part at a
// time, releasing each 64 KiB chunk as the R2 consumer pulls it.
function stream(chunks: Uint8Array[], size: number) {
  const source = new ReadableStream<Uint8Array>({
    pull(controller) {
      const next = chunks.shift();
      if (next) controller.enqueue(next);
      else controller.close();
    },
  });
  return source.pipeThrough(new FixedLengthStream(size));
}

const metadata = { httpMetadata: { contentType: 'application/octet-stream' } };
export class StorageError extends Error {}

export class UploadBatch {
  readonly files: StoredFile[] = [];
  private pending: { upload: R2MultipartUpload; parts: R2UploadedPart[] }[] = [];
  private small: { key: string; data: Uint8Array }[] = [];

  constructor(private bucket: R2Bucket, private id: string, private createdAt: string) {}

  async stage(name: string, body: AsyncIterable<Uint8Array>) {
    const key = folder(this.id, this.createdAt) + (this.files.length + 1) + '-' + name;
    const file = { key, name, size: 0 };
    this.files.push(file);
    const chunks: Uint8Array[] = [];
    let buffer = new Uint8Array(CHUNK);
    let used = 0;
    let upload: R2MultipartUpload | undefined;
    const parts: R2UploadedPart[] = [];
    const flush = async () => {
      try {
        if (!upload) {
          upload = await this.bucket.createMultipartUpload(key, metadata);
          this.pending.push({ upload, parts });
        }
        const length = (chunks.length - 1) * CHUNK + chunks[chunks.length - 1].length;
        parts.push(await upload.uploadPart(parts.length + 1, stream(chunks, length)));
      } catch { throw new StorageError(); }
    };
    for await (const chunk of body) {
      file.size += chunk.length;
      let pos = 0;
      while (pos < chunk.length) {
        const count = Math.min(chunk.length - pos, buffer.length - used);
        buffer.set(chunk.subarray(pos, pos + count), used);
        used += count;
        pos += count;
        if (used === CHUNK) {
          chunks.push(buffer);
          if (chunks.length * CHUNK === BLOCK) await flush();
          buffer = new Uint8Array(CHUNK);
          used = 0;
        }
      }
    }
    // Small drawings stay bounded at 64 KiB each. No object is visible until
    // the entire form, Turnstile and quota have been validated.
    if (used) chunks.push(buffer.subarray(0, used));
    if (!upload && chunks.length === 1) this.small.push({ key, data: chunks[0] });
    else if (chunks.length) await flush();
  }

  async commit() {
    for (const { key, data } of this.small) {
      if (!await this.bucket.put(key, stream([data], data.length), metadata)) throw new StorageError();
    }
    while (this.pending.length) {
      const { upload, parts } = this.pending[0];
      await upload.complete(parts);
      this.pending.shift();
    }
  }

  async abort() {
    const results = await Promise.allSettled(this.pending.map(({ upload }) => upload.abort()));
    if (results.some((item) => item.status === 'rejected')) console.error('Upload abort failed', this.id);
  }
}
