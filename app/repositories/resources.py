from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Resource


async def add(session: AsyncSession, resource: Resource) -> Resource:
    session.add(resource)
    await session.flush()
    return resource


async def by_id(session: AsyncSession, resource_id: int) -> Resource | None:
    return await session.get(Resource, resource_id)


async def page(
    session: AsyncSession, is_active: bool | None, limit: int, offset: int
) -> tuple[list[Resource], int]:
    query = select(Resource)
    if is_active is not None:
        query = query.where(Resource.is_active == is_active)
    total = await session.scalar(select(func.count()).select_from(query.subquery()))
    items = await session.scalars(query.order_by(Resource.id).limit(limit).offset(offset))
    return list(items), total
