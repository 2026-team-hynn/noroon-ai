from sqlalchemy.orm import Session
from sqlalchemy.orm import joinedload

from app.models.region import Region
from app.models.region_mapping import RegionMapping


class RegionRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_region_by_code(
        self,
        region_code: str,
    ) -> Region | None:
        return (
            self.db.query(Region)
            .options(joinedload(Region.mappings))
            .filter(
                Region.region_code == region_code,
            )
            .first()
        )

    def get_regions_by_admin_code(
        self,
        admin_code: str,
    ) -> list[Region]:
        return (
            self.db.query(Region)
            .join(
                RegionMapping,
                Region.region_code
                == RegionMapping.region_code,
            )
            .filter(
                RegionMapping.admin_code == admin_code,
            )
            .all()
        )

    def get_region_codes_by_admin_code(
        self,
        admin_code: str,
    ) -> list[str]:
        rows = (
            self.db.query(
                RegionMapping.region_code,
            )
            .filter(
                RegionMapping.admin_code == admin_code,
            )
            .all()
        )

        return [
            row.region_code
            for row in rows
        ]