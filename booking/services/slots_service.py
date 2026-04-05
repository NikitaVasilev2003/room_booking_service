import uuid
from datetime import UTC, date, datetime

from sqlalchemy import exists, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from core.constants import SLOT_UUID_NAMESPACE
from core.db_models import BookingORM, BookingStatus, RoomORM, SlotORM
from services.time_utils import iter_slot_intervals, utc_day_bounds


def deterministic_slot_id(room_id: uuid.UUID, start: datetime) -> uuid.UUID:
    key = f"{room_id}:{start.astimezone(UTC).isoformat()}"
    return uuid.uuid5(SLOT_UUID_NAMESPACE, key)


def _slot_upsert_stmt(
    sid: uuid.UUID, room_id: uuid.UUID, a: datetime, b: datetime, *, dialect_name: str
):
    bind_kw = dict(id=sid, room_id=room_id, start=a, end=b)
    if dialect_name == "sqlite":
        return (
            sqlite_insert(SlotORM)
            .values(**bind_kw)
            .on_conflict_do_nothing(index_elements=["room_id", "start"])
        )
    return (
        pg_insert(SlotORM)
        .values(**bind_kw)
        .on_conflict_do_nothing(index_elements=["room_id", "start"])
    )


async def ensure_slots_for_day(session: AsyncSession, room: RoomORM, day: date) -> None:
    schedule = room.schedule
    if schedule is None:
        return
    if day.isoweekday() not in schedule.days_of_week:
        return
    dialect_name = (await session.connection()).dialect.name
    start_t = schedule.start_time
    end_t = schedule.end_time
    for a, b in iter_slot_intervals(day, start_t, end_t):
        sid = deterministic_slot_id(room.id, a)
        stmt = _slot_upsert_stmt(sid, room.id, a, b, dialect_name=dialect_name)
        await session.execute(stmt)


async def list_available_slots(
    session: AsyncSession, room_id: uuid.UUID, day: date
) -> list[SlotORM] | None:
    result = await session.execute(
        select(RoomORM).options(selectinload(RoomORM.schedule)).where(RoomORM.id == room_id)
    )
    room = result.scalar_one_or_none()
    if room is None:
        return None
    if room.schedule is None:
        return []

    await ensure_slots_for_day(session, room, day)
    await session.flush()

    day_start, day_end = utc_day_bounds(day)

    booked = exists(
        select(1).where(
            BookingORM.slot_id == SlotORM.id,
            BookingORM.status == BookingStatus.active,
        )
    )

    q = (
        select(SlotORM)
        .where(
            SlotORM.room_id == room_id,
            SlotORM.start >= day_start,
            SlotORM.start < day_end,
            ~booked,
        )
        .order_by(SlotORM.start)
    )
    rows = await session.execute(q)
    return list(rows.scalars().all())
