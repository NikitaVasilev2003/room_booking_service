from datetime import UTC, datetime, timedelta

import bcrypt
import jwt

from core.config import settings


def jwt_encode(
    payload: dict,
    private_key: str | None = None,
    algorithm: str | None = None,
    expire_minutes: int | None = None,
    expire_timedelta: timedelta | None = None,
) -> str:
    key = private_key if private_key is not None else settings.auth_jwt.private_key_path.read_text()
    alg = algorithm if algorithm is not None else settings.auth_jwt.algorithm
    minutes = (
        expire_minutes
        if expire_minutes is not None
        else settings.auth_jwt.access_token_expire_minutes
    )
    to_encode = payload.copy()
    now = datetime.now(UTC)
    if expire_timedelta:
        expire = now + expire_timedelta
    else:
        expire = now + timedelta(minutes=minutes)
    to_encode.update(
        {
            "exp": expire,
            "iat": now,
        }
    )
    return jwt.encode(to_encode, key, algorithm=alg)


def jwt_decode(
    token: str | bytes,
    public_key: str | None = None,
    algorithm: str | None = None,
) -> dict:
    key = public_key if public_key is not None else settings.auth_jwt.public_key_path.read_text()
    alg = algorithm if algorithm is not None else settings.auth_jwt.algorithm
    return jwt.decode(token, key, algorithms=[alg])


def hash_password(password: str) -> bytes:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt())


def validate_password(password: str, hashed_password: bytes) -> bool:
    return bcrypt.checkpw(password.encode(), hashed_password)
