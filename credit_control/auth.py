"""Password hashing and admin sign-in."""

import hashlib
import hmac
import secrets

from credit_control import db

N, R, P = 16384, 8, 1


def hash_password(password):
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=N, r=R, p=P)
    return f"scrypt${N}${R}${P}${salt.hex()}${digest.hex()}"


def verify_password(password, stored):
    try:
        scheme, n, r, p, salt, expected = stored.split("$")
        if scheme != "scrypt":
            return False
        digest = hashlib.scrypt(
            password.encode(), salt=bytes.fromhex(salt), n=int(n), r=int(r), p=int(p)
        )
        return hmac.compare_digest(digest, bytes.fromhex(expected))
    except ValueError:
        return False


def sign_in(login, password):
    """Return the admin's id and name, or None for any kind of failure."""
    with db.read() as connection:
        user = connection.execute(
            "SELECT id, name, password FROM usuarios WHERE login = ? AND is_admin = 1", (login,)
        ).fetchone()
    if user is None or not verify_password(password, user["password"]):
        return None
    return {"id": user["id"], "name": user["name"]}
