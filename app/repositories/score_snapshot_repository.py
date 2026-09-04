from sqlalchemy.orm import Session

from app.models.region_score_snapshot import (
    RegionScoreSnapshot,
)


class ScoreSnapshotRepository:
    @staticmethod
    def delete_by_version(
        db: Session,
        feature_version: str,
        model_version: str,
    ) -> int:
        return (
            db.query(RegionScoreSnapshot)
            .filter(
                RegionScoreSnapshot.feature_version == feature_version,
                RegionScoreSnapshot.model_version == model_version,
            )
            .delete(synchronize_session=False)
        )

    def upsert(
        self,
        db: Session,
        snapshot: dict,
        feature_version: str,
        model_version: str,
    ) -> RegionScoreSnapshot:
        entity = (
            db.query(RegionScoreSnapshot)
            .filter(
                RegionScoreSnapshot.region_code == snapshot["region_code"],
                RegionScoreSnapshot.feature_version == feature_version,
                RegionScoreSnapshot.model_version == model_version,
            )
            .first()
        )

        if entity is None:
            entity = RegionScoreSnapshot(
                region_code=snapshot["region_code"],
                feature_version=feature_version,
                model_version=model_version,
            )

            db.add(entity)

        entity.noise_score = snapshot["noise_score"]

        entity.safety_score = snapshot["safety_score"]

        entity.convenience_score = snapshot["convenience_score"]

        entity.education_score = None

        entity.traffic_score = snapshot["traffic_score"]

        entity.base_score = snapshot["base_score"]

        return entity
