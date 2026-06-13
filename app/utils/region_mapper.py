from sqlalchemy.orm import Session

from app.models.region import Region
from app.models.region_mapping import RegionMapping


class RegionMapper:
    @staticmethod
    def find_region_code(
        db: Session,
        sigungu_code: str,
        region_name: str,
    ) -> str | None:
        region = (
            db.query(Region)
            .filter(
                Region.sigungu_code == sigungu_code,
                Region.region_name == region_name,
            )
            .first()
        )

        if region is None:
            return None

        return region.region_code

    @staticmethod
    def find_region(
        db: Session,
        sigungu_code: str,
        region_name: str,
    ) -> Region | None:
        return (
            db.query(Region)
            .filter(
                Region.sigungu_code == sigungu_code,
                Region.region_name == region_name,
            )
            .first()
        )