from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from auth.utils import jwt_decode
from core.database import get_session
from core.db_models import UserORM, UserRole
from core.models.schemas import ErrorCode

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class CurrentUser:
    id: UUID
    role: UserRole


async def get_current_user(
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> CurrentUser:
    if creds is None or not creds.credentials:
        raise HTTPException(
            status_code=401,
            detail={"code": ErrorCode.UNAUTHORIZED.value, "message": "missing bearer token"},
        )
    try:
        payload = jwt_decode(creds.credentials)
    except Exception as e:
        raise HTTPException(
            status_code=401,
            detail={"code": ErrorCode.UNAUTHORIZED.value, "message": "invalid token"},
        ) from e
    uid = payload.get("user_id")
    role_raw = payload.get("role")
    if not uid or not role_raw:
        raise HTTPException(
            status_code=401,
            detail={"code": ErrorCode.UNAUTHORIZED.value, "message": "invalid token claims"},
        )
    try:
        user_uuid = UUID(str(uid))
        role = UserRole(str(role_raw))
    except ValueError as e:
        raise HTTPException(
            status_code=401,
            detail={"code": ErrorCode.UNAUTHORIZED.value, "message": "invalid token claims"},
        ) from e

    result = await session.execute(select(UserORM).where(UserORM.id == user_uuid))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(
            status_code=401,
            detail={"code": ErrorCode.UNAUTHORIZED.value, "message": "user not found"},
        )
    if user.role != role:
        raise HTTPException(
            status_code=401,
            detail={"code": ErrorCode.UNAUTHORIZED.value, "message": "role mismatch"},
        )

    return CurrentUser(id=user.id, role=user.role)


def require_admin(user: Annotated[CurrentUser, Depends(get_current_user)]) -> CurrentUser:
    if user.role != UserRole.admin:
        raise HTTPException(
            status_code=403,
            detail={"code": ErrorCode.FORBIDDEN.value, "message": "admin role required"},
        )
    return user


def require_user_role(user: Annotated[CurrentUser, Depends(get_current_user)]) -> CurrentUser:
    if user.role != UserRole.user:
        raise HTTPException(
            status_code=403,
            detail={"code": ErrorCode.FORBIDDEN.value, "message": "user role required"},
        )
    return user


def require_any_authenticated(
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> CurrentUser:
    return user
