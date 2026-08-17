from collections import defaultdict

from app.core.database import SessionLocal
from app.core.constants.dataset import DatasetCode
from app.repositories.dataset_repository import (
    DatasetRepository,
)
from app.repositories.raw_dataset_repository import (
    RawDatasetRepository,
)
from app.services.housing_aggregator import (
    HousingAggregator,
)
from app.services.housing_cleaned_dataset_service import (
    HousingCleanedDatasetService,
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

METRIC_VERSION = "2025"


def main() -> None:

    db = SessionLocal()

    try:

        print(
            "===== Housing Metric Build ====="
        )

        print(
            f"period="
            f"{DEAL_YMDS[0]}"
            f"~"
            f"{DEAL_YMDS[-1]}"
        )

        # --------------------------------------------------
        # 1. 12개월 Raw 조회
        # --------------------------------------------------

        raw_rows = (
            RawDatasetRepository
            .find_housing_by_deal_ymds(
                db=db,
                deal_ymds=DEAL_YMDS,
            )
        )

        print(
            f"raw_row_count={len(raw_rows)}"
        )

        # --------------------------------------------------
        # 2. 법정동별 거래 그룹화
        # --------------------------------------------------

        region_rows = defaultdict(
            list
        )

        for row in raw_rows:

            if not row.region_code:
                continue

            payload = (
                row.extra_payload
                or {}
            )

            housing_type = payload.get(
                "housing_type"
            )

            if not housing_type:
                continue

            region_rows[
                row.region_code
            ].append(
                {
                    "housing_type":
                        housing_type,
                    "monthly_cost":
                        float(
                            row.metric_value
                        )
                        if row.metric_value
                        is not None
                        else None,
                }
            )

        print(
            f"region_count="
            f"{len(region_rows)}"
        )

        # --------------------------------------------------
        # 3. 기존 Housing Metric 삭제
        # --------------------------------------------------

        deleted_count = (
            DatasetRepository
            .delete_metrics_by_dataset_and_version(
                db=db,
                dataset_code=DatasetCode.HOUSING,
                data_version=METRIC_VERSION,
            )
        )

        print(
            f"deleted_metric_count="
            f"{deleted_count}"
        )

        # --------------------------------------------------
        # 4. 12개월 기준 Metric 생성
        # --------------------------------------------------

        saved_region_count = 0
        saved_metric_count = 0

        for (
            region_code,
            rows,
        ) in region_rows.items():

            metrics = (
                HousingAggregator
                .build_metrics(
                    rows
                )
            )

            if not metrics:
                continue

            HousingCleanedDatasetService.save_region_metrics(
                db=db,
                region_code=region_code,
                metrics=metrics,
            )

            saved_region_count += 1
            saved_metric_count += len(
                metrics
            )

        db.commit()

        print(
            "===== Housing Metric Build "
            "Finished ====="
        )

        print(
            f"saved_region_count="
            f"{saved_region_count}"
        )

        print(
            f"saved_metric_count="
            f"{saved_metric_count}"
        )

    except Exception:

        db.rollback()

        raise

    finally:

        db.close()


if __name__ == "__main__":
    main()