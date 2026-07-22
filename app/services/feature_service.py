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
        data_version: str,
    ) -> int:

        features = self.builder.build(
            db=db,
            data_version=data_version,
        )

        for feature in features:
            self.repository.upsert(
                db=db,
                feature=feature,
                data_version=data_version,
            )

        db.commit()

        return len(features)