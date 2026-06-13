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


class RegionSimilarity(Base):
    __tablename__ = "region_similarity"

    __table_args__ = (
        UniqueConstraint(
            "region_code",
            "target_region_code",
            "similarity_version",
            name="uq_region_similarity",
        ),
        Index(
            "idx_similarity_region",
            "region_code",
        ),
        Index(
            "idx_similarity_target",
            "target_region_code",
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

    target_region_code = Column(
        String(10),
        ForeignKey(
            "region.region_code",
            ondelete="CASCADE",
        ),
        nullable=False,
    )

    similarity_score = Column(
        Numeric(8, 6),
        nullable=False,
    )

    similarity_version = Column(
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