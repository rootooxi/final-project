import asyncio

from app.db import session_factory
from app.errors import InvalidCredentials, Unauthorized
from app.models import User
from app.repositories import users
from app.security import (
    DUMMY_HASH,
    create_access_token,
    decode_access_token,
    verify_password,
)


async def login(username: str, password: str) -> str:
    async with session_factory() as session:
        user = await users.by_username(session, username)

    # Не удерживаем соединение с БД и не блокируем цикл событий во время Argon2.
    stored_hash = user.password_hash if user else DUMMY_HASH
    valid = await asyncio.to_thread(verify_password, password, stored_hash)
    if not valid or user is None:
        raise InvalidCredentials()
    return create_access_token(user.id)


async def authenticate(token: str) -> User:
    user_id = decode_access_token(token)
    async with session_factory() as session:
        user = await users.by_id(session, user_id)
    if user is None:
        raise Unauthorized()
    return user
