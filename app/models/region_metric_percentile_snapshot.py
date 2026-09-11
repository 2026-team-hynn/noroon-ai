from sqlalchemy import BigInteger
from sqlalchemy import Column
from sqlalchemy import DateTime
from sqlalchemy import ForeignKey
from sqlalchemy import Index
from sqlalchemy import Integer
from sqlalchemy import Numeric
from sqlalchemy import String
from sqlalchemy import UniqueConstraint
from sqlalchemy.sql import func

from app.core.database import Base


class RegionMetricPercentileSnapshot(Base):
    __tablename__ = "region_metric_percentile_snapshot"

    __table_args__ = (
        UniqueConstraint(
            "region_code",
            "metric_key",
            "data_version",
            "calculation_version",
            name="uq_region_metric_percentile_snapshot",
        ),
        Index("idx_metric_percentile_region", "region_code"),
        Index("idx_metric_percentile_metric", "metric_key"),
        Index(
            "idx_metric_percentile_version",
            "calculation_version",
        ),
    )

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    region_code = Column(
        String(10),
        ForeignKey("region.region_code", ondelete="CASCADE"),
        nullable=False,
    )
    category_key = Column(String(30), nullable=False)
    metric_key = Column(String(50), nullable=False)
    data_version = Column(String(30), nullable=False)
    calculation_version = Column(String(30), nullable=False)
    display_value = Column(Numeric(18, 6), nullable=False)
    comparison_value = Column(Numeric(18, 6), nullable=False)
    direction = Column(String(30), nullable=False)
    rank_order = Column(Integer, nullable=False)
    cohort_size = Column(Integer, nullable=False)
    top_percent = Column(Numeric(5, 2), nullable=False)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
