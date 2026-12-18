from sqlalchemy import select, func
from app.models import Booking


async def get(session, booking_id, lock=False):
    query = select(Booking).where(Booking.id == booking_id)
    if lock:
        query = query.with_for_update()
    return await session.scalar(query)


async def page(session, user_id, resource_id, status, from_time, to_time, sort, limit, offset):
    query = select(Booking).where(Booking.user_id == user_id)
    if resource_id is not None:
        query = query.where(Booking.resource_id == resource_id)
    if status is not None:
        query = query.where(Booking.status == status)
    if from_time is not None:
        query = query.where(Booking.starts_at >= from_time)
    if to_time is not None:
        query = query.where(Booking.starts_at < to_time)
    total = await session.scalar(select(func.count()).select_from(query.subquery()))
    column = {"starts_at": Booking.starts_at, "created_at": Booking.created_at}[sort.lstrip("-")]
    order = column.desc() if sort.startswith("-") else column.asc()
    rows = await session.scalars(query.order_by(order, Booking.id).limit(limit).offset(offset))
    return list(rows), total
