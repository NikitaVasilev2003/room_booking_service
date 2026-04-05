from datetime import datetime
from enum import Enum
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RoleEnum(str, Enum):
    admin = "admin"
    user = "user"


class BookingStatusEnum(str, Enum):
    active = "active"
    cancelled = "cancelled"


class ErrorCode(str, Enum):
    INVALID_REQUEST = "INVALID_REQUEST"
    UNAUTHORIZED = "UNAUTHORIZED"
    NOT_FOUND = "NOT_FOUND"
    ROOM_NOT_FOUND = "ROOM_NOT_FOUND"
    SLOT_NOT_FOUND = "SLOT_NOT_FOUND"
    SLOT_ALREADY_BOOKED = "SLOT_ALREADY_BOOKED"
    BOOKING_NOT_FOUND = "BOOKING_NOT_FOUND"
    FORBIDDEN = "FORBIDDEN"
    SCHEDULE_EXISTS = "SCHEDULE_EXISTS"
    INTERNAL_ERROR = "INTERNAL_ERROR"


class ErrorDetail(BaseModel):
    code: ErrorCode | str
    message: str


class ErrorResponse(BaseModel):
    error: ErrorDetail


class TokenOut(BaseModel):
    token: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: EmailStr
    role: RoleEnum
    createdAt: datetime | None = Field(
        default=None,
        validation_alias="created_at",
        serialization_alias="createdAt",
    )


class RoomOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    description: str | None = None
    capacity: int | None = None
    createdAt: datetime | None = Field(
        default=None,
        validation_alias="created_at",
        serialization_alias="createdAt",
    )


class RoomCreateBody(BaseModel):
    name: str
    description: str | None = None
    capacity: int | None = None


class ScheduleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    roomId: UUID
    daysOfWeek: list[Annotated[int, Field(ge=1, le=7)]]
    startTime: str
    endTime: str


class ScheduleCreateBody(BaseModel):
    model_config = ConfigDict(extra="ignore")

    daysOfWeek: list[Annotated[int, Field(ge=1, le=7)]]
    startTime: str
    endTime: str


class SlotOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    roomId: UUID = Field(validation_alias="room_id", serialization_alias="roomId")
    start: datetime
    end: datetime


class BookingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    slotId: UUID = Field(validation_alias="slot_id", serialization_alias="slotId")
    userId: UUID = Field(validation_alias="user_id", serialization_alias="userId")
    status: BookingStatusEnum
    conferenceLink: str | None = Field(
        default=None,
        validation_alias="conference_link",
        serialization_alias="conferenceLink",
    )
    createdAt: datetime | None = Field(
        default=None,
        validation_alias="created_at",
        serialization_alias="createdAt",
    )


class BookingCreateBody(BaseModel):
    slotId: UUID
    createConferenceLink: bool = False


class PaginationOut(BaseModel):
    page: int
    pageSize: int
    total: int


class DummyLoginBody(BaseModel):
    role: RoleEnum


class RegisterBody(BaseModel):
    email: EmailStr
    password: str
    role: RoleEnum


class LoginBody(BaseModel):
    email: EmailStr
    password: str
