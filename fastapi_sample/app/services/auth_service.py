"""Authentication service: password hashing and token issuing/verification.

Tokens are simple signed hashes (no external infrastructure) so the sample
stays self-contained while showing a realistic service boundary.
"""

import hashlib
import hmac
import secrets

SECRET_KEY = "dev-secret-change-me"

TOKEN_PREFIX = "sample_token"


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.sha256((salt + password).encode()).hexdigest()
    return f"{salt}${digest}"


def verify_password(password: str, hashed_password: str) -> bool:
    try:
        salt, digest = hashed_password.split("$", 1)
    except ValueError:
        return False
    candidate = hashlib.sha256((salt + password).encode()).hexdigest()
    return hmac.compare_digest(candidate, digest)


def issue_token(user_id: int) -> str:
    signature = hmac.new(
        SECRET_KEY.encode(), str(user_id).encode(), hashlib.sha256
    ).hexdigest()
    return f"{TOKEN_PREFIX}-{user_id}-{signature}"


API_KEY_PREFIX = "dev"
API_KEY_LENGTH = 32


def generate_api_key() -> tuple[str, str, str]:
    """Return (plaintext_key, prefix, hash) for a new developer API key.

    The key format is `dev_<prefix>_<secret>`; the prefix is stored in the
    clear so lookups are indexed, while only the hash of the whole key is kept.
    """
    prefix = secrets.token_hex(4)
    secret = secrets.token_hex(API_KEY_LENGTH)
    key = f"{API_KEY_PREFIX}_{prefix}_{secret}"
    return key, prefix, hash_api_key(key)


def hash_api_key(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


def parse_api_key(key: str) -> str | None:
    """Extract the lookup prefix from a key, or None if malformed."""
    parts = key.split("_")
    if len(parts) != 3 or parts[0] != API_KEY_PREFIX:
        return None
    return parts[1]


def parse_token(token: str) -> int:
    """Verify a token and return the user id it was issued for.

    Raises ValueError for malformed, tampered, or unknown tokens.
    """
    try:
        prefix, user_id_str, signature = token.split("-", 2)
        user_id = int(user_id_str)
    except ValueError:
        raise ValueError("Malformed token")
    if prefix != TOKEN_PREFIX:
        raise ValueError("Unknown token type")
    expected = hmac.new(
        SECRET_KEY.encode(), user_id_str.encode(), hashlib.sha256
    ).hexdigest()
    if not hmac.compare_digest(signature, expected):
        raise ValueError("Invalid token signature")
    return user_id
