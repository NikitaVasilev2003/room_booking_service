from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from auth.deps import CurrentUser, require_admin, require_any_authenticated
from core.database import get_session
from core.db_models import RoomORM, ScheduleORM
from core.models.schemas import ErrorCode, RoomCreateBody, RoomOut, ScheduleCreateBody, ScheduleOut
from services.time_utils import parse_hhmm_utc

router = APIRouter(tags=["Rooms"])


@router.get("/rooms/list")
async def list_rooms(
    _: Annotated[CurrentUser, Depends(require_any_authenticated)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict:
    result = await session.execute(select(RoomORM).order_by(RoomORM.created_at))
    rooms = result.scalars().all()
    return {"rooms": [RoomOut.model_validate(r) for r in rooms]}


@router.post("/rooms/create", status_code=201)
async def create_room(
    body: RoomCreateBody,
    _: Annotated[CurrentUser, Depends(require_admin)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict:
    room = RoomORM(
        id=uuid4(),
        name=body.name,
        description=body.description,
        capacity=body.capacity,
    )
    session.add(room)
    await session.commit()
    await session.refresh(room)
    return {"room": RoomOut.model_validate(room)}


def _format_hhmm(t) -> str:
    return f"{t.hour:02d}:{t.minute:02d}"


@router.post("/rooms/{room_id}/schedule/create", status_code=201)
async def create_schedule(
    room_id: UUID,
    body: ScheduleCreateBody,
    _: Annotated[CurrentUser, Depends(require_admin)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict:
    if not body.daysOfWeek:
        raise HTTPException(
            status_code=400,
            detail={
                "code": ErrorCode.INVALID_REQUEST.value,
                "message": "daysOfWeek must not be empty",
            },
        )
    try:
        st = parse_hhmm_utc(body.startTime)
        et = parse_hhmm_utc(body.endTime)
    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail={
                "code": ErrorCode.INVALID_REQUEST.value,
                "message": "invalid startTime or endTime",
            },
        ) from e

    day_start = st.hour * 60 + st.minute
    day_end = et.hour * 60 + et.minute
    if day_end <= day_start:
        raise HTTPException(
            status_code=400,
            detail={
                "code": ErrorCode.INVALID_REQUEST.value,
                "message": "endTime must be after startTime",
            },
        )

    room = await session.get(RoomORM, room_id)
    if room is None:
        raise HTTPException(
            status_code=404,
            detail={"code": ErrorCode.ROOM_NOT_FOUND.value, "message": "room not found"},
        )

    existing = await session.execute(select(ScheduleORM).where(ScheduleORM.room_id == room_id))
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=409,
            detail={
                "code": ErrorCode.SCHEDULE_EXISTS.value,
                "message": "schedule for this room already exists and cannot be changed",
            },
        )

    sched = ScheduleORM(
        id=uuid4(),
        room_id=room_id,
        days_of_week=list(body.daysOfWeek),
        start_time=st.replace(tzinfo=None),
        end_time=et.replace(tzinfo=None),
    )
    session.add(sched)
    try:
        await session.commit()
    except IntegrityError as e:
        await session.rollback()
        raise HTTPException(
            status_code=409,
            detail={
                "code": ErrorCode.SCHEDULE_EXISTS.value,
                "message": "schedule for this room already exists and cannot be changed",
            },
        ) from e
    await session.refresh(sched)
    out = ScheduleOut(
        id=sched.id,
        roomId=sched.room_id,
        daysOfWeek=sched.days_of_week,
        startTime=_format_hhmm(sched.start_time),
        endTime=_format_hhmm(sched.end_time),
    )
    return {"schedule": out}
