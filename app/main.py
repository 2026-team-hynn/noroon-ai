from fastapi import FastAPI

from app.core.config import settings

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.API_VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
)


@app.get("/")
async def root() -> dict:
    return {
        "service": settings.PROJECT_NAME,
        "version": settings.API_VERSION,
    }
