interface ImportMetaEnv {
  /** "true" for preview builds: shows the preview banner, adds noindex, disables form submission. */
  readonly PUBLIC_PREVIEW?: string;
  /** Cloudflare Turnstile site key. When missing, the widget is not rendered. */
  readonly PUBLIC_TURNSTILE_SITE_KEY?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
