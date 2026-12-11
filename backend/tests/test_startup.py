import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from threading import Barrier

import pytest
from fastapi.testclient import TestClient

from backend.app.config import AppSettings, Settings
from backend.app.db import MIGRATIONS, AccountStore, migrate
from backend.app.main import app


def test_dotenv_and_process_precedence(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("KISAN_MODE", raising=False)
    monkeypatch.delenv("KISAN_WHISPER", raising=False)
    (tmp_path / ".env").write_text("KISAN_MODE=ai\nKISAN_WHISPER=tiny\n", encoding="utf-8-sig")
    assert AppSettings().mode == "ai"
    assert Settings.from_env().whisper == "tiny"
    monkeypatch.setenv("KISAN_MODE", "default")
    monkeypatch.setenv("KISAN_WHISPER", "base")
    assert AppSettings().mode == "default"
    assert Settings.from_env().whisper == "base"


def test_unversioned_account_survives_migration_and_restart(tmp_path):
    path = tmp_path / "old.sqlite3"
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript((MIGRATIONS / "001_accounts.sql").read_text(encoding="utf-8"))
        db.execute("INSERT INTO farmers (id,mobile,name,salt,password_hash,profile) VALUES (?,?,?,?,?,?)",
                   ("farmer-1", "9000000000", "Test farmer", b"salt", b"hash", "{}"))
    for _ in range(2):
        with AccountStore(path).connect() as db:
            assert db.execute("PRAGMA user_version").fetchone()[0] == 1
            assert db.execute("SELECT name FROM farmers").fetchone()[0] == "Test farmer"
            assert db.execute("PRAGMA foreign_keys").fetchone()[0] == 1
            assert db.execute("PRAGMA journal_mode").fetchone()[0] == "wal"


def test_failed_migration_rolls_back_and_retries(tmp_path):
    path = tmp_path / "test.sqlite3"
    sql = tmp_path / "001_sample.sql"
    sql.write_text("CREATE TABLE sample (v TEXT); INSERT INTO missing VALUES (1);")
    with closing(sqlite3.connect(path)) as db:
        with pytest.raises(sqlite3.OperationalError), db:
            migrate(db, tmp_path)
        assert db.execute("PRAGMA user_version").fetchone()[0] == 0
        assert db.execute("SELECT name FROM sqlite_master WHERE name='sample'").fetchone() is None
        sql.write_text("CREATE TABLE sample (v TEXT); INSERT INTO sample VALUES ('a;b');")
        with db:
            migrate(db, tmp_path)
        with db:
            migrate(db, tmp_path)
        assert db.execute("SELECT * FROM sample").fetchall() == [("a;b",)]


def test_simultaneous_first_starts(tmp_path):
    sync = Barrier(4)

    def open_store(_):
        sync.wait(timeout=5)
        return AccountStore(tmp_path / "shared.sqlite3").available()

    with ThreadPoolExecutor(4) as workers:
        assert all(workers.map(open_store, range(4)))


def test_health_reports_database_loss_without_recreating_it(tmp_path):
    with TestClient(app) as client:
        store = app.state.accounts
        store.path = tmp_path / "missing.sqlite3"
        response = client.get("/api/health")
        assert response.status_code == 503
        assert response.json() == {"status": "degraded", "knowledge_available": True, "database_available": False}
        assert not store.path.exists()
