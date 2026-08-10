from sqlalchemy.orm import Session

from app.models.region_feature import RegionFeature


class FeatureRepository:

    def upsert(
        self,
        db: Session,
        feature: dict,
        data_version: str,
    ) -> RegionFeature:

        entity = (
            db.query(RegionFeature)
            .filter(
                RegionFeature.region_code
                == feature["region_code"],
                RegionFeature.feature_version
                == data_version,
            )
            .first()
        )

        if entity is None:
            entity = RegionFeature(
                region_code=feature["region_code"],
                feature_version=data_version,
            )
            db.add(entity)

        entity.housing_score = feature[
            "housing_score"
        ]

        entity.noise_score = feature[
            "noise_score"
        ]

        entity.safety_score = feature[
            "safety_score"
        ]

        entity.convenience_score = feature[
            "convenience_score"
        ]

        entity.base_score = feature[
            "base_score"
        ]

        return entity