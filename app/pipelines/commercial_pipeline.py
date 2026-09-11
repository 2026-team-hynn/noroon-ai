from collections import defaultdict
from datetime import datetime

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.constants.dataset import DatasetCode
from app.core.constants.metric import MetricKey
from app.models.cleaned_dataset_value import (
    CleanedDatasetValue,
)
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

from app.models.region import Region

logger = get_logger(__name__)


class CommercialPipeline:

    DATASET_CODE = DatasetCode.COMMERCIAL

    AREA_DATASET_CODE = DatasetCode.AREA

    AREA_METRIC_KEY = (
        MetricKey.ESTIMATED_LEGAL_DONG_AREA
    )

    AREA_DATA_VERSION = "2025"

    RAW_PERIOD_KEY = "STANDARD_YM"

    METRIC_KEYS = (
        MetricKey.RESTAURANT_COUNT,
        MetricKey.CONVENIENCE_FACILITY_COUNT,
        MetricKey.MEDICAL_FACILITY_COUNT,
        MetricKey.EDUCATION_LEISURE_FACILITY_COUNT,
    )

    PER_AREA_METRIC_MAP = {
        MetricKey.RESTAURANT_COUNT: (
            MetricKey.RESTAURANT_COUNT_PER_AREA
        ),
        MetricKey.CONVENIENCE_FACILITY_COUNT: (
            MetricKey.CONVENIENCE_FACILITY_COUNT_PER_AREA
        ),
        MetricKey.MEDICAL_FACILITY_COUNT: (
            MetricKey.MEDICAL_FACILITY_COUNT_PER_AREA
        ),
        MetricKey.EDUCATION_LEISURE_FACILITY_COUNT: (
            MetricKey.EDUCATION_LEISURE_FACILITY_COUNT_PER_AREA
        ),
    }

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
    # Area Load
    # ==================================================

    @classmethod
    def _load_region_areas(
        cls,
        db: Session,
    ) -> dict[str, float]:

        rows = (
            db.query(
                CleanedDatasetValue.region_code,
                CleanedDatasetValue.metric_value,
            )
            .filter(
                CleanedDatasetValue.dataset_code
                == cls.AREA_DATASET_CODE,
                CleanedDatasetValue.metric_key
                == cls.AREA_METRIC_KEY,
                CleanedDatasetValue.data_version
                == cls.AREA_DATA_VERSION,
            )
            .all()
        )

        region_areas: dict[str, float] = {}

        for row in rows:

            region_code = str(
                row.region_code
            ).strip()

            if not region_code:
                continue

            try:

                area = float(
                    row.metric_value
                )

            except (
                TypeError,
                ValueError,
            ):

                continue

            if area <= 0:
                continue

            region_areas[
                region_code
            ] = area

        logger.info(
            "Commercial area data loaded "
            "(regions=%s data_version=%s)",
            len(region_areas),
            cls.AREA_DATA_VERSION,
        )

        return region_areas

    # ==================================================
    # Cleaned
    # ==================================================

    @classmethod
    def _save_cleaned(
        cls,
        db: Session,
        grouped: dict[str, dict[str, int]],
    ) -> None:

        region_areas = (
            cls._load_region_areas(
                db=db,
            )
        )

        # --------------------------------------------------
        # 서울 전체 법정동 467개를 기준으로 저장
        #
        # 원천 데이터가 있는 지역
        #   -> 실제 시설 개수 저장
        #
        # 원천 데이터가 없는 지역
        #   -> 0 저장
        # --------------------------------------------------

        seoul_region_codes = [
            str(row.region_code).strip()
            for row in (
                db.query(Region.region_code)
                .filter(
                    Region.sido_code == "11"
                )
                .all()
            )
            if row.region_code
        ]

        saved_region_count = 0
        per_area_saved_count = 0
        missing_area_count = 0
        zero_filled_region_count = 0

        for region_code in seoul_region_codes:

            raw_metrics = grouped.get(
                region_code,
                {},
            )

            if not raw_metrics:
                zero_filled_region_count += 1

            metrics = {
                metric_key: int(
                    raw_metrics.get(
                        metric_key,
                        0,
                    )
                )
                for metric_key
                in cls.PER_AREA_METRIC_MAP.keys()
            }

            cleaned_metrics: dict[
                str,
                float,
            ] = {}

            # ------------------------------------------
            # 시설 개수 metric
            # ------------------------------------------

            for (
                metric_key,
                metric_value,
            ) in metrics.items():

                cleaned_metrics[
                    metric_key
                ] = float(
                    metric_value
                )

            # ------------------------------------------
            # 법정동 추정면적 기반 per-area metric
            #
            # 시설 개수 / 법정동 추정면적
            # ------------------------------------------

            area = region_areas.get(
                region_code
            )

            if area is None:

                missing_area_count += 1

                logger.warning(
                    "Commercial area missing "
                    "(region_code=%s)",
                    region_code,
                )

            else:

                for (
                    metric_key,
                    per_area_metric_key,
                ) in cls.PER_AREA_METRIC_MAP.items():

                    metric_value = metrics.get(
                        metric_key,
                        0,
                    )

                    per_area_value = (
                        float(metric_value)
                        / area
                    )

                    cleaned_metrics[
                        per_area_metric_key
                    ] = per_area_value

                    per_area_saved_count += 1

            CommercialCleanedDatasetService.save_region_metrics(
                db=db,
                region_code=region_code,
                metrics=cleaned_metrics,
            )

            saved_region_count += 1

        logger.info(
            "Commercial Cleaned metrics saved "
            "(regions=%s zero_filled=%s "
            "per_area_metrics=%s missing_area=%s)",
            saved_region_count,
            zero_filled_region_count,
            per_area_saved_count,
            missing_area_count,
        )