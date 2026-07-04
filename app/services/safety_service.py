from sqlalchemy.orm import Session

from app.repositories.dataset_repository import (
    DatasetRepository,
)
from app.utils.region_mapper import (
    RegionMapper,
)


class SafetyService:

    DATASET_CODE = "safety"
    DATA_VERSION = "2025"

    @classmethod
    def group_by_district(
        cls,
        rows: list[dict],
    ) -> dict[str, int]:

        grouped = {}

        for row in rows:

            district = row["district_name"]

            grouped.setdefault(
                district,
                0,
            )

            grouped[district] += int(
                row["crime_count"]
            )

        return grouped

    @classmethod
    def save_metrics(
        cls,
        db: Session,
        district_name: str,
        crime_count: int,
    ) -> None:

        regions = RegionMapper.find_regions_by_sigungu_name(
            db=db,
            sigungu_name=district_name,
        )

        print(
            f"[OK] {district_name} -> {len(regions)} regions"
        )

        for region in regions:

            DatasetRepository.upsert_metric(
                db=db,
                dataset_code=cls.DATASET_CODE,
                region_code=region.region_code,
                metric_key="crime_count",
                metric_value=crime_count,
                aggregation_method="district_copy",
                normalization_method=None,
                data_version=cls.DATA_VERSION,
            )