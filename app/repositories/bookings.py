from sqlalchemy import select, func, update
from app.models import Booking, User, Resource, IdempotencyKey


async def lock_user(session, user_id):
    return await session.scalar(select(User).where(User.id == user_id).with_for_update())


async def resource(session, resource_id):
    return await session.get(Resource, resource_id)


async def replay(session, user_id, key):
    return await session.get(IdempotencyKey, (user_id, key))


async def active_count(session, user_id, now):
    return await session.scalar(select(func.count()).select_from(Booking).where(
        Booking.user_id == user_id, Booking.status.in_(["pending", "confirmed"]), Booking.ends_at > now))


async def overlapping(session, resource_id, start, end):
    return list(await session.scalars(select(Booking).where(
        Booking.resource_id == resource_id, Booking.status.in_(["pending", "confirmed"]),
        Booking.starts_at < end, Booking.ends_at > start).order_by(Booking.starts_at)))


async def add(session, row):
    session.add(row)
    await session.flush()
    return row


async def expire(session, cutoff):
    await session.execute(update(Booking).where(
        Booking.status == "pending", Booking.created_at <= cutoff).values(status="cancelled"))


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
