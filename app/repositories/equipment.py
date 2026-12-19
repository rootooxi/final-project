from sqlalchemy import select, func
from app.models import Equipment, Resource, ResourceEquipment


async def get(session, equipment_id):
    return await session.get(Equipment, equipment_id)


async def by_name(session, name):
    return await session.scalar(select(Equipment).where(Equipment.name == name))


async def add(session, row):
    session.add(row)
    await session.flush()
    return row


async def room(session, resource_id):
    return await session.scalar(select(Resource).where(Resource.id == resource_id).with_for_update())


async def attachment(session, resource_id, equipment_id):
    return await session.get(ResourceEquipment, (resource_id, equipment_id))


async def page(session, limit, offset):
    total = await session.scalar(select(func.count()).select_from(Equipment))
    rows = await session.scalars(select(Equipment).order_by(Equipment.id).limit(limit).offset(offset))
    return list(rows), total


async def rooms(session, equipment_id, is_active, limit, offset):
    query = select(Resource).join(ResourceEquipment).where(ResourceEquipment.equipment_id == equipment_id)
    if is_active is not None:
        query = query.where(Resource.is_active == is_active)
    total = await session.scalar(select(func.count()).select_from(query.subquery()))
    rows = await session.scalars(query.order_by(Resource.id).limit(limit).offset(offset))
    return list(rows), total
