ALTER TABLE farmers ADD COLUMN is_guest INTEGER NOT NULL DEFAULT 0;

CREATE TABLE IF NOT EXISTS conversations (
    id INTEGER PRIMARY KEY,
    farmer TEXT NOT NULL REFERENCES farmers(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    topic TEXT NOT NULL DEFAULT 'general',
    created_at INTEGER NOT NULL,
    updated_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS farmer_conversations ON conversations (farmer, updated_at DESC);

CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY,
    conversation_id INTEGER NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    role TEXT NOT NULL,
    text TEXT NOT NULL,
    language TEXT NOT NULL,
    image_path TEXT,
    answer_json TEXT,
    created_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS conversation_messages ON messages (conversation_id, id ASC);

CREATE TABLE IF NOT EXISTS reminders (
    id INTEGER PRIMARY KEY,
    farmer TEXT NOT NULL REFERENCES farmers(id) ON DELETE CASCADE,
    text TEXT NOT NULL,
    due_date TEXT NOT NULL,
    done INTEGER NOT NULL DEFAULT 0,
    created_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS farmer_reminders ON reminders (farmer, done, due_date);

CREATE TABLE IF NOT EXISTS tool_cache (
    key TEXT PRIMARY KEY,
    value_json TEXT NOT NULL,
    expires_at INTEGER NOT NULL
);
