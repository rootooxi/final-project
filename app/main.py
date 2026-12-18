from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import settings
from app.db import engine
from app.handlers import register_handlers
from app.routers import auth, resources, bookings


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        yield
    finally:
        await engine.dispose()


app = FastAPI(title=settings.APP_NAME, lifespan=lifespan)
register_handlers(app)
app.include_router(auth.router, prefix="/api/v1")
app.include_router(resources.router, prefix="/api/v1")
app.include_router(bookings.router, prefix="/api/v1")


@app.get("/api/v1/health", operation_id="healthCheck", tags=["system"])
async def health():
    return {"status": "ok"}
