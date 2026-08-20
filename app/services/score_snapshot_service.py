from sqlalchemy.orm import Session

from app.models.region_feature import RegionFeature
from app.repositories.score_snapshot_repository import (
    ScoreSnapshotRepository,
)


class ScoreSnapshotService:

    def __init__(self):
        self.repository = (
            ScoreSnapshotRepository()
        )

    def build(
        self,
        db: Session,
        feature_version: str,
        model_version: str,
    ) -> int:

        features = (
            db.query(RegionFeature)
            .filter(
                RegionFeature.feature_version
                == feature_version,
            )
            .all()
        )

        saved_count = 0

        for feature in features:

            snapshot = {
                "region_code": (
                    feature.region_code
                ),
                "noise_score": (
                    feature.noise_score
                ),
                "safety_score": (
                    feature.safety_score
                ),
                "convenience_score": (
                    feature.convenience_score
                ),
                "education_score": (
                    feature.education_score
                ),
                "traffic_score": (
                    feature.traffic_score
                ),
                "base_score": (
                    feature.base_score
                ),
            }

            self.repository.upsert(
                db=db,
                snapshot=snapshot,
                feature_version=feature_version,
                model_version=model_version,
            )

            saved_count += 1

        db.commit()

        return saved_count