from app.db import session_factory
from app.errors import Forbidden, NotFound
from app.models import Resource, User
from app.repositories import resources


async def create(user: User, name: str, capacity: int, is_active: bool) -> Resource:
    if user.role != "admin":
        raise Forbidden()
    resource = Resource(name=name, capacity=capacity, is_active=is_active)
    async with session_factory.begin() as session:
        return await resources.add(session, resource)


async def get(resource_id: int) -> Resource:
    async with session_factory() as session:
        resource = await resources.by_id(session, resource_id)
    if resource is None:
        raise NotFound()
    return resource


async def page(is_active: bool | None, limit: int, offset: int) -> tuple[list[Resource], int]:
    async with session_factory() as session:
        return await resources.page(session, is_active, limit, offset)
