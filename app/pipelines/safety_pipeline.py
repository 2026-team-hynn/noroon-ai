from collections import defaultdict
from datetime import datetime

from sqlalchemy.orm import Session

from app.core.constants.dataset import (
    DatasetCode,
)
from app.core.constants.metric import (
    MetricKey,
)
from app.models.cleaned_dataset_value import (
    CleanedDatasetValue,
)
from app.models.region import (
    Region,
)
from app.repositories.raw_dataset_repository import (
    RawDatasetRepository,
)
from app.services.collectors.cctv_collector import (
    CctvCollector,
)
from app.services.collectors.flood_collector import (
    FloodCollector,
)
from app.services.cctv_aggregator import (
    CctvAggregator,
)
from app.services.flood_aggregator import (
    FloodAggregator,
)
from app.services.safety_cleaned_dataset_service import (
    SafetyCleanedDatasetService,
)
from app.utils.logger import (
    get_logger,
)
from app.utils.region_mapper import (
    RegionMapper,
)


logger = get_logger(__name__)


class SafetyPipeline:

    DATASET_CODE = DatasetCode.SAFETY

    AREA_DATASET_CODE = DatasetCode.AREA

    AREA_METRIC_KEY = (
        MetricKey.ESTIMATED_LEGAL_DONG_AREA
    )

    AREA_DATA_VERSION = "2025"

    FLOOD_RAW_METRIC_KEY = (
        "flood_raw"
    )

    CCTV_RAW_METRIC_KEY = (
        "cctv_raw"
    )

    COLLECTION_YEAR_KEY = (
        "COLLECTION_YEAR"
    )

    AREA_DATASET_CODE = DatasetCode.AREA

    AREA_METRIC_KEY = (
        MetricKey.ESTIMATED_LEGAL_DONG_AREA
    )

    AREA_DATA_VERSION = "2025"

    @classmethod
    def run(
        cls,
        db: Session,
    ) -> None:

        logger.info(
            "===== Safety Pipeline Started ====="
        )

        current_year = str(
            datetime.now().year
        )

        # --------------------------------------------------
        # 1. Flood
        # --------------------------------------------------

        flood_rows = (
            cls._load_flood_rows(
                db=db,
                collection_year=current_year,
            )
        )

        cls.process_metrics(
            db=db,
            metric_name="Flood",
            rows=flood_rows,
            aggregator=FloodAggregator,
        )

        # --------------------------------------------------
        # 2. CCTV
        # --------------------------------------------------

        cctv_rows = (
            cls._load_cctv_rows(
                db=db,
                collection_year=current_year,
            )
        )

        cls.process_metrics(
            db=db,
            metric_name="CCTV",
            rows=cctv_rows,
            aggregator=CctvAggregator,
        )

        db.commit()

        logger.info(
            "===== Safety Pipeline Finished ====="
        )

    # ==================================================
    # Flood Raw
    # ==================================================

    @classmethod
    def _load_flood_rows(
        cls,
        db: Session,
        collection_year: str,
    ) -> list[dict]:

        raw_count = (
            RawDatasetRepository.count_by_dataset_and_period(
                db=db,
                dataset_code=cls.DATASET_CODE,
                metric_key=cls.FLOOD_RAW_METRIC_KEY,
                period_key=cls.COLLECTION_YEAR_KEY,
                period_value=collection_year,
            )
        )

        logger.info(
            "Flood raw cache "
            "(collection_year=%s count=%s)",
            collection_year,
            raw_count,
        )

        # --------------------------------------------------
        # Cache exists
        # --------------------------------------------------

        if raw_count > 0:

            logger.info(
                "Flood raw cache exists. "
                "Flood API call skipped."
            )

            return cls._get_flood_rows_from_raw(
                db=db,
                collection_year=collection_year,
            )

        # --------------------------------------------------
        # API collection
        # --------------------------------------------------

        logger.info(
            "Flood raw cache missing. "
            "Starting Flood API collection."
        )

        collector = FloodCollector()

        rows = collector.collect()

        logger.info(
            "Flood collected admin codes=%s",
            [
                row.get("admin_code")
                for row in rows
            ],
        )

        logger.info(
            "Flood collection completed "
            "(rows=%s)",
            len(rows),
        )

        collected_at = datetime.now()

        saved_count = 0

        for row in rows:

            admin_code = str(
                row.get("admin_code", "")
            ).strip()

            if not admin_code:
                continue

            # 서울 데이터만 Raw 저장
            if not admin_code.startswith("11"):
                continue

            year = str(
                row.get("year", "")
            ).strip()

            if not year:
                continue

            RawDatasetRepository.save_raw_with_period(
                db=db,
                dataset_code=cls.DATASET_CODE,
                source_region_code=admin_code,
                metric_key=cls.FLOOD_RAW_METRIC_KEY,
                metric_value=None,
                extra_payload={
                    "admin_code": admin_code,
                    "year": row.get("year"),
                    "COLLECTION_YEAR": collection_year,
                },
                period_key=cls.COLLECTION_YEAR_KEY,
                period_value=collection_year,
                collected_at=collected_at,
            )

            saved_count += 1

        db.commit()

        logger.info(
            "Flood raw data saved "
            "(rows=%s)",
            saved_count,
        )

        return cls._get_flood_rows_from_raw(
            db=db,
            collection_year=collection_year,
        )

    @classmethod
    def _get_flood_rows_from_raw(
        cls,
        db: Session,
        collection_year: str,
    ) -> list[dict]:

        raw_rows = (
            RawDatasetRepository.find_by_dataset_and_period(
                db=db,
                dataset_code=cls.DATASET_CODE,
                metric_key=cls.FLOOD_RAW_METRIC_KEY,
                period_key=cls.COLLECTION_YEAR_KEY,
                period_value=collection_year,
            )
        )

        rows = []

        for raw_row in raw_rows:

            payload = (
                raw_row.extra_payload
                or {}
            )

            admin_code = str(
                payload.get(
                    "admin_code",
                    raw_row.source_region_code,
                )
            ).strip()

            if not admin_code:
                continue

            if not admin_code.startswith("11"):
                continue

            year = payload.get(
                "year"
            )

            rows.append(
                {
                    "admin_code": admin_code,
                    "year": year,
                }
            )

        logger.info(
            "Flood rows prepared from Raw "
            "(rows=%s)",
            len(rows),
        )

        return rows

    # ==================================================
    # CCTV Raw
    # ==================================================

    @classmethod
    def _load_cctv_rows(
        cls,
        db: Session,
        collection_year: str,
    ) -> list[dict]:

        raw_count = (
            RawDatasetRepository.count_by_dataset_and_period(
                db=db,
                dataset_code=cls.DATASET_CODE,
                metric_key=cls.CCTV_RAW_METRIC_KEY,
                period_key=cls.COLLECTION_YEAR_KEY,
                period_value=collection_year,
            )
        )

        logger.info(
            "CCTV raw cache "
            "(collection_year=%s count=%s)",
            collection_year,
            raw_count,
        )

        # --------------------------------------------------
        # Cache exists
        # --------------------------------------------------

        if raw_count > 0:

            logger.info(
                "CCTV raw cache exists. "
                "CCTV API call skipped."
            )

            return cls._get_cctv_rows_from_raw(
                db=db,
                collection_year=collection_year,
            )

        # --------------------------------------------------
        # API collection
        # --------------------------------------------------

        logger.info(
            "CCTV raw cache missing. "
            "Starting CCTV API collection."
        )

        collector = CctvCollector()

        rows = collector.collect()

        logger.info(
            "CCTV collection completed "
            "(rows=%s)",
            len(rows),
        )

        collected_at = datetime.now()

        saved_count = 0

        for row in rows:

            admin_code = str(
                row.get("admin_code", "")
            ).strip()

            if not admin_code:
                continue

            # 서울 데이터만 Raw 저장
            if not admin_code.startswith("11"):
                continue

            year = str(
                row.get("year", "")
            ).strip()

            if not year:
                continue

            cctv_count = row.get(
                "cctv_count"
            )

            if cctv_count is None:
                continue

            RawDatasetRepository.save_raw_with_period(
                db=db,
                dataset_code=cls.DATASET_CODE,
                source_region_code=admin_code,
                metric_key=cls.CCTV_RAW_METRIC_KEY,
                metric_value=float(
                    cctv_count
                ),
                extra_payload={
                    "admin_code": admin_code,
                    "year": row.get("year"),
                    "cctv_count": float(
                        cctv_count
                    ),
                    "COLLECTION_YEAR": collection_year,
                },
                period_key=cls.COLLECTION_YEAR_KEY,
                period_value=collection_year,
                collected_at=collected_at,
            )

            saved_count += 1

        db.commit()

        logger.info(
            "CCTV raw data saved "
            "(rows=%s)",
            saved_count,
        )

        return cls._get_cctv_rows_from_raw(
            db=db,
            collection_year=collection_year,
        )

    @classmethod
    def _get_cctv_rows_from_raw(
        cls,
        db: Session,
        collection_year: str,
    ) -> list[dict]:

        raw_rows = (
            RawDatasetRepository.find_by_dataset_and_period(
                db=db,
                dataset_code=cls.DATASET_CODE,
                metric_key=cls.CCTV_RAW_METRIC_KEY,
                period_key=cls.COLLECTION_YEAR_KEY,
                period_value=collection_year,
            )
        )

        # --------------------------------------------------
        # 법정동별 추정면적 조회
        #
        # area dataset:
        # estimated_legal_dong_area
        # data_version = 2025
        # --------------------------------------------------

        area_rows = (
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

        region_area: dict[str, float] = {}

        for row in area_rows:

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

            region_area[
                region_code
            ] = area

        logger.info(
            "CCTV area data loaded "
            "(regions=%s)",
            len(region_area),
        )

        # --------------------------------------------------
        # 서울 법정동을 자치구별로 그룹화
        #
        # sigungu_code = Region.sigungu_code
        # --------------------------------------------------

        seoul_regions = (
            db.query(Region)
            .filter(
                Region.sido_code == "11"
            )
            .all()
        )

        regions_by_sigungu: dict[
            str,
            list[Region],
        ] = defaultdict(list)

        for region in seoul_regions:

            sigungu_code = str(
                region.sigungu_code
            ).strip()

            if not sigungu_code:
                continue

            regions_by_sigungu[
                sigungu_code
            ].append(region)

        # --------------------------------------------------
        # 자치구별 추정면적 합계
        # --------------------------------------------------

        sigungu_total_area: dict[
            str,
            float,
        ] = {}

        for sigungu_code, regions in (
            regions_by_sigungu.items()
        ):

            total_area = sum(
                region_area.get(
                    region.region_code,
                    0.0,
                )
                for region in regions
            )

            if total_area > 0:

                sigungu_total_area[
                    sigungu_code
                ] = total_area

        rows = []

        for raw_row in raw_rows:

            payload = (
                raw_row.extra_payload
                or {}
            )

            admin_code = str(
                payload.get(
                    "admin_code",
                    raw_row.source_region_code,
                )
            ).strip()

            if not admin_code:
                continue

            if not admin_code.startswith("11"):
                continue

            cctv_count = payload.get(
                "cctv_count",
                raw_row.metric_value,
            )

            if cctv_count is None:
                continue

            try:
                cctv_count = float(
                    cctv_count
                )
            except (
                TypeError,
                ValueError,
            ):
                continue

            # --------------------------------------------------
            # CCTV API는 자치구 단위 코드 제공
            #
            # 예:
            # 1111000000 -> 종로구
            # 1121500000 -> 광진구
            #
            # Region.sigungu_code는 5자리이므로
            # CCTV 코드 앞 5자리를 사용한다.
            # --------------------------------------------------

            sigungu_code = admin_code[:5]

            regions = (
                regions_by_sigungu.get(
                    sigungu_code,
                    [],
                )
            )

            if not regions:

                logger.warning(
                    "CCTV sigungu mapping failed "
                    "(admin_code=%s "
                    "sigungu_code=%s)",
                    admin_code,
                    sigungu_code,
                )

                continue

            total_area = (
                sigungu_total_area.get(
                    sigungu_code,
                    0.0,
                )
            )

            if total_area <= 0:

                logger.warning(
                    "CCTV area allocation failed: "
                    "sigungu total area is zero "
                    "(admin_code=%s "
                    "sigungu_code=%s)",
                    admin_code,
                    sigungu_code,
                )

                continue

            allocated_count = 0.0

            for region in regions:

                area = region_area.get(
                    region.region_code,
                    0.0,
                )

                if area <= 0:

                    logger.warning(
                        "CCTV area allocation skipped "
                        "for region without area "
                        "(region_code=%s "
                        "sigungu_code=%s)",
                        region.region_code,
                        sigungu_code,
                    )

                    continue

                allocated_cctv = (
                    cctv_count
                    * area
                    / total_area
                )

                allocated_count += (
                    allocated_cctv
                )

                rows.append(
                    {
                        "admin_code": (
                            region.region_code
                        ),
                        "year": payload.get(
                            "year"
                        ),
                        "cctv_count": (
                            allocated_cctv
                        ),
                    }
                )

            logger.info(
                "CCTV area allocation completed "
                "(sigungu_code=%s "
                "source_count=%.4f "
                "allocated_count=%.4f "
                "regions=%s)",
                sigungu_code,
                cctv_count,
                allocated_count,
                len(regions),
            )

        logger.info(
            "CCTV rows prepared from Raw "
            "(raw_rows=%s expanded_rows=%s)",
            len(raw_rows),
            len(rows),
        )

        return rows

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
            "Safety area data loaded "
            "(regions=%s data_version=%s)",
            len(region_areas),
            cls.AREA_DATA_VERSION,
        )

        return region_areas
    
    # ==================================================
    # Mapping + Aggregation + Cleaned
    # ==================================================

    @classmethod
    def process_metrics(
        cls,
        db: Session,
        metric_name: str,
        rows: list[dict],
        aggregator,
    ) -> None:

        logger.info(
            "%s rows=%s",
            metric_name,
            len(rows),
        )

        region_areas = (
            cls._load_region_areas(
                db=db,
            )
            if metric_name == "CCTV"
            else {}
        )

        mapped_count = 0
        failed_count = 0

        region_rows = defaultdict(list)

        for row in rows:

            if metric_name == "CCTV":

                region_code = row[
                    "admin_code"
                ]

            else:

                region_code = (
                    RegionMapper.find_region_code_by_legal_dong_code(
                        db=db,
                        legal_dong_code=row[
                            "admin_code"
                        ],
                    )
                )

            if region_code is None:

                failed_count += 1

                continue

            region_rows[
                region_code
            ].append(
                row
            )

            mapped_count += 1

        logger.info(
            "%s region mapping completed "
            "(mapped=%s failed=%s)",
            metric_name,
            mapped_count,
            failed_count,
        )

        # --------------------------------------------------
        # 서울 467개 법정동 전체를 기준으로 저장
        # 데이터가 없는 지역은 0으로 저장
        # --------------------------------------------------

        seoul_regions = (
            db.query(Region)
            .filter(
                Region.sido_code == "11"
            )
            .all()
        )

        saved_count = 0
        zero_count = 0

        for region in seoul_regions:

            region_metric_rows = (
                region_rows.get(
                    region.region_code,
                    [],
                )
            )

            if region_metric_rows:

                metrics = (
                    aggregator.build_metrics(
                        region_metric_rows
                    )
                )

            else:

                # 해당 지역에 원천 데이터가 없으면
                # 해당 Safety metric을 0으로 저장
                metrics = {
                    (
                        MetricKey.FLOOD_EVENT_COUNT
                        if metric_name == "Flood"
                        else MetricKey.CCTV_COUNT
                    ): 0.0,
                }

                zero_count += 1

            if not metrics:
                continue

            if metric_name == "CCTV":

                area = region_areas.get(
                    region.region_code
                )

                cctv_count = float(
                    metrics.get(
                        MetricKey.CCTV_COUNT,
                        0.0,
                    )
                )

                if area is not None and area > 0:

                    metrics[
                        MetricKey.CCTV_COUNT_PER_AREA
                    ] = (
                        cctv_count / area
                    )

                else:

                    logger.warning(
                        "CCTV area missing "
                        "(region_code=%s)",
                        region.region_code,
                    )

            SafetyCleanedDatasetService.save_region_metrics(
                db=db,
                region_code=region.region_code,
                metrics=metrics,
            )

            saved_count += 1

        logger.info(
            "%s metrics saved "
            "(regions=%s zero_filled=%s)",
            metric_name,
            saved_count,
            zero_count,
        )