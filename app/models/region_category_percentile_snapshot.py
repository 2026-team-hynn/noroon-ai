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


class RegionCategoryPercentileSnapshot(Base):
    __tablename__ = "region_category_percentile_snapshot"

    __table_args__ = (
        UniqueConstraint(
            "region_code",
            "category_key",
            "feature_version",
            "calculation_version",
            name="uq_region_category_percentile_snapshot",
        ),
        Index("idx_category_percentile_region", "region_code"),
        Index("idx_category_percentile_category", "category_key"),
        Index(
            "idx_category_percentile_version",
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
    category_score = Column(Numeric(5, 2), nullable=False)
    feature_version = Column(String(30), nullable=False)
    calculation_version = Column(String(30), nullable=False)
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
