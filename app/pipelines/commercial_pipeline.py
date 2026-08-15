from collections import defaultdict
from datetime import datetime

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.constants.dataset import DatasetCode
from app.core.constants.metric import MetricKey
from app.repositories.raw_dataset_repository import (
    RawDatasetRepository,
)
from app.services.collectors.commercial_collector import (
    CommercialCollector,
)
from app.services.commercial_category_mapper import (
    CommercialCategoryMapper,
)
from app.services.commercial_cleaned_dataset_service import (
    CommercialCleanedDatasetService,
)
from app.services.commercial_report import (
    CommercialReport,
)
from app.utils.logger import get_logger


logger = get_logger(__name__)


class CommercialPipeline:

    DATASET_CODE = DatasetCode.COMMERCIAL

    RAW_PERIOD_KEY = "STANDARD_YM"

    METRIC_KEYS = (
        MetricKey.RESTAURANT_COUNT,
        MetricKey.CONVENIENCE_FACILITY_COUNT,
        MetricKey.MEDICAL_FACILITY_COUNT,
        MetricKey.EDUCATION_LEISURE_FACILITY_COUNT,
    )

    @classmethod
    def run(
        cls,
        db: Session,
    ) -> None:

        logger.info(
            "===== Commercial Pipeline Started ====="
        )

        standard_ym = (
            settings.COMMERCIAL_STANDARD_YM
        )

        grouped = cls._load_grouped(
            db=db,
            standard_ym=standard_ym,
        )

        logger.info(
            "Commercial grouped data prepared "
            "(regions=%s)",
            len(grouped),
        )

        # ----------------------------------------------
        # API에서 새로 수집한 경우에만 Raw Cache 저장
        # ----------------------------------------------

        cache_exists = cls._cache_exists(
            db=db,
            standard_ym=standard_ym,
        )

        if not cache_exists:

            cls._save_raw_cache(
                db=db,
                grouped=grouped,
                standard_ym=standard_ym,
            )

        # ----------------------------------------------
        # Cleaned 저장
        # ----------------------------------------------

        cls._save_cleaned(
            db=db,
            grouped=grouped,
        )

        db.commit()

        # ----------------------------------------------
        # Report
        # ----------------------------------------------

        restaurant_count = sum(
            metrics.get(
                MetricKey.RESTAURANT_COUNT,
                0,
            )
            for metrics in grouped.values()
        )

        convenience_count = sum(
            metrics.get(
                MetricKey.CONVENIENCE_FACILITY_COUNT,
                0,
            )
            for metrics in grouped.values()
        )

        medical_count = sum(
            metrics.get(
                MetricKey.MEDICAL_FACILITY_COUNT,
                0,
            )
            for metrics in grouped.values()
        )

        education_count = sum(
            metrics.get(
                MetricKey.EDUCATION_LEISURE_FACILITY_COUNT,
                0,
            )
            for metrics in grouped.values()
        )

        CommercialReport.print_summary(
            restaurant_count=restaurant_count,
            convenience_count=convenience_count,
            medical_count=medical_count,
            education_count=education_count,
            saved_region_count=len(grouped),
        )

        logger.info(
            "===== Commercial Pipeline Finished ====="
        )

    # ==================================================
    # Load
    # ==================================================

    @classmethod
    def _load_grouped(
        cls,
        db: Session,
        standard_ym: str,
    ) -> dict[str, dict[str, int]]:

        if cls._cache_exists(
            db=db,
            standard_ym=standard_ym,
        ):

            logger.info(
                "Commercial aggregated Raw cache exists. "
                "Commercial API call skipped."
            )

            return cls._load_grouped_from_raw(
                db=db,
                standard_ym=standard_ym,
            )

        # ----------------------------------------------
        # Cache 없음 → API 수집
        # ----------------------------------------------

        logger.info(
            "Commercial aggregated Raw cache missing. "
            "Starting Commercial API collection."
        )

        collector = CommercialCollector()

        rows = collector.collect()

        logger.info(
            "Commercial API collection completed "
            "(rows=%s)",
            len(rows),
        )

        return cls._aggregate_rows(
            rows=rows,
        )

    # ==================================================
    # Cache Check
    # ==================================================

    @classmethod
    def _cache_exists(
        cls,
        db: Session,
        standard_ym: str,
    ) -> bool:

        counts = []

        for metric_key in cls.METRIC_KEYS:

            count = (
                RawDatasetRepository.count_by_dataset_and_period(
                    db=db,
                    dataset_code=cls.DATASET_CODE,
                    metric_key=metric_key,
                    period_key=cls.RAW_PERIOD_KEY,
                    period_value=standard_ym,
                )
            )

            logger.info(
                "Commercial Raw cache check "
                "(metric=%s count=%s)",
                metric_key,
                count,
            )

            counts.append(count)

        return all(
            count > 0
            for count in counts
        )

    # ==================================================
    # API Row Aggregation
    # ==================================================

    @classmethod
    def _aggregate_rows(
        cls,
        rows: list[dict],
    ) -> dict[str, dict[str, int]]:

        grouped = defaultdict(
            lambda: defaultdict(int)
        )

        for row in rows:

            region_code = str(
                row.get(
                    "ldong_cd",
                    "",
                )
            ).strip()

            if not region_code:
                continue

            metric_key = (
                CommercialCategoryMapper.get_metric_key(
                    inds_lcls_cd=row.get(
                        "inds_lcls_cd"
                    ),
                    inds_mcls_cd=row.get(
                        "inds_mcls_cd"
                    ),
                    inds_scls_cd=row.get(
                        "inds_scls_cd"
                    ),
                )
            )

            if metric_key is None:
                continue

            grouped[
                region_code
            ][
                metric_key
            ] += 1

        return {
            region_code: dict(metrics)
            for (
                region_code,
                metrics,
            ) in grouped.items()
        }

    # ==================================================
    # Raw Cache Save
    # ==================================================

    @classmethod
    def _save_raw_cache(
        cls,
        db: Session,
        grouped: dict[str, dict[str, int]],
        standard_ym: str,
    ) -> None:

        collected_at = datetime.now()

        saved_count = 0

        for (
            region_code,
            metrics,
        ) in grouped.items():

            for (
                metric_key,
                metric_value,
            ) in metrics.items():

                if metric_value <= 0:
                    continue

                RawDatasetRepository.save_raw_with_period(
                    db=db,
                    dataset_code=cls.DATASET_CODE,
                    source_region_code=region_code,
                    metric_key=metric_key,
                    metric_value=float(
                        metric_value
                    ),
                    extra_payload={
                        "region_code": region_code,
                        "metric_key": metric_key,
                        "metric_value": metric_value,
                        "STANDARD_YM": standard_ym,
                    },
                    period_key=cls.RAW_PERIOD_KEY,
                    period_value=standard_ym,
                    collected_at=collected_at,
                )

                saved_count += 1

        db.commit()

        logger.info(
            "Commercial aggregated Raw cache saved "
            "(rows=%s)",
            saved_count,
        )

    # ==================================================
    # Raw Cache → Grouped
    # ==================================================

    @classmethod
    def _load_grouped_from_raw(
        cls,
        db: Session,
        standard_ym: str,
    ) -> dict[str, dict[str, int]]:

        grouped = defaultdict(dict)

        for metric_key in cls.METRIC_KEYS:

            raw_rows = (
                RawDatasetRepository.find_by_dataset_and_period(
                    db=db,
                    dataset_code=cls.DATASET_CODE,
                    metric_key=metric_key,
                    period_key=cls.RAW_PERIOD_KEY,
                    period_value=standard_ym,
                )
            )

            for raw_row in raw_rows:

                region_code = str(
                    raw_row.source_region_code
                    or ""
                ).strip()

                if not region_code:
                    continue

                grouped[
                    region_code
                ][
                    metric_key
                ] = int(
                    raw_row.metric_value
                    or 0
                )

        return {
            region_code: dict(metrics)
            for (
                region_code,
                metrics,
            ) in grouped.items()
        }

    # ==================================================
    # Cleaned
    # ==================================================

    @classmethod
    def _save_cleaned(
        cls,
        db: Session,
        grouped: dict[str, dict[str, int]],
    ) -> None:

        saved_region_count = 0

        for (
            region_code,
            metrics,
        ) in grouped.items():

            if not metrics:
                continue

            CommercialCleanedDatasetService.save_region_metrics(
                db=db,
                region_code=region_code,
                metrics=metrics,
             )

            saved_region_count += 1

        logger.info(
            "Commercial Cleaned metrics saved "
            "(regions=%s)",
            saved_region_count,
        )