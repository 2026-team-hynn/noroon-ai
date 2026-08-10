from fastapi import FastAPI

from app.api.v1.feature import router as feature_router
from app.api.v1.recommend import router as recommend_router
from app.core.config import settings


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.API_VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
)


app.include_router(
    feature_router,
    prefix="/api/v1",
)

app.include_router(
    recommend_router,
    prefix="/api/v1",
)


@app.get("/")
async def root() -> dict:
    return {
        "service": settings.PROJECT_NAME,
        "version": settings.API_VERSION,
    }