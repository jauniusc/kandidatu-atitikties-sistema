import hashlib
import secrets


def hash_password(password):
    salt = secrets.token_hex(16)
    return salt + "$" + make_hash(password, salt)


def check_password(password, saved_hash):
    salt, expected_hash = saved_hash.split("$")
    return make_hash(password, salt) == expected_hash


def make_hash(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100000).hex()


def new_token():
    return secrets.token_hex(32)
