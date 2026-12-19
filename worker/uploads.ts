import { folder } from './links';
import type { StoredFile } from './types';

// Keep bounded views of the verified request until every field is valid.
// The entire 5 MiB budget fits one R2 put per file. No multipart staging.
export class UploadBatch {
  readonly files: StoredFile[] = [];
  private chunks: Uint8Array[][] = [];

  constructor(private bucket: R2Bucket, private id: string, private createdAt: string) {}

  stage(name: string, size: number, chunks: Uint8Array[]) {
    const key = folder(this.id, this.createdAt) + (this.files.length + 1) + '-' + name;
    this.files.push({ key, name, size });
    this.chunks.push(chunks);
  }

  async commit() {
    for (const [i, file] of this.files.entries()) {
      // R2 requires a known stream length. Start the reader and writer together.
      const { readable, writable } = new FixedLengthStream(file.size);
      const writer = writable.getWriter();
      const pump = async () => {
        for (const chunk of this.chunks[i]) await writer.write(chunk);
        await writer.close();
      };
      try {
        const [object] = await Promise.all([
          this.bucket.put(file.key, readable, { httpMetadata: { contentType: 'application/octet-stream' } }),
          pump(),
        ]);
        if (!object) throw new Error('R2 put failed');
      } catch (err) {
        void writer.abort().catch(() => {});
        throw err;
      }
    }
  }
}
