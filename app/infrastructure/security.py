import hashlib
import secrets


def hash_password(password, salt=None):

    salt = salt or secrets.token_hex(16)

    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        200_000
    )

    return salt, digest.hex()


def verify_password(
    password,
    salt,
    expected
):

    _, current = hash_password(
        password,
        salt
    )

    return secrets.compare_digest(
        current,
        expected
    )