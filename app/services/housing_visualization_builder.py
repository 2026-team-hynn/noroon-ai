from collections import Counter

from sqlalchemy.orm import Session

from app.repositories.raw_dataset_repository import (
    RawDatasetRepository,
)


class HousingVisualizationBuilder:

    HOUSING_TYPES = (
        "officetel",
        "rowhouse",
        "apartment",
    )

    DEAL_YMDS = (
        "202408",
        "202409",
        "202410",
        "202411",
        "202412",
        "202501",
        "202502",
        "202503",
        "202504",
        "202505",
        "202506",
        "202507",
    )

    @classmethod
    def build(
        cls,
        db: Session,
        region_code: str,
    ) -> dict:

        region_result = {}

        for housing_type in cls.HOUSING_TYPES:

            region_values = (
                RawDatasetRepository
                .find_housing_values_by_region_deal_ymds(
                    db=db,
                    region_code=region_code,
                    housing_type=housing_type,
                    deal_ymds=cls.DEAL_YMDS,
                )
            )

            region_result[housing_type] = (
                cls._build_region_statistics(
                    region_values,
                )
            )

        seoul_result = {}

        for housing_type in cls.HOUSING_TYPES:

            count, average = (
                RawDatasetRepository
                .find_housing_stats_seoul_deal_ymds(
                    db=db,
                    housing_type=housing_type,
                    deal_ymds=cls.DEAL_YMDS,
                )
            )

            seoul_result[housing_type] = (
                cls._build_seoul_statistics(
                    count=count,
                    average=average,
                )
            )

        return {
            "region": region_result,
            "seoul": seoul_result,
        }

    @staticmethod
    def _build_region_statistics(
        values: list[float],
    ) -> dict:

        if not values:

            return {
                "count": 0,
                "value": None,
            }

        mode = (
            Counter(values)
            .most_common(1)[0][0]
        )

        return {
            "count": len(values),
            "value": round(
                mode,
                2,
            ),
        }

    @staticmethod
    def _build_seoul_statistics(
        count: int,
        average: float | None,
    ) -> dict:

        if count == 0 or average is None:

            return {
                "count": 0,
                "average": None,
            }

        return {
            "count": count,
            "average": round(
                average,
                2,
            ),
        }
