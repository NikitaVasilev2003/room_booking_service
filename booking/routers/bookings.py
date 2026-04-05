from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from auth.deps import CurrentUser, require_admin, require_user_role
from core.database import get_session
from core.db_models import BookingORM, BookingStatus, SlotORM
from core.models.schemas import BookingCreateBody, BookingOut, ErrorCode, PaginationOut
from services.conference_client import fetch_conference_link
from services.datetime_utils import as_utc

router = APIRouter(tags=["Bookings"])


@router.post("/bookings/create", status_code=201)
async def create_booking(
    body: BookingCreateBody,
    user: Annotated[CurrentUser, Depends(require_user_role)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict:
    now = datetime.now(UTC)
    conference_link: str | None = None
    if body.createConferenceLink:
        conference_link = await fetch_conference_link()

    stmt = select(SlotORM).where(SlotORM.id == body.slotId).with_for_update()
    res = await session.execute(stmt)
    slot = res.scalar_one_or_none()
    if slot is None:
        raise HTTPException(
            status_code=404,
            detail={"code": ErrorCode.SLOT_NOT_FOUND.value, "message": "slot not found"},
        )
    if as_utc(slot.start) < now:
        raise HTTPException(
            status_code=400,
            detail={
                "code": ErrorCode.INVALID_REQUEST.value,
                "message": "cannot book a slot in the past",
            },
        )

    booking = BookingORM(
        slot_id=slot.id,
        user_id=user.id,
        status=BookingStatus.active,
        conference_link=conference_link,
    )
    session.add(booking)
    try:
        await session.flush()
    except IntegrityError as e:
        await session.rollback()
        raise HTTPException(
            status_code=409,
            detail={
                "code": ErrorCode.SLOT_ALREADY_BOOKED.value,
                "message": "slot is already booked",
            },
        ) from e
    await session.commit()
    await session.refresh(booking)
    return {"booking": BookingOut.model_validate(booking)}


@router.get("/bookings/list")
async def list_bookings(
    page: Annotated[int, Query(1, ge=1)],
    page_size: Annotated[int, Query(20, ge=1, le=100, alias="pageSize")],
    _: Annotated[CurrentUser, Depends(require_admin)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict:
    count_q = select(func.count()).select_from(BookingORM)
    total = (await session.execute(count_q)).scalar_one()
    offset = (page - 1) * page_size
    q = select(BookingORM).order_by(BookingORM.created_at.desc()).offset(offset).limit(page_size)
    rows = await session.execute(q)
    bookings = rows.scalars().all()
    return {
        "bookings": [BookingOut.model_validate(b) for b in bookings],
        "pagination": PaginationOut(page=page, pageSize=page_size, total=total),
    }


@router.get("/bookings/my")
async def my_bookings(
    user: Annotated[CurrentUser, Depends(require_user_role)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict:
    now = datetime.now(UTC)
    q = (
        select(BookingORM)
        .options(selectinload(BookingORM.slot))
        .where(BookingORM.user_id == user.id)
    )
    rows = await session.execute(q)
    out: list[BookingORM] = []
    for b in rows.scalars().unique().all():
        if b.slot is not None and as_utc(b.slot.start) >= now:
            out.append(b)
    out.sort(key=lambda x: as_utc(x.slot.start) if x.slot else now)
    return {"bookings": [BookingOut.model_validate(b) for b in out]}


@router.post("/bookings/{booking_id}/cancel")
async def cancel_booking(
    booking_id: UUID,
    user: Annotated[CurrentUser, Depends(require_user_role)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict:
    booking = await session.get(BookingORM, booking_id)
    if booking is None:
        raise HTTPException(
            status_code=404,
            detail={"code": ErrorCode.BOOKING_NOT_FOUND.value, "message": "booking not found"},
        )
    if booking.user_id != user.id:
        raise HTTPException(
            status_code=403,
            detail={
                "code": ErrorCode.FORBIDDEN.value,
                "message": "cannot cancel another user's booking",
            },
        )
    if booking.status != BookingStatus.cancelled:
        booking.status = BookingStatus.cancelled
        await session.commit()
        await session.refresh(booking)
    else:
        await session.commit()
    return {"booking": BookingOut.model_validate(booking)}
