from sqlalchemy import URL
from sqlalchemy.ext.asyncio import (create_async_engine, async_sessionmaker)
from sqlalchemy.orm import DeclarativeBase
from app.config import settings

database_url = URL.create(
    drivername="postgresql+asyncpg",
    username=settings.POSTGRES_USER,
    password=settings.POSTGRES_PASSWORD,
    database=settings.POSTGRES_DB,
    host=settings.POSTGRES_HOST,
    port=settings.POSTGRES_PORT
)
engine = create_async_engine(database_url)
session_factory = async_sessionmaker(engine, expire_on_commit=False)
class Base(DeclarativeBase):
    pass