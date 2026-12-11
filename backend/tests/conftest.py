import pytest


@pytest.fixture(autouse=True)
def isolated_account_database(monkeypatch, tmp_path_factory):
    directory = tmp_path_factory.mktemp("accounts")
    monkeypatch.setenv("KISAN_DB_PATH", str(directory / "accounts.sqlite3"))
