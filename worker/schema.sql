CREATE TABLE IF NOT EXISTS inquiries (
  id TEXT PRIMARY KEY,
  created_at TEXT NOT NULL,
  name TEXT NOT NULL,
  email TEXT NOT NULL,
  company TEXT,
  country TEXT,
  message TEXT NOT NULL,
  products TEXT NOT NULL DEFAULT '[]',
  configs_json TEXT,
  files_json TEXT NOT NULL DEFAULT '[]',
  ip_hash TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'pending'
);
CREATE INDEX IF NOT EXISTS inquiries_with_files ON inquiries(created_at) WHERE files_json <> '[]';

-- One conditional insert reserves a slot before any upload, including concurrent submissions.
CREATE TABLE IF NOT EXISTS inquiry_slots (
  id TEXT PRIMARY KEY,
  ip_hash TEXT NOT NULL,
  created_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS slots_ip_time ON inquiry_slots(ip_hash, created_at);
CREATE INDEX IF NOT EXISTS slots_time ON inquiry_slots(created_at);
