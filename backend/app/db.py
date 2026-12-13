import re
import secrets
import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path
from time import monotonic, sleep, time

from fastapi import HTTPException

from .api.models import ChatRequest, ChatResponse
from .auth.models import Credentials, Profile, Registration
from .auth.security import LOGIN_ATTEMPTS, LOGIN_WINDOW, SESSION_TTL, password_hash, token_hash


MIGRATIONS = Path(__file__).with_name("migrations")


def migrate(db: sqlite3.Connection, directory: Path = MIGRATIONS):
    files = sorted(directory.glob("*.sql"))
    if not files:
        raise RuntimeError("No SQLite migrations found")
    # Acquire the write lock before reading the version so simultaneous starts serialize.
    db.execute("BEGIN IMMEDIATE")
    current = db.execute("PRAGMA user_version").fetchone()[0]
    if current > len(files):
        raise RuntimeError("Database schema is newer than this backend")
    for version, path in enumerate(files, start=1):
        if not path.name.startswith(f"{version:03d}_"):
            raise RuntimeError(f"Expected migration {version:03d}, found {path.name}")
        if version <= current:
            continue
        # executescript implicitly commits pending transactions on supported Python versions.
        # Let SQLite distinguish statement endings from semicolons in strings and triggers.
        statement = ""
        for part in re.split(r"(?<=;)", path.read_text(encoding="utf-8")):
            statement += part
            if sqlite3.complete_statement(statement):
                db.execute(statement)
                statement = ""
        if statement.strip():
            db.execute(statement)
        db.execute(f"PRAGMA user_version = {version}")


class AccountStore:
    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            # Concurrent first opens can return SQLITE_BUSY immediately during the WAL switch.
            deadline = monotonic() + 5
            while True:
                try:
                    db.execute("PRAGMA journal_mode=WAL").fetchone()
                    break
                except sqlite3.OperationalError as error:
                    if (error.sqlite_errorcode & 0xff) != sqlite3.SQLITE_BUSY or monotonic() >= deadline:
                        raise
                    sleep(0.05)
            migrate(db)

    def available(self) -> bool:
        try:
            uri = self.path.resolve().as_uri() + "?mode=ro"
            with closing(sqlite3.connect(uri, uri=True, timeout=1)) as db:
                db.execute("SELECT id FROM farmers LIMIT 1").fetchone()
            return True
        except sqlite3.Error:
            return False

    @contextmanager
    def connect(self):
        with closing(sqlite3.connect(self.path, timeout=5)) as db:
            db.execute("PRAGMA foreign_keys=ON")
            db.row_factory = sqlite3.Row
            with db:
                yield db

    def register(self, form: Registration):
        salt = secrets.token_bytes(16)
        hashed = password_hash(form.password, salt)
        farmer = secrets.token_hex(16)
        try:
            with self.connect() as db:
                db.execute("INSERT INTO farmers (id, mobile, name, salt, password_hash, profile) VALUES (?, ?, ?, ?, ?, ?)",
                           (farmer, form.mobile, form.name, salt, hashed,
                            Profile(village=form.village, district=form.district, state=form.state,
                                    location=form.village or form.district,
                                    ui_language=form.ui_language,
                                    voice_language=form.voice_language).model_dump_json()))
        except sqlite3.IntegrityError as error:
            raise HTTPException(409, detail={"code": "account_exists"}) from error
        return self.create_login(farmer)

    def login(self, form: Credentials):
        now = int(time())
        with self.connect() as db:
            db.execute("DELETE FROM login_attempts WHERE expires_at <= ?", (now,))
            row = db.execute("SELECT attempts FROM login_attempts WHERE mobile = ?", (form.mobile,)).fetchone()
            if row and row["attempts"] >= LOGIN_ATTEMPTS:
                raise HTTPException(429, detail={"code": "login_limit"})
            db.execute("INSERT INTO login_attempts VALUES (?, 1, ?) "
                       "ON CONFLICT(mobile) DO UPDATE SET attempts = attempts + 1", (form.mobile, now + LOGIN_WINDOW))
            account = db.execute("SELECT id, salt, password_hash FROM farmers WHERE mobile = ?", (form.mobile,)).fetchone()
        candidate = password_hash(form.password, account["salt"] if account else b"\0" * 16)
        if not account or not secrets.compare_digest(candidate, account["password_hash"]):
            raise HTTPException(401, detail={"code": "login_failed"})
        with self.connect() as db:
            db.execute("DELETE FROM login_attempts WHERE mobile = ?", (form.mobile,))
        return self.create_login(account["id"])

    def guest(self, ui_language: str = "en"):
        farmer = secrets.token_hex(16)
        lang = ui_language if ui_language in ("mr", "hi", "en") else "en"
        demo = Profile(
            location="Nashik", village="Pimpalgaon Baswant", taluka="Niphad",
            district="Nashik", state="Maharashtra", lat=20.17, lon=73.98,
            crops="tomato, onion", voice_language=lang, ui_language=lang,
        )
        with self.connect() as db:
            db.execute(
                "INSERT INTO farmers (id, mobile, name, salt, password_hash, profile, is_guest) VALUES (?, ?, ?, ?, ?, ?, 1)",
                (farmer, f"guest-{farmer}", "Guest Farmer", b"", b"", demo.model_dump_json()),
            )
        return self.create_login(farmer)

    def reset_guests(self) -> int:
        with self.connect() as db:
            return db.execute("DELETE FROM farmers WHERE is_guest = 1").rowcount

    def create_login(self, farmer):
        token = secrets.token_urlsafe(32)
        now = int(time())
        with self.connect() as db:
            db.execute("DELETE FROM logins WHERE expires_at <= ?", (now,))
            db.execute("INSERT INTO logins VALUES (?, ?, ?)", (token_hash(token), farmer, now + SESSION_TTL))
        return token, farmer

    def user(self, token):
        if not token or len(token) != 43:
            return None
        with self.connect() as db:
            return db.execute(
                "SELECT farmers.id, name, mobile, profile, history_generation, is_guest FROM logins JOIN farmers ON farmer = farmers.id "
                "WHERE token_hash = ? AND expires_at > ?", (token_hash(token), int(time())),
            ).fetchone()

    def logout(self, token):
        if token and len(token) == 43:
            with self.connect() as db:
                db.execute("DELETE FROM logins WHERE token_hash = ?", (token_hash(token),))

    def profile(self, farmer, profile: Profile):
        with self.connect() as db:
            db.execute("UPDATE farmers SET profile = ? WHERE id = ?", (profile.model_dump_json(), farmer))

    def history(self, farmer, limit=20):
        with self.connect() as db:
            rows = db.execute("SELECT id, question, reply FROM turns WHERE farmer = ? ORDER BY id DESC LIMIT ?",
                              (farmer, limit)).fetchall()
        return [(row["id"], row["question"], ChatResponse.model_validate_json(row["reply"])) for row in reversed(rows)]

    def save(self, user, question: ChatRequest, reply: ChatResponse):
        # Replace the internal, account-scoped engine key before storing the public response.
        stored = reply.model_copy(update={"session_id": question.session_id})
        farmer = user["id"]
        with self.connect() as db:
            db.execute("INSERT INTO turns (farmer, question, reply) SELECT id, ?, ? FROM farmers "
                       "WHERE id = ? AND history_generation = ?",
                       (question.message, stored.model_dump_json(), farmer, user["history_generation"]))
            db.execute("DELETE FROM turns WHERE farmer = ? AND id NOT IN "
                       "(SELECT id FROM turns WHERE farmer = ? ORDER BY id DESC LIMIT 20)", (farmer, farmer))
        return stored

    def clear(self, farmer):
        with self.connect() as db:
            db.execute("UPDATE farmers SET history_generation = history_generation + 1 WHERE id = ?", (farmer,))
            db.execute("DELETE FROM turns WHERE farmer = ?", (farmer,))

    def cache_get(self, key: str) -> str | None:
        now = int(time())
        with self.connect() as db:
            row = db.execute("SELECT value_json, expires_at FROM tool_cache WHERE key = ?", (key,)).fetchone()
            if not row or row["expires_at"] <= now:
                if row:
                    db.execute("DELETE FROM tool_cache WHERE key = ?", (key,))
                return None
            return row["value_json"]

    def cache_set(self, key: str, value_json: str, ttl_seconds: int) -> None:
        with self.connect() as db:
            db.execute(
                "INSERT INTO tool_cache (key, value_json, expires_at) VALUES (?, ?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value_json = excluded.value_json, expires_at = excluded.expires_at",
                (key, value_json, int(time()) + ttl_seconds),
            )

    def ensure_conversation(self, farmer: str, conversation_id: int | None, title_seed: str) -> int:
        now = int(time())
        with self.connect() as db:
            if conversation_id is not None:
                row = db.execute("SELECT id FROM conversations WHERE id = ? AND farmer = ?", (conversation_id, farmer)).fetchone()
                if row:
                    db.execute("UPDATE conversations SET updated_at = ? WHERE id = ?", (now, conversation_id))
                    return int(row["id"])
            title = (title_seed.strip() or "New conversation")[:80]
            cur = db.execute(
                "INSERT INTO conversations (farmer, title, topic, created_at, updated_at) VALUES (?, ?, 'general', ?, ?)",
                (farmer, title, now, now),
            )
            return int(cur.lastrowid)

    def add_message(self, conversation_id: int, role: str, text: str, language: str,
                    image_path: str | None = None, answer_json: str | None = None) -> int:
        with self.connect() as db:
            cur = db.execute(
                "INSERT INTO messages (conversation_id, role, text, language, image_path, answer_json, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (conversation_id, role, text, language, image_path, answer_json, int(time())),
            )
            return int(cur.lastrowid)

    def recent_history(self, conversation_id: int, limit: int = 6) -> list[dict]:
        with self.connect() as db:
            rows = db.execute(
                "SELECT role, text FROM messages WHERE conversation_id = ? ORDER BY id DESC LIMIT ?",
                (conversation_id, limit),
            ).fetchall()
        return [{"role": r["role"], "content": r["text"]} for r in reversed(rows)]

    def list_conversations(self, farmer: str) -> list[dict]:
        with self.connect() as db:
            rows = db.execute(
                "SELECT c.id, c.title, c.topic, c.created_at, c.updated_at, "
                "(SELECT COUNT(*) FROM messages m WHERE m.conversation_id = c.id) AS message_count, "
                "(SELECT m.text FROM messages m WHERE m.conversation_id = c.id ORDER BY m.id DESC LIMIT 1) AS preview "
                "FROM conversations c WHERE c.farmer = ? ORDER BY c.updated_at DESC LIMIT 30",
                (farmer,),
            ).fetchall()
        return [dict(r) for r in rows]

    def get_conversation(self, farmer: str, conversation_id: int) -> list[dict] | None:
        with self.connect() as db:
            own = db.execute("SELECT id FROM conversations WHERE id = ? AND farmer = ?", (conversation_id, farmer)).fetchone()
            if not own:
                return None
            rows = db.execute(
                "SELECT id, role, text, language, image_path, answer_json, created_at "
                "FROM messages WHERE conversation_id = ? ORDER BY id ASC",
                (conversation_id,),
            ).fetchall()
        return [dict(r) for r in rows]

    def delete_conversations(self, farmer: str) -> None:
        with self.connect() as db:
            db.execute("DELETE FROM conversations WHERE farmer = ?", (farmer,))

    def owns_uploaded_image(self, farmer: str, filename: str) -> bool:
        with self.connect() as db:
            row = db.execute(
                "SELECT 1 FROM messages m "
                "JOIN conversations c ON c.id = m.conversation_id "
                "WHERE c.farmer = ? AND (m.image_path LIKE ? OR m.image_path LIKE ?) LIMIT 1",
                (farmer, f"%/{filename}", f"%\\{filename}"),
            ).fetchone()
        return row is not None

    def list_reminders(self, farmer: str) -> list[dict]:
        with self.connect() as db:
            rows = db.execute(
                "SELECT id, text, due_date, done, created_at FROM reminders "
                "WHERE farmer = ? ORDER BY done ASC, due_date ASC",
                (farmer,),
            ).fetchall()
        return [{"id": r["id"], "text": r["text"], "due_date": r["due_date"], "done": bool(r["done"]), "created_at": r["created_at"]} for r in rows]

    def create_reminder(self, farmer: str, text: str, due_date: str) -> dict:
        now = int(time())
        with self.connect() as db:
            cur = db.execute(
                "INSERT INTO reminders (farmer, text, due_date, done, created_at) VALUES (?, ?, ?, 0, ?)",
                (farmer, text, due_date, now),
            )
            rid = int(cur.lastrowid)
        return {"id": rid, "text": text, "due_date": due_date, "done": False, "created_at": now}

    def update_reminder(self, farmer: str, reminder_id: int, done: bool) -> dict | None:
        with self.connect() as db:
            cur = db.execute(
                "UPDATE reminders SET done = ? WHERE id = ? AND farmer = ?",
                (int(done), reminder_id, farmer),
            )
            if cur.rowcount == 0:
                return None
            r = db.execute("SELECT id, text, due_date, done, created_at FROM reminders WHERE id = ?", (reminder_id,)).fetchone()
        return {"id": r["id"], "text": r["text"], "due_date": r["due_date"], "done": bool(r["done"]), "created_at": r["created_at"]}
