from collections import defaultdict

from sqlalchemy.orm import Session

from app.repositories.dataset_repository import (
    DatasetRepository,
)
from app.utils.region_mapper import (
    RegionMapper,
)


class NoiseService:

    DATASET_CODE = "noise"
    DATA_VERSION = "2025"

    @classmethod
    def group_by_district(
        cls,
        rows: list[dict],
    ) -> dict[str, int]:

        grouped = defaultdict(int)

        for row in rows:

            grouped[
                row["district_name"]
            ] += int(
                row["complaint_count"]
            )

        return dict(grouped)

    @classmethod
    def save_noise_metrics(
        cls,
        db: Session,
        district_name: str,
        complaint_count: int,
    ) -> None:

        sigungu_code = (
            RegionMapper.find_sigungu_code(
                db=db,
                sigungu_name=district_name,
            )
        )

        if sigungu_code is None:
            print(
                f"[WARN] sigungu not found : {district_name}"
            )
            return

        regions = (
            RegionMapper.find_regions_by_sigungu(
                db=db,
                sigungu_code=sigungu_code,
            )
        )

        if not regions:
            print(
                f"[WARN] no regions : {district_name}"
            )
            return

        for region in regions:

            DatasetRepository.upsert_metric(
                db=db,
                dataset_code=cls.DATASET_CODE,
                region_code=region.region_code,
                metric_key="noise_complaint_count",
                metric_value=float(
                    complaint_count
                ),
                aggregation_method="district_copy",
                normalization_method=None,
                data_version=cls.DATA_VERSION,
            )

        print(
            f"[OK] {district_name} -> {len(regions)} regions"
        )