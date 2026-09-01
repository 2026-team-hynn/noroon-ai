from sqlalchemy.orm import Session

from app.feature.feature_builder import FeatureBuilder
from app.repositories.feature_repository import FeatureRepository


class FeatureService:
    def __init__(self):
        self.builder = FeatureBuilder()
        self.repository = FeatureRepository()

    def build(
        self,
        db: Session,
        feature_version: str,
    ) -> int:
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
