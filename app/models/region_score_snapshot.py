from sqlalchemy import BigInteger
from sqlalchemy import Column
from sqlalchemy import DateTime
from sqlalchemy import ForeignKey
from sqlalchemy import Index
from sqlalchemy import Numeric
from sqlalchemy import String
from sqlalchemy import UniqueConstraint
from sqlalchemy.sql import func

from app.core.database import Base


class RegionScoreSnapshot(Base):
    __tablename__ = "region_score_snapshot"

    __table_args__ = (
        UniqueConstraint(
            "region_code",
            "score_version",
            name="uq_region_score_snapshot",
        ),
        Index(
            "idx_snapshot_region",
            "region_code",
        ),
        Index(
            "idx_snapshot_version",
            "score_version",
        ),
    )

    id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True,
    )

    region_code = Column(
        String(10),
        ForeignKey(
            "region.region_code",
            ondelete="CASCADE",
        ),
        nullable=False,
    )

    housing_score = Column(
        Numeric(5, 2),
        nullable=False,
    )

    noise_score = Column(
        Numeric(5, 2),
        nullable=False,
    )

    safety_score = Column(
        Numeric(5, 2),
        nullable=False,
    )

    convenience_score = Column(
        Numeric(5, 2),
        nullable=False,
    )

    traffic_score = Column(
        Numeric(5, 2),
        nullable=False,
    )

    population_score = Column(
        Numeric(5, 2),
        nullable=False,
    )

    total_score = Column(
        Numeric(5, 2),
        nullable=False,
    )

    score_version = Column(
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