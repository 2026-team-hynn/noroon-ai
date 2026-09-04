from sqlalchemy.orm import Session

from app.feature.feature_builder import FeatureBuilder
from app.repositories.feature_repository import FeatureRepository
from app.services.commute_bus_density_service import CommuteBusDensityService


class FeatureService:
    def __init__(self):
        self.builder = FeatureBuilder()
        self.repository = FeatureRepository()
        self.traffic_density_service = CommuteBusDensityService()

    def build(
        self,
        db: Session,
        feature_version: str,
    ) -> int:
        self.traffic_density_service.build(db=db)

        features = self.builder.build(
            db=db,
        )

        self.repository.delete_by_version(
            db=db,
            feature_version=feature_version,
        )

        for feature in features:
            self.repository.upsert(
                db=db,
                feature=feature,
                feature_version=feature_version,
            )

        db.commit()

        return len(features)
