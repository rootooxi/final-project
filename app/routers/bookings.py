from typing import Annotated
from fastapi import APIRouter, Query, Path
from pydantic import AwareDatetime
from app.routers.auth import CurrentUser
from app.schemas.bookings import BookingList, BookingResponse, BookingStatus
from app.services import bookings

router = APIRouter(prefix="/bookings", tags=["bookings"])
BookingId = Annotated[int, Path(ge=1)]


@router.get("", operation_id="listBookings", response_model=BookingList)
async def list_bookings(
    user: CurrentUser,
    resource_id: Annotated[int | None, Query(ge=1)] = None,
    status: BookingStatus | None = None,
    from_time: Annotated[AwareDatetime | None, Query(alias="from")] = None,
    to_time: Annotated[AwareDatetime | None, Query(alias="to")] = None,
    sort: str = "starts_at",
    limit: Annotated[int, Query(ge=1)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    limit = min(limit, 100)
    rows, total = await bookings.page(user.id, resource_id, status, from_time, to_time, sort, limit, offset)
    return {"data": rows, "pagination": {
        "total": total, "limit": limit, "offset": offset, "has_more": offset + len(rows) < total
    }}


@router.get("/{booking_id}", operation_id="getBooking", response_model=BookingResponse)
async def get_booking(booking_id: BookingId, user: CurrentUser):
    return await bookings.get(booking_id, user.id)


@router.post("/{booking_id}/confirm", operation_id="confirmBooking", response_model=BookingResponse)
async def confirm_booking(booking_id: BookingId, user: CurrentUser):
    return await bookings.change_status(booking_id, user.id, "confirmed")


@router.post("/{booking_id}/cancel", operation_id="cancelBooking", response_model=BookingResponse)
async def cancel_booking(booking_id: BookingId, user: CurrentUser):
    return await bookings.change_status(booking_id, user.id, "cancelled")
