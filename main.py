from fastapi import FastAPI
from app.api.v1.health import router as health_router
from app.api.v1.db_test import router as db_test_router

app = FastAPI(title="AI Server")

app.include_router(health_router, prefix="/api/v1")
app.include_router(db_test_router, prefix="/api/v1")
