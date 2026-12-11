CREATE TABLE IF NOT EXISTS farmers (
    id TEXT PRIMARY KEY,
    mobile TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    salt BLOB NOT NULL,
    password_hash BLOB NOT NULL,
    profile TEXT NOT NULL,
    history_generation INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS logins (
    token_hash BLOB PRIMARY KEY,
    farmer TEXT NOT NULL REFERENCES farmers(id) ON DELETE CASCADE,
    expires_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS login_attempts (
    mobile TEXT PRIMARY KEY,
    attempts INTEGER NOT NULL,
    expires_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS turns (
    id INTEGER PRIMARY KEY,
    farmer TEXT NOT NULL REFERENCES farmers(id) ON DELETE CASCADE,
    question TEXT NOT NULL,
    reply TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS farmer_turns ON turns (farmer, id DESC);
