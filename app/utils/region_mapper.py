from sqlalchemy.orm import Session

from app.models.region import Region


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

    @staticmethod
    def find_sigungu_code(
        db: Session,
        sigungu_name: str,
    ) -> str | None:

        region = (
            db.query(Region)
            .filter(
                Region.sigungu_name == sigungu_name,
            )
            .first()
        )

        if region is None:
            return None

        return region.sigungu_code

    @staticmethod
    def find_regions_by_sigungu(
        db: Session,
        sigungu_code: str,
    ) -> list[Region]:

        return (
            db.query(Region)
            .filter(
                Region.sigungu_code == sigungu_code,
            )
            .all()
        )