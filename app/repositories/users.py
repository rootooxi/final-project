from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import User


async def by_username(session: AsyncSession, username: str) -> User | None:
    return await session.scalar(select(User).where(User.username == username))


async def by_id(session: AsyncSession, user_id: int) -> User | None:
    return await session.get(User, user_id)


async def insert_missing(session: AsyncSession, accounts: list[dict]) -> list[str]:
    statement = (
        insert(User)
        .values(accounts)
        .on_conflict_do_nothing(index_elements=[User.username])
        .returning(User.username)
    )
    return list(await session.scalars(statement))
