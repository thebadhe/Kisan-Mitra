import hashlib

SESSION_TTL = 30 * 24 * 60 * 60
LOGIN_WINDOW = 15 * 60
LOGIN_ATTEMPTS = 8


def token_hash(token: str) -> bytes:
    return hashlib.sha256(token.encode()).digest()


def password_hash(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(password.encode(), salt=salt, n=2**16, r=8, p=2, maxmem=96 * 1024 * 1024)
