"""Создать отсутствующих пользователей учебного стенда: python -m app.seed."""

import asyncio

from app.config import settings
from app.db import engine, session_factory
from app.repositories import users
from app.security import hash_password


async def seed_users() -> list[str]:
    accounts = []
    for username, role, password in (
        ("alice", "employee", settings.DEMO_ALICE_PASSWORD),
        ("bob", "employee", settings.DEMO_BOB_PASSWORD),
        ("admin", "admin", settings.DEMO_ADMIN_PASSWORD),
    ):
        if not password or not password.get_secret_value():
            raise SystemExit(f"Заполни DEMO_{username.upper()}_PASSWORD в .env")
        password_hash = await asyncio.to_thread(hash_password, password.get_secret_value())
        accounts.append({"username": username, "role": role, "password_hash": password_hash})

    async with session_factory.begin() as session:
        return await users.insert_missing(session, accounts)


async def main():
    try:
        created = await seed_users()
        print("Добавлено пользователей:", len(created))
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
