from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from auth.deps import CurrentUser, require_any_authenticated
from core.database import get_session
from core.models.schemas import ErrorCode, SlotOut
from services.slots_service import list_available_slots

router = APIRouter(tags=["Slots"])


@router.get("/rooms/{room_id}/slots/list")
async def slots_list(
    room_id: UUID,
    date_raw: Annotated[str | None, Query(None, alias="date")],
    _: Annotated[CurrentUser, Depends(require_any_authenticated)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict:
    if date_raw is None or date_raw.strip() == "":
        raise HTTPException(
            status_code=400,
            detail={
                "code": ErrorCode.INVALID_REQUEST.value,
                "message": "date query parameter is required",
            },
        )
    try:
        d = date.fromisoformat(date_raw)
    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail={"code": ErrorCode.INVALID_REQUEST.value, "message": "invalid date format"},
        ) from e

    slots = await list_available_slots(session, room_id, d)
    if slots is None:
        raise HTTPException(
            status_code=404,
            detail={"code": ErrorCode.ROOM_NOT_FOUND.value, "message": "room not found"},
        )
    await session.commit()
    return {"slots": [SlotOut.model_validate(s) for s in slots]}
