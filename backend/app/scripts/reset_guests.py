from ..config import AppSettings
from ..db import AccountStore


def main():
    deleted = AccountStore(AppSettings().db_path).reset_guests()
    print(f"Deleted {deleted} guest account(s).")


if __name__ == "__main__":
    main()
