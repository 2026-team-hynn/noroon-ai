from sqlalchemy import Column
from sqlalchemy import ForeignKey
from sqlalchemy import Integer
from sqlalchemy import String

from app.core.database import Base


class RegionMapping(Base):
    __tablename__ = "region_mapping"

    id = Column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    admin_code = Column(
        String(10),
        nullable=False,
        index=True,
    )

    region_code = Column(
        String(10),
        ForeignKey("region.region_code"),
        nullable=False,
        index=True,
    )