from datetime import datetime, timedelta, timezone
from app.db import session_factory
from app.errors import Forbidden, NotFound, InvalidState, InvalidRequest
from app.repositories import bookings
import hashlib
import json
import asyncio
import logging
from sqlalchemy.exc import IntegrityError
from app.errors import Conflict, ValidationFailed
from app.models import Booking, IdempotencyKey
from app.schemas.bookings import BookingResponse

MSK = timezone(timedelta(hours=3))


def validate_times(start, end):
    duration = end - start
    if start <= datetime.now(timezone.utc):
        field, message = "starts_at", "Начало должно быть в будущем"
    elif not timedelta(minutes=15) <= duration <= timedelta(hours=8):
        field, message = "ends_at", "Длительность от 15 минут до 8 часов"
    elif start.minute % 15 or start.second or start.microsecond:
        field, message = "starts_at", "Начало должно быть кратно 15 минутам"
    else:
        return
    raise ValidationFailed(message=message, details=[
        {"field": field, "issue": "business_rule", "message": message}])


async def create(user_id, key, data, calendar):
    values = data.model_dump()
    for name in ("starts_at", "ends_at"):
        values[name] = values[name].astimezone(timezone.utc)
    canonical = {**values, "starts_at": values["starts_at"].isoformat(), "ends_at": values["ends_at"].isoformat()}
    digest = hashlib.sha256(json.dumps(canonical, sort_keys=True).encode()).hexdigest()

    def replay(saved):
        if saved.request_hash != digest:
            raise Conflict("IDEMPOTENCY_MISMATCH", "Ключ уже использован для других данных")
        return saved.response_body

    async with session_factory() as session:
        saved = await bookings.replay(session, user_id, key)
        if saved:
            return replay(saved)
    validate_times(values["starts_at"], values["ends_at"])
    stale = False
    day = values["starts_at"].astimezone(MSK).date()
    last = (values["ends_at"] - timedelta(microseconds=1)).astimezone(MSK).date()
    while day <= last:
        working, fallback = await calendar.working_day(day)
        if not working:
            raise ValidationFailed("NON_WORKING_DAY", "Выбран нерабочий день", [
                {"field": "starts_at", "issue": "business_rule", "message": "Нерабочий день"}])
        stale = stale or fallback
        day += timedelta(days=1)
    try:
        async with session_factory.begin() as session:
            await bookings.lock_user(session, user_id)
            saved = await bookings.replay(session, user_id, key)
            if saved:
                return replay(saved)
            room = await bookings.resource(session, data.resource_id)
            if room is None:
                raise NotFound()
            if not room.is_active:
                raise Conflict("RESOURCE_INACTIVE", "Комната отключена")
            if await bookings.active_count(session, user_id, datetime.now(timezone.utc)) >= 5:
                raise Conflict("BOOKING_LIMIT_REACHED", "Достигнут лимит активных броней")
            if await bookings.overlapping(session, room.id, values["starts_at"], values["ends_at"]):
                raise Conflict("SLOT_TAKEN", "Это время уже занято")
            row = await bookings.add(session, Booking(**values, user_id=user_id, status="pending", calendar_data_stale=stale))
            body = BookingResponse.model_validate(row).model_dump(mode="json")
            await bookings.add(session, IdempotencyKey(
                user_id=user_id, key=key, request_hash=digest, response_body=body))
            return body
    except IntegrityError as exc:
        if getattr(exc.orig, "sqlstate", None) == "23P01":
            raise Conflict("SLOT_TAKEN", "Это время уже занято") from None
        raise


async def availability(resource_id, day):
    start = datetime.combine(day, datetime.min.time(), tzinfo=MSK)
    end = start + timedelta(days=1)
    async with session_factory() as session:
        if await bookings.resource(session, resource_id) is None:
            raise NotFound()
        rows = await bookings.overlapping(session, resource_id, start, end)
    slots, cursor = [], start
    for row in rows:
        left, right = max(start, row.starts_at), min(end, row.ends_at)
        if cursor < left:
            slots.append({"starts_at": cursor, "ends_at": left})
        cursor = max(cursor, right)
    if cursor < end:
        slots.append({"starts_at": cursor, "ends_at": end})
    return {"resource_id": resource_id, "date": day, "slots": slots}


async def expire_once():
    async with session_factory.begin() as session:
        await bookings.expire(session, datetime.now(timezone.utc) - timedelta(minutes=15))


async def expiration_loop():
    while True:
        try:
            await expire_once()
        except Exception:
            logging.getLogger(__name__).exception("Expiration task failed")
        await asyncio.sleep(10)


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
