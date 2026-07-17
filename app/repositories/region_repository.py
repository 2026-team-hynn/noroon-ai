from sqlalchemy.orm import Session

from app.models.region import Region


class RegionRepository:

    @staticmethod
    def find_by_region_code(
        db: Session,
        region_code: str,
    ) -> Region | None:

        return (
            db.query(Region)
            .filter(
                Region.region_code == region_code
            )
            .first()
        )

    @staticmethod
    def find_by_sigungu_name(
        db: Session,
        sigungu_name: str,
    ) -> list[Region]:

        return (
            db.query(Region)
            .filter(
                Region.sigungu_name == sigungu_name
            )
            .all()
        )