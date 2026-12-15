declare module 'occt-import-js' {
  interface Mesh {
    name: string;
    attributes: { position: { array: number[] }; normal?: { array: number[] } };
    index: { array: number[] };
  }
  interface Occt {
    ReadStepFile(
      content: Uint8Array,
      params: Record<string, unknown> | null,
    ): { success: true; meshes: Mesh[] } | { success: false };
  }
  export default function occtimportjs(options?: Record<string, unknown>): Promise<Occt>;
}
