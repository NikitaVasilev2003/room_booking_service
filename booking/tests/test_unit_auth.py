from pathlib import Path

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from auth.utils import hash_password, jwt_decode, jwt_encode, validate_password


@pytest.fixture
def rsa_keys(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    priv_pem = key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    pub_pem = key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    priv = tmp_path / "jwt-private.pem"
    pub = tmp_path / "jwt-public.pem"
    priv.write_bytes(priv_pem)
    pub.write_bytes(pub_pem)
    monkeypatch.setattr("auth.utils.settings.auth_jwt.private_key_path", priv)
    monkeypatch.setattr("auth.utils.settings.auth_jwt.public_key_path", pub)


def test_jwt_roundtrip(rsa_keys: None) -> None:
    token = jwt_encode({"user_id": "u1", "role": "user"})
    payload = jwt_decode(token)
    assert payload["user_id"] == "u1"
    assert payload["role"] == "user"
    assert "exp" in payload


def test_password_hash_and_validate(rsa_keys: None) -> None:
    h = hash_password("secret")
    assert validate_password("secret", h)
    assert not validate_password("wrong", h)
