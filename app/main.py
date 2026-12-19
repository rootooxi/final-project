from contextlib import asynccontextmanager
from contextlib import suppress
import asyncio
from app.calendar import Calendar
from app.services.bookings import expiration_loop

from fastapi import FastAPI

from app.config import settings
from app.db import engine
from app.handlers import register_handlers
from app.routers import auth, resources, bookings, equipment


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.calendar = Calendar(settings.CALENDAR_BASE_URL)
    task = asyncio.create_task(expiration_loop())
    try:
        yield
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task
        await app.state.calendar.close()
        await engine.dispose()


app = FastAPI(title=settings.APP_NAME, lifespan=lifespan)
register_handlers(app)
app.include_router(auth.router, prefix="/api/v1")
app.include_router(resources.router, prefix="/api/v1")
app.include_router(bookings.router, prefix="/api/v1")
app.include_router(equipment.router, prefix="/api/v1")


@app.get("/api/v1/health", operation_id="healthCheck", tags=["system"])
async def health():
    return {"status": "ok"}
