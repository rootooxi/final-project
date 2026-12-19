from sqlalchemy.exc import IntegrityError
from app.db import session_factory
from app.errors import Conflict, Forbidden, NotFound
from app.models import Equipment, ResourceEquipment
from app.repositories import equipment


def require_admin(user):
    if user.role != "admin":
        raise Forbidden()


async def create(user, name):
    require_admin(user)
    name = name.strip()
    try:
        async with session_factory.begin() as session:
            if await equipment.by_name(session, name):
                raise Conflict("EQUIPMENT_EXISTS", "Такое оборудование уже есть")
            return await equipment.add(session, Equipment(name=name))
    except IntegrityError as exc:
        if getattr(exc.orig, "sqlstate", None) == "23505":
            raise Conflict("EQUIPMENT_EXISTS", "Такое оборудование уже есть") from None
        raise


async def get(equipment_id):
    async with session_factory() as session:
        row = await equipment.get(session, equipment_id)
        if row is None:
            raise NotFound()
        return row


async def page(limit, offset):
    async with session_factory() as session:
        return await equipment.page(session, limit, offset)


async def attach(user, resource_id, equipment_id):
    require_admin(user)
    async with session_factory.begin() as session:
        room = await equipment.room(session, resource_id)
        if room is None or await equipment.get(session, equipment_id) is None:
            raise NotFound()
        if not room.is_active:
            raise Conflict("RESOURCE_INACTIVE", "Нельзя добавлять оборудование в отключённую комнату")
        if await equipment.attachment(session, resource_id, equipment_id):
            raise Conflict("EQUIPMENT_ALREADY_ATTACHED", "Оборудование уже добавлено в эту комнату")
        return await equipment.add(session, ResourceEquipment(
            resource_id=resource_id, equipment_id=equipment_id))


async def rooms(equipment_id, is_active, limit, offset):
    async with session_factory() as session:
        if await equipment.get(session, equipment_id) is None:
            raise NotFound()
        return await equipment.rooms(session, equipment_id, is_active, limit, offset)
