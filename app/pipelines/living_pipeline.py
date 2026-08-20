from collections import defaultdict
from datetime import datetime

from sqlalchemy.orm import Session


from app.core.constants.dataset import (
    DatasetCode,
)

from app.repositories.raw_dataset_repository import (
    RawDatasetRepository,
)


from app.services.collectors.highschool_collector import (
    HighschoolCollector,
)
from app.services.highschool_aggregator import (
    HighschoolAggregator,
)

from app.services.collectors.middleschool_collector import (
    MiddleschoolCollector,
)
from app.services.middleschool_aggregator import (
    MiddleschoolAggregator,
)

from app.services.collectors.elementaryschool_collector import (
    ElementaryschoolCollector,
)
from app.services.elementaryschool_aggregator import (
    ElementaryschoolAggregator,
)
from app.services.collectors.bus_passenger_collector import (
    BusPassengerCollector,
)

from app.services.living_cleaned_dataset_service import (
    LivingCleanedDatasetService,
)


from app.utils.logger import (
    get_logger,
)

from app.utils.region_mapper import (
    RegionMapper,
)

from app.batch.ingest.load_region_mapping import (
    get_region_mapping_for_district,
    load_region_mapping,
)

from app.clients.seoul_district_client import (
    SeoulDistrictClient,
)

from app.core.config import (
    settings,
)

from app.core.constants.metric import MetricKey

logger = get_logger(__name__)


class LivingPipeline:

    DATASET_CODE = DatasetCode.LIVING

    # --------------------------------------------------
    # Traffic
    # --------------------------------------------------

    TRAFFIC_DATASET_CODE = DatasetCode.LIVING

    TRAFFIC_DISTRICT_MASTER_METRIC_KEY = (
    "district_master"
)

    TRAFFIC_DISTRICT_MASTER_REFRESH_DAYS = 365

    TRAFFIC_RAW_METRIC_KEY = (
        "bus_passenger_raw"
    )

    # --------------------------------------------------
    # 학교 Raw Metric Key
    # --------------------------------------------------

    HIGH_SCHOOL_RAW_METRIC_KEY = "highschool_raw"

    MIDDLE_SCHOOL_RAW_METRIC_KEY = "middleschool_raw"

    ELEMENTARY_SCHOOL_RAW_METRIC_KEY = (
        "elementaryschool_raw"
    )

    # --------------------------------------------------
    # 학교 데이터 기준 연도
    #
    # 현재 API에서 확인된 최신 제공 연도 = 2018
    # --------------------------------------------------

    HIGH_SCHOOL_DATA_YEAR = "2018"

    MIDDLE_SCHOOL_DATA_YEAR = "2018"

    ELEMENTARY_SCHOOL_DATA_YEAR = "2016"


    @classmethod
    def run(
        cls,
        db: Session,
        crtr_dd: str,
    ) -> None:

        logger.info(
            "===== Living Pipeline Started ====="
        )

        # --------------------------------------------------
        # 1. 고등학교
        # --------------------------------------------------

        highschool_rows = (
            cls._load_highschool_rows(
                db=db,
            )
        )

        cls.process_school_metrics(
            db=db,
            metric_name="Highschool",
            rows=highschool_rows,
            aggregator=HighschoolAggregator,
        )

        # --------------------------------------------------
        # 2. 중학교
        # --------------------------------------------------

        middleschool_rows = (
            cls._load_middleschool_rows(
                db=db,
            )
        )

        cls.process_school_metrics(
            db=db,
            metric_name="Middleschool",
            rows=middleschool_rows,
            aggregator=MiddleschoolAggregator,
        )
        # --------------------------------------------------
        # 3. 초등학교
        # --------------------------------------------------

        elementaryschool_rows = (
            cls._load_elementaryschool_rows(
                db=db,
            )
        )

        cls.process_school_metrics(
            db=db,
            metric_name="Elementaryschool",
            rows=elementaryschool_rows,
            aggregator=ElementaryschoolAggregator,
        )
        # --------------------------------------------------
        # 4. Traffic
        # --------------------------------------------------


        cls._load_traffic_metrics(
            db=db,
            crtr_dd=crtr_dd,
        )

        # --------------------------------------------------
        # 5. Commit
        # --------------------------------------------------

        db.commit()

        logger.info(
            "===== Living Pipeline Finished ====="
        )


    # ==================================================
    # Highschool
    # ==================================================

    @classmethod
    def _load_highschool_rows(
        cls,
        db: Session,
    ) -> list[dict]:

        current_year = (
            cls.HIGH_SCHOOL_DATA_YEAR
        )

        raw_count = (
            RawDatasetRepository.count_by_dataset_and_period(
                db=db,
                dataset_code=cls.DATASET_CODE,
                metric_key=(
                    cls.HIGH_SCHOOL_RAW_METRIC_KEY
                ),
                period_key="YEAR",
                period_value=current_year,
            )
        )

        logger.info(
            "Highschool raw cache "
            "(year=%s count=%s)",
            current_year,
            raw_count,
        )

        if raw_count == 0:

            logger.info(
                "Highschool raw cache missing. "
                "Starting Highschool API collection."
            )

            collector = HighschoolCollector()

            collected_rows = (
                collector.collect(
                    target_year=int(
                        current_year
                    )
                )
            )

            logger.info(
                "Highschool API collection completed "
                "(rows=%s)",
                len(collected_rows),
            )

            cls._save_highschool_raw(
                db=db,
                rows=collected_rows,
            )

        else:

            logger.info(
                "Highschool raw cache exists. "
                "Highschool API call skipped."
            )

        return cls._get_highschool_rows_from_raw(
            db=db,
            year=current_year,
        )


    @classmethod
    def _save_highschool_raw(
        cls,
        db: Session,
        rows: list[dict],
    ) -> None:

        collected_at = datetime.now()

        saved_count = 0

        for row in rows:

            admin_code = str(
                row.get(
                    "admin_code",
                    "",
                )
            ).strip()

            year = str(
                row.get(
                    "year",
                    "",
                )
            ).strip()

            if not admin_code:
                continue

            if not admin_code.startswith("11"):
                continue

            if not year:
                continue

            highschool_count = row.get(
                "highschool_count"
            )

            payload = {
                "YEAR": year,
                "DONG_CD": admin_code,
                "HIGHSCHOOL_COUNT": (
                    highschool_count
                ),
            }

            RawDatasetRepository.save_raw_with_period(
                db=db,
                dataset_code=cls.DATASET_CODE,
                source_region_code=admin_code,
                metric_key=(
                    cls.HIGH_SCHOOL_RAW_METRIC_KEY
                ),
                metric_value=highschool_count,
                extra_payload=payload,
                period_key="YEAR",
                period_value=year,
                collected_at=collected_at,
            )

            saved_count += 1

        db.commit()

        logger.info(
            "Highschool raw data saved "
            "(rows=%s)",
            saved_count,
        )


    @classmethod
    def _get_highschool_rows_from_raw(
        cls,
        db: Session,
        year: str,
    ) -> list[dict]:

        raw_rows = (
            RawDatasetRepository.find_by_dataset_and_period(
                db=db,
                dataset_code=cls.DATASET_CODE,
                metric_key=(
                    cls.HIGH_SCHOOL_RAW_METRIC_KEY
                ),
                period_key="YEAR",
                period_value=year,
            )
        )

        rows = []

        for raw_row in raw_rows:

            payload = (
                raw_row.extra_payload
                or {}
            )

            admin_code = str(
                raw_row.source_region_code
                or payload.get(
                    "DONG_CD",
                    "",
                )
            ).strip()

            highschool_count = (
                raw_row.metric_value
            )

            if highschool_count is None:

                highschool_count = payload.get(
                    "HIGHSCHOOL_COUNT"
                )

            if not admin_code:
                continue

            if highschool_count is None:
                continue

            try:

                highschool_count = float(
                    highschool_count
                )

            except (
                TypeError,
                ValueError,
            ):
                continue

            rows.append(
                {
                    "admin_code": admin_code,
                    "year": int(year),
                    "highschool_count": (
                        highschool_count
                    ),
                }
            )

        logger.info(
            "Highschool rows prepared from Raw "
            "(rows=%s)",
            len(rows),
        )

        return rows


    # ==================================================
    # Middleschool
    # ==================================================

    @classmethod
    def _load_middleschool_rows(
        cls,
        db: Session,
    ) -> list[dict]:

        current_year = (
            cls.MIDDLE_SCHOOL_DATA_YEAR
        )

        raw_count = (
            RawDatasetRepository.count_by_dataset_and_period(
                db=db,
                dataset_code=cls.DATASET_CODE,
                metric_key=(
                    cls.MIDDLE_SCHOOL_RAW_METRIC_KEY
                ),
                period_key="YEAR",
                period_value=current_year,
            )
        )

        logger.info(
            "Middleschool raw cache "
            "(year=%s count=%s)",
            current_year,
            raw_count,
        )

        if raw_count == 0:

            logger.info(
                "Middleschool raw cache missing. "
                "Starting Middleschool API collection."
            )

            collector = MiddleschoolCollector()

            collected_rows = (
                collector.collect(
                    target_year=int(
                        current_year
                    )
                )
            )

            logger.info(
                "Middleschool API collection completed "
                "(rows=%s)",
                len(collected_rows),
            )

            cls._save_middleschool_raw(
                db=db,
                rows=collected_rows,
            )

        else:

            logger.info(
                "Middleschool raw cache exists. "
                "Middleschool API call skipped."
            )

        return cls._get_middleschool_rows_from_raw(
            db=db,
            year=current_year,
        )


    @classmethod
    def _save_middleschool_raw(
        cls,
        db: Session,
        rows: list[dict],
    ) -> None:

        collected_at = datetime.now()

        saved_count = 0

        for row in rows:

            admin_code = str(
                row.get(
                    "admin_code",
                    "",
                )
            ).strip()

            year = str(
                row.get(
                    "year",
                    "",
                )
            ).strip()

            if not admin_code:
                continue

            if not admin_code.startswith("11"):
                continue

            if not year:
                continue

            middleschool_count = row.get(
                "middleschool_count"
            )

            payload = {
                "YEAR": year,
                "DONG_CD": admin_code,
                "MIDDLESCHOOL_COUNT": (
                    middleschool_count
                ),
            }

            RawDatasetRepository.save_raw_with_period(
                db=db,
                dataset_code=cls.DATASET_CODE,
                source_region_code=admin_code,
                metric_key=(
                    cls.MIDDLE_SCHOOL_RAW_METRIC_KEY
                ),
                metric_value=middleschool_count,
                extra_payload=payload,
                period_key="YEAR",
                period_value=year,
                collected_at=collected_at,
            )

            saved_count += 1

        db.commit()

        logger.info(
            "Middleschool raw data saved "
            "(rows=%s)",
            saved_count,
        )


    @classmethod
    def _get_middleschool_rows_from_raw(
        cls,
        db: Session,
        year: str,
    ) -> list[dict]:

        raw_rows = (
            RawDatasetRepository.find_by_dataset_and_period(
                db=db,
                dataset_code=cls.DATASET_CODE,
                metric_key=(
                    cls.MIDDLE_SCHOOL_RAW_METRIC_KEY
                ),
                period_key="YEAR",
                period_value=year,
            )
        )

        rows = []

        for raw_row in raw_rows:

            payload = (
                raw_row.extra_payload
                or {}
            )

            admin_code = str(
                raw_row.source_region_code
                or payload.get(
                    "DONG_CD",
                    "",
                )
            ).strip()

            middleschool_count = (
                raw_row.metric_value
            )

            if middleschool_count is None:

                middleschool_count = payload.get(
                    "MIDDLESCHOOL_COUNT"
                )

            if not admin_code:
                continue

            if middleschool_count is None:
                continue

            try:

                middleschool_count = float(
                    middleschool_count
                )

            except (
                TypeError,
                ValueError,
            ):
                continue

            rows.append(
                {
                    "admin_code": admin_code,
                    "year": int(year),
                    "middleschool_count": (
                        middleschool_count
                    ),
                }
            )

        logger.info(
            "Middleschool rows prepared from Raw "
            "(rows=%s)",
            len(rows),
        )

        return rows


    # ==================================================
    # Elementaryschool
    # ==================================================

    @classmethod
    def _load_elementaryschool_rows(
        cls,
        db: Session,
    ) -> list[dict]:

        current_year = (
            cls.ELEMENTARY_SCHOOL_DATA_YEAR
        )

        raw_count = (
            RawDatasetRepository.count_by_dataset_and_period(
                db=db,
                dataset_code=cls.DATASET_CODE,
                metric_key=(
                    cls.ELEMENTARY_SCHOOL_RAW_METRIC_KEY
                ),
                period_key="YEAR",
                period_value=current_year,
            )
        )

        logger.info(
            "Elementaryschool raw cache "
            "(year=%s count=%s)",
            current_year,
            raw_count,
        )

        if raw_count == 0:

            logger.info(
                "Elementaryschool raw cache missing. "
                "Starting Elementaryschool API collection."
            )

            collector = ElementaryschoolCollector()

            collected_rows = (
                collector.collect(
                    target_year=int(
                        current_year
                    )
                )
            )

            logger.info(
                "Elementaryschool API collection completed "
                "(rows=%s)",
                len(collected_rows),
            )

            cls._save_elementaryschool_raw(
                db=db,
                rows=collected_rows,
            )

        else:

            logger.info(
                "Elementaryschool raw cache exists. "
                "Elementaryschool API call skipped."
            )

        return cls._get_elementaryschool_rows_from_raw(
            db=db,
            year=current_year,
        )


    @classmethod
    def _save_elementaryschool_raw(
        cls,
        db: Session,
        rows: list[dict],
    ) -> None:

        collected_at = datetime.now()

        saved_count = 0

        for row in rows:

            admin_code = str(
                row.get(
                    "admin_code",
                    "",
                )
            ).strip()

            year = str(
                row.get(
                    "year",
                    "",
                )
            ).strip()

            if not admin_code:
                continue

            if not year:
                continue

            elementaryschool_count = row.get(
                "elementaryschool_count"
            )

            payload = {
                "YEAR": year,
                "DONG_CD": admin_code,
                "ELEMENTARYSCHOOL_COUNT": (
                    elementaryschool_count
                ),
            }

            RawDatasetRepository.save_raw_with_period(
                db=db,
                dataset_code=cls.DATASET_CODE,
                source_region_code=admin_code,
                metric_key=(
                    cls.ELEMENTARY_SCHOOL_RAW_METRIC_KEY
                ),
                metric_value=elementaryschool_count,
                extra_payload=payload,
                period_key="YEAR",
                period_value=year,
                collected_at=collected_at,
            )

            saved_count += 1

        db.commit()

        logger.info(
            "Elementaryschool raw data saved "
            "(rows=%s)",
            saved_count,
        )


    @classmethod
    def _get_elementaryschool_rows_from_raw(
        cls,
        db: Session,
        year: str,
    ) -> list[dict]:

        raw_rows = (
            RawDatasetRepository.find_by_dataset_and_period(
                db=db,
                dataset_code=cls.DATASET_CODE,
                metric_key=(
                    cls.ELEMENTARY_SCHOOL_RAW_METRIC_KEY
                ),
                period_key="YEAR",
                period_value=year,
            )
        )

        rows = []

        for raw_row in raw_rows:

            payload = (
                raw_row.extra_payload
                or {}
            )

            admin_code = str(
                raw_row.source_region_code
                or payload.get(
                    "DONG_CD",
                    "",
                )
            ).strip()

            elementaryschool_count = (
                raw_row.metric_value
            )

            if elementaryschool_count is None:

                elementaryschool_count = payload.get(
                    "ELEMENTARYSCHOOL_COUNT"
                )

            if not admin_code:
                continue

            if elementaryschool_count is None:
                continue

            try:

                elementaryschool_count = float(
                    elementaryschool_count
                )

            except (
                TypeError,
                ValueError,
            ):

                continue

            rows.append(
                {
                    "admin_code": admin_code,
                    "year": int(year),
                    "elementaryschool_count": (
                        elementaryschool_count
                    ),
                }
            )

        logger.info(
            "Elementaryschool rows prepared from Raw "
            "(rows=%s)",
            len(rows),
        )

        return rows


    # ==================================================
    # 공통 Metric 처리
    # ==================================================
    @classmethod
    def process_school_metrics(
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

        region_metric_rows = defaultdict(list)

        mapped_count = 0
        failed_count = 0

        for row in rows:

            admin_code = str(
                row.get("admin_code", "")
            ).strip()

            if not admin_code:
                failed_count += 1
                continue

            # --------------------------------------------------
            # 학교 API DONG_CD는 자치구 단위 코드
            #
            # 예:
            # 1111000000 → 종로구
            # 1114000000 → 중구
            #
            # Region.sigungu_code는 앞 5자리
            # --------------------------------------------------

            if len(admin_code) != 10:
                failed_count += 1
                continue

            # 서울시 데이터만 사용
            if not admin_code.startswith("11"):
                continue

            # 서울 전체 코드는 자치구/법정동 Metric으로 전개하지 않음
            if admin_code == "1100000000":
                continue

            sigungu_code = admin_code[:5]

            regions = RegionMapper.find_regions_by_sigungu(
                db=db,
                sigungu_code=sigungu_code,
            )

            if not regions:
                logger.warning(
                    "%s region mapping failed "
                    "(admin_code=%s sigungu_code=%s)",
                    metric_name,
                    admin_code,
                    sigungu_code,
                )

                failed_count += 1
                continue

            # --------------------------------------------------
            # 자치구 단위 학교 데이터를
            # 해당 자치구의 모든 법정동에 연결
            # --------------------------------------------------

            for region in regions:

                region_metric_rows[
                    region.region_code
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

        saved_count = 0

        for (
            region_code,
            region_rows,
        ) in region_metric_rows.items():

            metrics = aggregator.build_metrics(
                region_rows
            )

            if not metrics:
                continue

            LivingCleanedDatasetService.save_region_metrics(
                db=db,
                region_code=region_code,
                metrics=metrics,
            )

            saved_count += 1

        logger.info(
            "%s metrics saved (regions=%s)",
            metric_name,
            saved_count,
        )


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

        mapped_count = 0

        failed_count = 0

        region_rows = defaultdict(list)

        # --------------------------------------------------
        # 법정동 매핑
        # --------------------------------------------------

        for row in rows:

            admin_code = str(
                row.get(
                    "admin_code",
                    "",
                )
            ).strip()

            if not admin_code:

                failed_count += 1

                continue

            region_code = (
                RegionMapper.find_region_code_by_legal_dong_code(
                    db=db,
                    legal_dong_code=admin_code,
                )
            )

            if region_code is None:

                failed_count += 1

                logger.warning(
                    "%s region mapping failed "
                    "(admin_code=%s)",
                    metric_name,
                    admin_code,
                )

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
        # 법정동별 Metric 생성 및 저장
        # --------------------------------------------------

        saved_count = 0

        for (
            region_code,
            region_metric_rows,
        ) in region_rows.items():

            metrics = (
                aggregator.build_metrics(
                    region_metric_rows
                )
            )

            if not metrics:
                continue

            LivingCleanedDatasetService.save_region_metrics(
                db=db,
                region_code=region_code,
                metrics=metrics,
            )

            saved_count += 1


        logger.info(
            "%s metrics saved "
            "(regions=%s)",
            metric_name,
            saved_count,
        )

    @classmethod
    def _load_district_master(
        cls,
        db: Session,
    ) -> list[dict]:

        is_fresh = (
            RawDatasetRepository.is_fresh(
                db=db,
                dataset_code=cls.TRAFFIC_DATASET_CODE,
                metric_key=(
                    cls.TRAFFIC_DISTRICT_MASTER_METRIC_KEY
                ),
                refresh_days=(
                    cls.TRAFFIC_DISTRICT_MASTER_REFRESH_DAYS
                ),
            )
        )

        if is_fresh:

            logger.info(
                "District master cache is fresh. "
                "API call skipped."
            )

            return cls._get_cached_district_rows(
                db=db,
            )

        logger.info(
            "District master cache is missing "
            "or expired. "
            "Starting District API collection."
        )

        district_client = SeoulDistrictClient(
            api_key=settings.SEOUL_DISTRICT_API_KEY,
        )

        district_rows = district_client.get_districts(
            start_index=1,
            end_index=1000,
        )

        district_rows = [
            row
            for row in district_rows
            if (
                str(
                    row.get("DONG_ID", "")
                ).strip().isdigit()
                and len(
                    str(
                        row.get("DONG_ID", "")
                    ).strip()
                ) == 8
            )
        ]

        collected_at = datetime.now()

        saved_count = 0

        for row in district_rows:

            dong_id = str(
                row.get("DONG_ID", "")
            ).strip()

            RawDatasetRepository.save_raw(
                db=db,
                dataset_code=cls.TRAFFIC_DATASET_CODE,
                source_region_code=dong_id,
                metric_key=(
                    cls.TRAFFIC_DISTRICT_MASTER_METRIC_KEY
                ),
                metric_value=None,
                extra_payload={
                    "DONG_ID": dong_id,
                    "DONG_NM": row.get(
                        "DONG_NM"
                    ),
                    "CGG_NM": row.get(
                        "CGG_NM"
                    ),
                    "CTPV_NM": row.get(
                        "CTPV_NM"
                    ),
                },
                collected_at=collected_at,
            )

            saved_count += 1

        db.commit()

        logger.info(
            "District master raw data saved "
            "(rows=%s)",
            saved_count,
        )

        return district_rows

    @classmethod
    def _get_cached_district_rows(
        cls,
        db: Session,
    ) -> list[dict]:

        rows = (
            RawDatasetRepository.find_by_dataset_and_metric(
                db=db,
                dataset_code=cls.TRAFFIC_DATASET_CODE,
                metric_key=(
                    cls.TRAFFIC_DISTRICT_MASTER_METRIC_KEY
                ),
            )
        )

        district_rows = []

        for row in rows:

            payload = (
                row.extra_payload or {}
            )

            dong_id = str(
                payload.get("DONG_ID", "")
            ).strip()

            if len(dong_id) != 8:
                continue

            district_rows.append(
                {
                    "DONG_ID": dong_id,
                    "DONG_NM": payload.get(
                        "DONG_NM"
                    ),
                    "CGG_NM": payload.get(
                        "CGG_NM"
                    ),
                    "CTPV_NM": payload.get(
                        "CTPV_NM"
                    ),
                }
            )

        return district_rows

    @classmethod
    def _load_traffic_metrics(
        cls,
        db: Session,
        crtr_dd: str,
    ) -> None:

        logger.info(
            "Traffic metrics loading started "
            "(date=%s)",
            crtr_dd,
        )

        data_version = crtr_dd[:4]

        region_mapping = load_region_mapping()

        district_rows = cls._load_district_master(
            db=db,
        )

        district_by_id = {
            str(
                row["DONG_ID"]
            ).strip(): row
            for row in district_rows
        }

        # --------------------------------------------------
        # 2. Bus Passenger Raw Cache
        # --------------------------------------------------

        raw_count = (
            RawDatasetRepository.count_by_dataset_and_date(
                db=db,
                dataset_code=cls.TRAFFIC_DATASET_CODE,
                metric_key=cls.TRAFFIC_RAW_METRIC_KEY,
                collected_date=crtr_dd,
            )
        )

        logger.info(
            "Traffic raw cache "
            "(date=%s count=%s)",
            crtr_dd,
            raw_count,
        )

        if raw_count == 0:

            logger.info(
                "Traffic raw cache missing. "
                "Starting Bus Passenger API collection."
            )

            collector = BusPassengerCollector()

            traffic_rows = collector.collect(
                crtr_dd=crtr_dd,
            )

            logger.info(
                "Bus passenger collection completed "
                "(rows=%s)",
                len(traffic_rows),
            )

            collected_at = datetime.now()

            saved_raw_count = 0

            for row in traffic_rows:

                dong_id = str(
                    row.get(
                        "admin_code",
                        "",
                    )
                ).strip()

                if len(dong_id) != 8:
                    continue

                payload = {
                    "CRTR_DD": row.get(
                        "date"
                    ),
                    "DONG_ID": dong_id,
                    "BUS_PSNG": row.get(
                        "bus_psng"
                    ),
                    "BUS_PSNG_07": row.get(
                        "bus_psng_07"
                    ),
                    "BUS_PSNG_08": row.get(
                        "bus_psng_08"
                    ),
                    "BUS_PSNG_09": row.get(
                        "bus_psng_09"
                    ),
                    "BUS_PSNG_10": row.get(
                        "bus_psng_10"
                    ),
                    "BUS_PSNG_17": row.get(
                        "bus_psng_17"
                    ),
                    "BUS_PSNG_18": row.get(
                        "bus_psng_18"
                    ),
                    "BUS_PSNG_19": row.get(
                        "bus_psng_19"
                    ),
                    "BUS_PSNG_20": row.get(
                        "bus_psng_20"
                    ),
                }

                RawDatasetRepository.save_raw(
                    db=db,
                    dataset_code=cls.TRAFFIC_DATASET_CODE,
                    source_region_code=dong_id,
                    metric_key=cls.TRAFFIC_RAW_METRIC_KEY,
                    metric_value=row.get(
                        "bus_psng"
                    ),
                    extra_payload=payload,
                    collected_at=collected_at,
                )

                saved_raw_count += 1

            db.commit()

            logger.info(
                "Traffic raw data saved "
                "(rows=%s)",
                saved_raw_count,
            )

        else:

            logger.info(
                "Traffic raw cache exists. "
                "Bus Passenger API call skipped."
            )

        # --------------------------------------------------
        # 3. DB Raw 데이터 조회
        # --------------------------------------------------

        raw_rows = (
            RawDatasetRepository.find_by_dataset_and_date(
                db=db,
                dataset_code=cls.TRAFFIC_DATASET_CODE,
                metric_key=cls.TRAFFIC_RAW_METRIC_KEY,
                collected_date=crtr_dd,
            )
        )

        logger.info(
            "Traffic raw data loaded from DB "
            "(rows=%s)",
            len(raw_rows),
        )

        logger.info(
            "Traffic raw data loaded from DB "
            "(rows=%s)",
            len(raw_rows),
        )

        region_metric_rows = defaultdict(list)

        mapped_count = 0
        failed_count = 0

        for raw_row in raw_rows:

            dong_id = str(
                raw_row.source_region_code or ""
            ).strip()

            if len(dong_id) != 8:
                continue

            district_row = district_by_id.get(
                dong_id
            )

            if district_row is None:
                failed_count += 1
                continue

            try:
                mapping = (
                    get_region_mapping_for_district(
                        region_mapping,
                        district_row,
                    )
                )

            except KeyError as e:

                logger.warning(
                    "Living Traffic region mapping failed "
                    "(DONG_ID=%s): %s",
                    dong_id,
                    e,
                )

                failed_count += 1
                continue

            payload = (
                raw_row.extra_payload or {}
            )

            morning_values = [
                float(
                    payload.get(
                        "BUS_PSNG_07",
                        0,
                    )
                    or 0
                ),
                float(
                    payload.get(
                        "BUS_PSNG_08",
                        0,
                    )
                    or 0
                ),
                float(
                    payload.get(
                        "BUS_PSNG_09",
                        0,
                    )
                    or 0
                ),
                float(
                    payload.get(
                        "BUS_PSNG_10",
                        0,
                    )
                    or 0
                ),
            ]

            evening_values = [
                float(
                    payload.get(
                        "BUS_PSNG_17",
                        0,
                    )
                    or 0
                ),
                float(
                    payload.get(
                        "BUS_PSNG_18",
                        0,
                    )
                    or 0
                ),
                float(
                    payload.get(
                        "BUS_PSNG_19",
                        0,
                    )
                    or 0
                ),
                float(
                    payload.get(
                        "BUS_PSNG_20",
                        0,
                    )
                    or 0
                ),
            ]

            district_metrics = {
                MetricKey.BUS_MORNING_PASSENGER: (
                    sum(morning_values) / 4
                ),
                MetricKey.BUS_EVENING_PASSENGER: (
                    sum(evening_values) / 4
                ),
            }

            for region_code in mapping[
                "region_codes"
            ]:

                region_metric_rows[
                    region_code
                ].append(
                    district_metrics
                )

            mapped_count += 1

            saved_region_count = 0

            for (
                region_code,
                district_metrics_list,
            ) in region_metric_rows.items():

                if not district_metrics_list:
                    continue

                morning_passenger = (
                    sum(
                        item[
                            MetricKey.BUS_MORNING_PASSENGER
                        ]
                        for item in district_metrics_list
                    )
                    / len(district_metrics_list)
                )

                evening_passenger = (
                    sum(
                        item[
                            MetricKey.BUS_EVENING_PASSENGER
                        ]
                        for item in district_metrics_list
                    )
                    / len(district_metrics_list)
                )

                LivingCleanedDatasetService.save_region_metrics(
                    db=db,
                    region_code=region_code,
                    metrics={
                        MetricKey.BUS_MORNING_PASSENGER: (
                            morning_passenger
                        ),
                        MetricKey.BUS_EVENING_PASSENGER: (
                            evening_passenger
                        ),
                    },
                    data_version=data_version,
                )

                saved_region_count += 1

            logger.info(
                "Living Traffic metrics saved "
                "(mapped=%s saved_regions=%s failed=%s "
                "data_version=%s)",
                mapped_count,
                saved_region_count,
                failed_count,
                data_version,
            )

        logger.info(
            "Living Traffic metrics saved "
            "(mapped=%s saved_regions=%s failed=%s "
            "data_version=%s)",
            mapped_count,
            saved_region_count,
            failed_count,
            data_version,
        )