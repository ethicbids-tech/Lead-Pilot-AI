from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import bcrypt
import jwt
from jwt import PyJWTError

from app.core.config import settings
from app.core.exceptions import AuthenticationError


def hash_password(password: str) -> str:
    pwd_bytes = password.encode("utf-8")[:72]
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(pwd_bytes, salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        pwd_bytes = plain_password.encode("utf-8")[:72]
        return bcrypt.checkpw(pwd_bytes, hashed_password.encode("utf-8"))
    except Exception:
        return False



ALLOWED_JWT_ALGORITHMS = frozenset({"HS256"})


def _get_validated_jwt_config() -> tuple[str, str]:
    """Validate JWT algorithm allowlist and HMAC secret key format."""
    algorithm = settings.ALGORITHM
    if algorithm not in ALLOWED_JWT_ALGORITHMS:
        raise AuthenticationError(f"Unsupported JWT algorithm: {algorithm}")

    secret = settings.SECRET_KEY
    if not isinstance(secret, str) or not secret.strip():
        raise AuthenticationError("Invalid JWT signing key")

    trimmed = secret.lstrip()
    if trimmed.startswith(("-----BEGIN", "ssh-rsa ", "ssh-ed25519 ", "ecdsa-sha2-")):
        raise AuthenticationError("Asymmetric key material is not permitted for HMAC JWT signing")
    if secret.startswith(("\x30\x82", "\x30\x59", "\x30\x56", "MII", "MFk", "MFw")):
        # Reject raw ASN.1 DER or base64-encoded SubjectPublicKeyInfo prefixes
        raise AuthenticationError("DER/SPKI public key material is not permitted for HMAC JWT signing")

    return secret, algorithm


def create_access_token(
    user_id: str,
    organisation_id: str,
    role: str,
) -> str:
    secret, algorithm = _get_validated_jwt_config()
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )
    payload = {
        "sub": user_id,
        "org": organisation_id,
        "role": role,
        "type": "access",
        "jti": str(uuid.uuid4()),
        "exp": expire,
    }
    return jwt.encode(payload, secret, algorithm=algorithm)


def create_refresh_token(user_id: str) -> str:
    secret, algorithm = _get_validated_jwt_config()
    expire = datetime.now(timezone.utc) + timedelta(
        days=settings.REFRESH_TOKEN_EXPIRE_DAYS
    )
    payload = {
        "sub": user_id,
        "type": "refresh",
        "jti": str(uuid.uuid4()),
        "exp": expire,
    }
    return jwt.encode(payload, secret, algorithm=algorithm)


def verify_token(token: str) -> dict[str, Any]:
    if not isinstance(token, str) or not token.strip():
        raise AuthenticationError("Invalid token: empty token")
    secret, algorithm = _get_validated_jwt_config()
    try:
        header = jwt.get_unverified_header(token)
        if header.get("alg") != algorithm:
            raise AuthenticationError(f"Invalid token: disallowed algorithm {header.get('alg')!r}")
        payload = jwt.decode(
            token,
            secret,
            algorithms=[algorithm],
            options={"require": ["exp", "sub", "type", "jti"]},
        )
        return payload
    except PyJWTError as e:
        raise AuthenticationError(f"Invalid token: {e}")
