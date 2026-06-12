from sqlalchemy import BigInteger
from sqlalchemy import Column
from sqlalchemy import DateTime
from sqlalchemy import ForeignKey
from sqlalchemy import String
from sqlalchemy import UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base


class RegionMapping(Base):
    __tablename__ = "region_mapping"

    __table_args__ = (
        UniqueConstraint(
            "region_code",
            "admin_code",
            name="uq_region_admin",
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

    admin_code = Column(
        String(10),
        nullable=False,
        index=True,
    )

    admin_name = Column(
        String(100),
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

    region = relationship(
        "Region",
        back_populates="mappings",
    )