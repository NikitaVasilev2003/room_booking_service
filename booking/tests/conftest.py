import os

import pytest_asyncio
from httpx import ASGITransport, AsyncClient

os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"
os.environ["DB_ECHO"] = "false"

from core.database import engine  # noqa: E402
from core.db_models import Base  # noqa: E402
from main import app, ensure_dummy_users  # noqa: E402


@pytest_asyncio.fixture
async def client() -> AsyncClient:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await ensure_dummy_users()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def admin_token(client: AsyncClient) -> str:
    r = await client.post("/dummyLogin", json={"role": "admin"})
    assert r.status_code == 200
    return r.json()["token"]


@pytest_asyncio.fixture
async def user_token(client: AsyncClient) -> str:
    r = await client.post("/dummyLogin", json={"role": "user"})
    assert r.status_code == 200
    return r.json()["token"]


def future_weekday_date(weekday: int) -> str:
    """Дата через ~2 недели с isoweekday() == weekday (1=Пн), чтобы слоты были в будущем."""
    from datetime import date, timedelta

    today = date.today()
    d = today + timedelta(days=14)
    while d.isoweekday() != weekday:
        d += timedelta(days=1)
    return d.isoformat()
