from sqlalchemy import Column
from sqlalchemy import DateTime
from sqlalchemy import ForeignKey
from sqlalchemy import JSON
from sqlalchemy import Index
from sqlalchemy import Numeric
from sqlalchemy import BigInteger
from sqlalchemy import String
from sqlalchemy.sql import func

from app.core.database import Base


class RawDatasetValue(Base):
    __tablename__ = "raw_dataset_value"

    __table_args__ = (
        Index(
            "idx_raw_data_version",
            "data_version",
        ),
    )

    id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True,
    )

    dataset_code = Column(
        String(50),
        ForeignKey(
            "dataset_catalog.dataset_code",
            ondelete="CASCADE",
        ),
        nullable=False,
    )

    source_region_code = Column(
        String(30),
        nullable=True,
    )

    source_region_name = Column(
        String(100),
        nullable=True,
    )

    region_code = Column(
        String(10),
        ForeignKey(
            "region.region_code",
            ondelete="SET NULL",
        ),
        nullable=True,
    )

    metric_key = Column(
        String(50),
        nullable=False,
    )

    metric_value = Column(
        Numeric(14, 4),
        nullable=True,
    )

    data_version = Column(
        String(30),
        nullable=True,
    )

    extra_payload = Column(
        JSON,
        nullable=True,
    )

    collected_at = Column(
        DateTime,
        nullable=True,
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
