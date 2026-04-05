"""Наполнение БД демо-данными (make seed внутри контейнера app)."""

import asyncio
import uuid
from datetime import datetime

from sqlalchemy import select

from core.database import AsyncSessionLocal
from core.db_models import RoomORM, ScheduleORM, UserORM, UserRole


async def main() -> None:
    async with AsyncSessionLocal() as session:
        admin = (
            await session.execute(select(UserORM).where(UserORM.role == UserRole.admin).limit(1))
        ).scalar_one_or_none()
        if admin is None:
            print("No admin user; run app once to bootstrap dummy users.")
            return

        existing = (await session.execute(select(RoomORM).limit(1))).scalar_one_or_none()
        if existing is not None:
            print("Rooms already exist, skip seed.")
            return

        room = RoomORM(
            id=uuid.uuid4(),
            name="Переговорка Seed",
            description="Создана make seed",
            capacity=8,
        )
        session.add(room)
        await session.flush()

        sched = ScheduleORM(
            id=uuid.uuid4(),
            room_id=room.id,
            days_of_week=[1, 2, 3, 4, 5],
            start_time=datetime.strptime("09:00", "%H:%M").time(),
            end_time=datetime.strptime("18:00", "%H:%M").time(),
        )
        session.add(sched)
        await session.commit()
        print(f"Seeded room {room.id} with weekday schedule 09:00–18:00 UTC.")


if __name__ == "__main__":
    asyncio.run(main())
