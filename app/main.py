from fastapi import FastAPI
from app.config import settings
app = FastAPI(title=settings.APP_NAME)
@app.get("/api/v1/health")
async def health():
    return {"status": "ok"}
