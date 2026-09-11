from fastapi import FastAPI
from fastapi import HTTPException
from sqlalchemy import text

from app.api.v1.feature import router as feature_router
from app.core.database import SessionLocal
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


@app.get("/")
async def root() -> dict:
    return {
        "service": settings.PROJECT_NAME,
        "version": settings.API_VERSION,
    }


@app.get("/health")
async def health() -> dict:
    """서버 프로세스가 요청을 처리할 수 있는지 확인한다."""
    return {
        "status": "ok",
        "service": settings.PROJECT_NAME,
        "version": settings.API_VERSION,
    }


@app.get("/health/ready")
async def readiness() -> dict:
    """DB 연결까지 가능한지 확인한다."""
    db = SessionLocal()

    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail={
                "status": "unavailable",
                "database": "disconnected",
            },
        ) from exc
    finally:
        db.close()

    return {
        "status": "ready",
        "database": "connected",
    }
