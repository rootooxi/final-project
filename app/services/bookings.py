from datetime import datetime, timedelta, timezone
from app.db import session_factory
from app.errors import Forbidden, NotFound, InvalidState, InvalidRequest
from app.repositories import bookings


def require_owner(booking, user_id):
    if booking is None:
        raise NotFound()
    if booking.user_id != user_id:
        raise Forbidden()
    return booking


async def get(booking_id, user_id):
    async with session_factory() as session:
        return require_owner(await bookings.get(session, booking_id), user_id)


async def page(user_id, resource_id, status, from_time, to_time, sort, limit, offset):
    if sort not in ("starts_at", "-starts_at", "created_at", "-created_at"):
        raise InvalidRequest()
    async with session_factory() as session:
        return await bookings.page(
            session, user_id, resource_id, status, from_time, to_time, sort, limit, offset
        )


async def change_status(booking_id, user_id, target):
    expired = False
    async with session_factory.begin() as session:
        booking = require_owner(await bookings.get(session, booking_id, lock=True), user_id)
        if booking.status == "cancelled" or (target == "confirmed" and booking.status != "pending"):
            raise InvalidState()
        if target == "confirmed" and booking.created_at <= datetime.now(timezone.utc) - timedelta(minutes=15):
            booking.status = "cancelled"
            expired = True
        else:
            booking.status = target
    if expired:
        raise InvalidState()
    return booking
