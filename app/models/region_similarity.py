from sqlalchemy import BigInteger
from sqlalchemy import CheckConstraint
from sqlalchemy import Column
from sqlalchemy import DateTime
from sqlalchemy import ForeignKey
from sqlalchemy import Index
from sqlalchemy import Numeric
from sqlalchemy import String
from sqlalchemy import Integer
from sqlalchemy import UniqueConstraint
from sqlalchemy.dialects import mysql
from sqlalchemy.sql import func

from app.core.database import Base


class RegionSimilarity(Base):
    __tablename__ = "region_similarity"

    __table_args__ = (
        UniqueConstraint(
            "region_code",
            "similar_region_code",
            "contract_type",
            "feature_version",
            "model_version",
            name="uq_similarity_pair",
        ),
        UniqueConstraint(
            "region_code",
            "rank_order",
            "contract_type",
            "feature_version",
            "model_version",
            name="uq_similarity_rank",
        ),
        CheckConstraint(
            "region_code <> similar_region_code",
            name="chk_not_same_region",
        ),
        Index(
            "idx_similarity_region",
            "region_code",
        ),
        Index(
            "idx_similarity_target",
            "similar_region_code",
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

    similar_region_code = Column(
        String(10),
        ForeignKey(
            "region.region_code",
            ondelete="CASCADE",
        ),
        nullable=False,
    )

    rank_order = Column(
        Integer().with_variant(mysql.TINYINT(), "mysql"),
        nullable=False,
    )

    similarity_score = Column(
        Numeric(5, 2),
        nullable=False,
    )

    feature_version = Column(
        String(30),
        nullable=False,
    )

    model_version = Column(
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

    contract_type = Column(
        String(10),
        nullable=False,
    )
