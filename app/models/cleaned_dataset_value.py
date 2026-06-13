from sqlalchemy import Column
from sqlalchemy import DateTime
from sqlalchemy import ForeignKey
from sqlalchemy import Numeric
from sqlalchemy import BigInteger
from sqlalchemy import String
from sqlalchemy.sql import func

from app.core.database import Base


class CleanedDatasetValue(Base):
    __tablename__ = "cleaned_dataset_value"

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

    region_code = Column(
        String(10),
        ForeignKey(
            "region.region_code",
        ),
        nullable=False,
    )

    metric_key = Column(
        String(50),
        nullable=False,
    )

    metric_value = Column(
        Numeric(14, 4),
        nullable=False,
    )

    aggregation_method = Column(
        String(30),
        nullable=True,
    )

    normalization_method = Column(
        String(30),
        nullable=True,
    )

    data_version = Column(
        String(30),
        nullable=False,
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