from sqlalchemy.orm import Session

from app.models.region_feature import RegionFeature


class FeatureRepository:
    @staticmethod
    def delete_by_version(
        db: Session,
        feature_version: str,
    ) -> int:
        return (
            db.query(RegionFeature)
            .filter(RegionFeature.feature_version == feature_version)
            .delete(synchronize_session=False)
        )

    def upsert(
        self,
        db: Session,
        feature: dict,
        feature_version: str,
    ) -> RegionFeature:
        entity = (
            db.query(RegionFeature)
            .filter(
                RegionFeature.region_code == feature["region_code"],
                RegionFeature.feature_version == feature_version,
            )
            .first()
        )

        if entity is None:
            entity = RegionFeature(
                region_code=feature["region_code"],
                feature_version=feature_version,
            )

            db.add(entity)

        entity.noise_score = feature["noise_score"]

        entity.safety_score = feature["safety_score"]

        entity.convenience_score = feature["convenience_score"]

        entity.education_score = None

        entity.traffic_score = feature[
            "traffic_score"
        ]

        entity.base_score = feature["base_score"]

        return entity
