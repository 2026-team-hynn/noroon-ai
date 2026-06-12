from sqlalchemy import Column
from sqlalchemy import DateTime
from sqlalchemy import String
from sqlalchemy.sql import func

from app.core.database import Base


class Region(Base):
    __tablename__ = "region"

    region_code = Column(String(10), primary_key=True)

    region_name = Column(String(100), nullable=False)

    sigungu_code = Column(String(10), nullable=False)
    sigungu_name = Column(String(100))

    sido_code = Column(String(10))
    sido_name = Column(String(100))

    created_at = Column(
        DateTime,
        server_default=func.now(),
    )

    updated_at = Column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now(),
    )