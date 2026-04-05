from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from auth.utils import hash_password, jwt_encode, validate_password
from core.constants import (
    DUMMY_ADMIN_USER_ID,
    DUMMY_USER_USER_ID,
)
from core.database import get_session
from core.db_models import UserORM, UserRole
from core.models.schemas import (
    DummyLoginBody,
    LoginBody,
    RegisterBody,
    RoleEnum,
    TokenOut,
    UserOut,
)

router = APIRouter(tags=["Auth"])


@router.post("/dummyLogin", response_model=TokenOut)
async def dummy_login(body: DummyLoginBody) -> TokenOut:
    if body.role == RoleEnum.admin:
        uid = DUMMY_ADMIN_USER_ID
    else:
        uid = DUMMY_USER_USER_ID
    token = jwt_encode({"user_id": str(uid), "role": body.role.value})
    return TokenOut(token=token)


@router.post("/register", status_code=201)
async def register(
    body: RegisterBody,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict:
    user = UserORM(
        id=uuid4(),
        email=str(body.email),
        password_hash=hash_password(body.password),
        role=UserRole(body.role.value),
    )
    session.add(user)
    try:
        await session.commit()
    except IntegrityError as e:
        await session.rollback()
        raise HTTPException(
            status_code=400,
            detail={
                "code": "INVALID_REQUEST",
                "message": "email already registered",
            },
        ) from e
    await session.refresh(user)
    return {"user": UserOut.model_validate(user)}


@router.post("/login", response_model=TokenOut)
async def login(
    body: LoginBody,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> TokenOut:
    result = await session.execute(select(UserORM).where(UserORM.email == str(body.email)))
    user = result.scalar_one_or_none()
    if user is None or user.password_hash is None:
        raise HTTPException(
            status_code=401,
            detail={"code": "UNAUTHORIZED", "message": "invalid credentials"},
        )
    if not validate_password(body.password, user.password_hash):
        raise HTTPException(
            status_code=401,
            detail={"code": "UNAUTHORIZED", "message": "invalid credentials"},
        )
    token = jwt_encode({"user_id": str(user.id), "role": user.role.value})
    return TokenOut(token=token)
