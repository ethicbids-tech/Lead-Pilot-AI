from __future__ import annotations

import base64
import json
import uuid
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from app.core.config import settings
from app.core.exceptions import AuthenticationError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    verify_token,
)


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def test_alg_none_token_rejected():
    header = _b64url(json.dumps({"alg": "none", "typ": "JWT"}).encode())
    payload = _b64url(
        json.dumps(
            {
                "sub": str(uuid.uuid4()),
                "org": str(uuid.uuid4()),
                "role": "owner",
                "type": "access",
                "jti": str(uuid.uuid4()),
                "exp": int((datetime.now(timezone.utc) + timedelta(minutes=10)).timestamp()),
            }
        ).encode()
    )
    forged = f"{header}.{payload}."
    with pytest.raises(AuthenticationError):
        verify_token(forged)


@pytest.mark.parametrize("bad_alg", ["HS384", "HS512", "RS256", "ES256"])
def test_disallowed_header_algorithm_rejected(bad_alg: str):
    if bad_alg.startswith("HS"):
        token = jwt.encode(
            {
                "sub": str(uuid.uuid4()),
                "type": "access",
                "jti": str(uuid.uuid4()),
                "exp": datetime.now(timezone.utc) + timedelta(minutes=10),
            },
            settings.SECRET_KEY,
            algorithm=bad_alg,
        )
    else:
        hdr = _b64url(json.dumps({"alg": bad_alg, "typ": "JWT"}).encode())
        pay = _b64url(
            json.dumps(
                {
                    "sub": str(uuid.uuid4()),
                    "type": "access",
                    "jti": str(uuid.uuid4()),
                    "exp": int((datetime.now(timezone.utc) + timedelta(minutes=10)).timestamp()),
                }
            ).encode()
        )
        token = f"{hdr}.{pay}.fakesig"

    with pytest.raises(AuthenticationError):
        verify_token(token)


def test_asymmetric_public_key_and_der_rejected_as_hmac_secret(monkeypatch):
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pem_pub = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("ascii")
    der_pub_b64 = base64.b64encode(
        private_key.public_key().public_bytes(
            encoding=serialization.Encoding.DER,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        )
    ).decode("ascii")

    for bad_key in (pem_pub, der_pub_b64, "ssh-rsa AAAAB3NzaC1yc2EAAAADAQABAAABAQ", "   "):
        monkeypatch.setattr(settings, "SECRET_KEY", bad_key)
        with pytest.raises(AuthenticationError):
            create_access_token("u1", "o1", "owner")


def test_disallowed_settings_algorithm_rejected(monkeypatch):
    for bad_alg in ("none", "RS256", "ES256", "HS512"):
        monkeypatch.setattr(settings, "ALGORITHM", bad_alg)
        with pytest.raises(AuthenticationError):
            create_access_token("u1", "o1", "owner")


def test_expired_and_tampered_and_missing_claims_rejected():
    expired = jwt.encode(
        {
            "sub": "u1",
            "type": "access",
            "jti": "j1",
            "exp": datetime.now(timezone.utc) - timedelta(seconds=5),
        },
        settings.SECRET_KEY,
        algorithm="HS256",
    )
    with pytest.raises(AuthenticationError):
        verify_token(expired)

    missing_jti = jwt.encode(
        {
            "sub": "u1",
            "type": "access",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
        },
        settings.SECRET_KEY,
        algorithm="HS256",
    )
    with pytest.raises(AuthenticationError):
        verify_token(missing_jti)

    valid = create_access_token("u1", "o1", "admin")
    parts = valid.split(".")
    tampered = f"{parts[0]}.{parts[1]}.{'A' * len(parts[2])}"
    with pytest.raises(AuthenticationError):
        verify_token(tampered)
    with pytest.raises(AuthenticationError):
        verify_token("")


def test_access_and_refresh_claims_preserved():
    uid = str(uuid.uuid4())
    oid = str(uuid.uuid4())
    acc = create_access_token(uid, oid, "owner")
    ref = create_refresh_token(uid)

    acc_claims = verify_token(acc)
    assert acc_claims["sub"] == uid
    assert acc_claims["org"] == oid
    assert acc_claims["role"] == "owner"
    assert acc_claims["type"] == "access"
    assert acc_claims["jti"]
    assert acc_claims["exp"]

    ref_claims = verify_token(ref)
    assert ref_claims["sub"] == uid
    assert ref_claims["type"] == "refresh"
    assert ref_claims["jti"]
    assert ref_claims["exp"]
