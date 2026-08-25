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


class RegionFeature(Base):

    __tablename__ = "region_feature"

    __table_args__ = (
        UniqueConstraint(
            "region_code",
            "feature_version",
            name="uq_region_feature",
        ),
        Index(
            "idx_feature_region",
            "region_code",
        ),
        Index(
            "idx_feature_version",
            "feature_version",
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

    # ==================================================
    # Feature Scores
    # ==================================================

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

    education_score = Column(
        Numeric(5, 2),
        nullable=False,
    )

    traffic_score = Column(
        Numeric(5, 2),
        nullable=False,
    )

    # ==================================================
    # Overall Score
    # ==================================================

    base_score = Column(
        Numeric(5, 2),
        nullable=False,
    )

    feature_version = Column(
        String(30),
        nullable=False,
    )

    created_at = Column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )

    updated_at = Column(
        DateTime,
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
