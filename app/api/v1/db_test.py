from fastapi import APIRouter
from sqlalchemy import text
from app.core.database import SessionLocal

router = APIRouter(tags=["db-test"])

@router.get("/db-test")
def db_test():
    db = SessionLocal()
    try:
        result = db.execute(text("SELECT 1 AS result")).fetchone()
        return {"db": "connected", "result": result.result}
    finally:
        db.close()