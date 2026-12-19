from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, AwareDatetime, Field
from app.schemas.common import Pagination

BookingStatus = Literal["pending", "confirmed", "cancelled"]


class CreateBookingRequest(BaseModel):
    resource_id: int = Field(ge=1)
    starts_at: AwareDatetime
    ends_at: AwareDatetime
    comment: str | None = Field(default=None, max_length=500)


class BookingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    resource_id: int
    starts_at: datetime
    ends_at: datetime
    status: BookingStatus
    comment: str | None
    created_at: datetime
    calendar_data_stale: bool


class BookingList(BaseModel):
    data: list[BookingResponse]
    pagination: Pagination
