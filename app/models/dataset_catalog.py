from sqlalchemy import Boolean
from sqlalchemy import Column
from sqlalchemy import DateTime
from sqlalchemy import String
from sqlalchemy.sql import func

from app.core.database import Base


class DatasetCatalog(Base):
    __tablename__ = "dataset_catalog"

    dataset_code = Column(
        String(50),
        primary_key=True,
    )

    dataset_name = Column(
        String(150),
        nullable=False,
    )

    category_key = Column(
        String(30),
        nullable=False,
    )

    source_org = Column(
        String(100),
        nullable=True,
    )

    source_type = Column(
        String(30),
        nullable=True,
    )

    origin_unit = Column(
        String(30),
        nullable=True,
    )

    refresh_cycle = Column(
        String(50),
        nullable=True,
    )

    is_active = Column(
        Boolean,
        nullable=False,
        default=True,
    )

    created_at = Column(
        DateTime,
        server_default=func.now(),
    )

    updated_at = Column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now(),
    )