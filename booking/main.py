import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from core.config import settings
from core.constants import (
    DUMMY_ADMIN_EMAIL,
    DUMMY_ADMIN_USER_ID,
    DUMMY_USER_EMAIL,
    DUMMY_USER_USER_ID,
)
from core.database import AsyncSessionLocal
from core.db_models import UserORM, UserRole
from core.models.schemas import ErrorCode
from routers import auth, bookings, rooms, slots

logger = logging.getLogger(__name__)


async def ensure_dummy_users() -> None:
    async with AsyncSessionLocal() as session:
        for uid, email, role in (
            (DUMMY_ADMIN_USER_ID, DUMMY_ADMIN_EMAIL, UserRole.admin),
            (DUMMY_USER_USER_ID, DUMMY_USER_EMAIL, UserRole.user),
        ):
            existing = await session.get(UserORM, uid)
            if existing is None:
                session.add(
                    UserORM(
                        id=uid,
                        email=email,
                        password_hash=None,
                        role=role,
                    )
                )
        await session.commit()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await ensure_dummy_users()
    yield


app = FastAPI(
    title="Room Booking Service (Test Task)",
    description="Сервис бронирования переговорок",
    version="1.0.0",
    lifespan=lifespan,
    openapi_url="/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
)


@app.exception_handler(HTTPException)
async def http_exception_handler(_request: Request, exc: HTTPException) -> JSONResponse:
    if isinstance(exc.detail, dict) and "code" in exc.detail and "message" in exc.detail:
        return JSONResponse(status_code=exc.status_code, content={"error": exc.detail})
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": ErrorCode.INVALID_REQUEST.value,
                "message": str(exc.detail),
            }
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    return JSONResponse(
        status_code=400,
        content={
            "error": {
                "code": ErrorCode.INVALID_REQUEST.value,
                "message": exc.errors()[0]["msg"] if exc.errors() else "invalid request",
            }
        },
    )


@app.get("/")
async def root() -> dict:
    return {"status": "ok"}


@app.get("/_info")
async def info() -> dict:
    return {"status": "ok"}


prefix = settings.api_v1_prefix or ""
app.include_router(auth.router, prefix=prefix)
app.include_router(rooms.router, prefix=prefix)
app.include_router(slots.router, prefix=prefix)
app.include_router(bookings.router, prefix=prefix)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8080, reload=True)
