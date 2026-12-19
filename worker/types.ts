export interface Env {
  ASSETS: Fetcher;
  DB: D1Database;
  FILES: R2Bucket;
  NOTIFIER: 'graph' | 'console';
  TURNSTILE_SECRET_KEY?: string;
  FILE_LINK_SECRET: string;
  SITE_URL?: string;
  INQUIRY_TO?: string;
  GRAPH_TENANT_ID?: string;
  GRAPH_CLIENT_ID?: string;
  GRAPH_CLIENT_SECRET?: string;
  GRAPH_SENDER?: string;
}

export interface Inquiry {
  id: string;
  createdAt: string;
  name: string;
  email: string;
  company: string | null;
  country: string | null;
  message: string;
  products: string[];
  configs: string | null;
}

export interface StoredFile {
  key: string;
  name: string;
  size: number;
}

export interface FieldError {
  field: string;
  message: string;
}
