from collections import defaultdict
from datetime import datetime

from sqlalchemy.orm import Session

from app.batch.ingest.load_region_mapping import (
    get_region_mapping_for_district,
    load_region_mapping,
)
from app.clients.seoul_district_client import (
    SeoulDistrictClient,
)
from app.core.config import settings
from app.repositories.raw_dataset_repository import (
    RawDatasetRepository,
)
from app.services.collectors.bus_passenger_collector import (
    BusPassengerCollector,
)
from app.services.traffic_cleaned_dataset_service import (
    TrafficCleanedDatasetService,
)
from app.core.constants.metric import MetricKey
from app.utils.logger import get_logger

from app.core.constants.dataset import DatasetCode

logger = get_logger(__name__)


class TrafficPipeline:

    DATASET_CODE = "living"

    BUS_RAW_METRIC_KEY = "bus_passenger_raw"

    DISTRICT_MASTER_METRIC_KEY = "district_master"

    DISTRICT_MASTER_REFRESH_DAYS = 365

    @classmethod
    def run(
        cls,
        db: Session,
        crtr_dd: str,
    ) -> None:

        logger.info(
            "===== Traffic Pipeline Started ====="
        )

        logger.info(
            "crtr_dd=%s",
            crtr_dd,
        )

        data_version = crtr_dd[:4]

        # --------------------------------------------------
        # 1. KIKmix 지역 매핑 로드
        # --------------------------------------------------

        logger.info(
            "Loading KIKmix region mapping..."
        )

        region_mapping = load_region_mapping()

        logger.info(
            "KIKmix region mapping loaded "
            "(count=%s)",
            len(region_mapping),
        )

        # --------------------------------------------------
        # 2. 행정동 마스터 확보
        # --------------------------------------------------

        district_rows = cls._load_district_master(
            db=db,
        )

        district_by_id = {
            str(
                row["DONG_ID"]
            ).strip(): row
            for row in district_rows
        }

        logger.info(
            "District master ready "
            "(8-digit districts=%s)",
            len(district_by_id),
        )

        # --------------------------------------------------
        # 3. 버스 Raw 데이터 확보
        # --------------------------------------------------

        raw_count = (
            RawDatasetRepository.count_by_dataset_and_date(
                db=db,
                dataset_code=cls.DATASET_CODE,
                metric_key=cls.BUS_RAW_METRIC_KEY,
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
                "Traffic raw cache is available. "
                "Bus Passenger API call skipped."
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
                    row.get("admin_code", "")
                ).strip()

                if len(dong_id) != 8:
                    continue

                payload = {
                    "CRTR_DD": row.get("date"),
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
                    dataset_code=cls.DATASET_CODE,
                    source_region_code=dong_id,
                    metric_key=cls.BUS_RAW_METRIC_KEY,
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
                "Traffic raw cache is complete. "
                "Bus Passenger API call skipped."
            )

        # --------------------------------------------------
        # 4. DB Raw 데이터 조회
        # --------------------------------------------------

        raw_rows = (
            RawDatasetRepository.find_by_dataset_and_date(
                db=db,
                dataset_code=cls.DATASET_CODE,
                metric_key=cls.BUS_RAW_METRIC_KEY,
                collected_date=crtr_dd,
            )
        )

        logger.info(
            "Traffic raw data loaded from DB "
            "(rows=%s)",
            len(raw_rows),
        )

        # --------------------------------------------------
        # 5. 법정동별 행정동 Metric 누적
        #
        # 같은 법정동에 여러 행정동이 연결될 수 있으므로
        # 여기서 바로 DB에 저장하지 않는다.
        # --------------------------------------------------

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

                logger.warning(
                    "District master not found "
                    "(DONG_ID=%s)",
                    dong_id,
                )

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
                    "Region mapping failed "
                    "(DONG_ID=%s): %s",
                    dong_id,
                    e,
                )

                failed_count += 1
                continue

            # --------------------------------------------------
            # 6. 출근 / 퇴근 시간대 평균
            #
            # 0도 정상적인 승객수이므로 포함한다.
            # --------------------------------------------------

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

            commute_in = (
                sum(morning_values) / 4
            )

            commute_out = (
                sum(evening_values) / 4
            )

            district_metrics = {
                "commute_in": commute_in,
                "commute_out": commute_out,
            }

            region_codes = mapping[
                "region_codes"
            ]

            logger.info(
                "[%s] %s %s "
                "admin_code=%s "
                "regions=%s "
                "metrics=%s",
                dong_id,
                district_row["CGG_NM"],
                district_row["DONG_NM"],
                mapping["admin_code"],
                len(region_codes),
                district_metrics,
            )

            # --------------------------------------------------
            # 행정동 Metric을 연결된 법정동별로 누적
            # --------------------------------------------------

            for region_code in region_codes:

                region_metric_rows[
                    region_code
                ].append(
                    district_metrics
                )

            mapped_count += 1

        # --------------------------------------------------
        # 7. 법정동별 행정동 Metric 평균 계산 및 저장
        # --------------------------------------------------

        saved_region_count = 0

        for (
            region_code,
            district_metrics_list,
        ) in region_metric_rows.items():

            if not district_metrics_list:
                continue

            commute_in = (
                sum(
                    item["commute_in"]
                    for item in district_metrics_list
                )
                / len(district_metrics_list)
            )

            commute_out = (
                sum(
                    item["commute_out"]
                    for item in district_metrics_list
                )
                / len(district_metrics_list)
            )

            region_metrics = {
                MetricKey.BUS_MORNING_PASSENGER: commute_in,
                MetricKey.BUS_EVENING_PASSENGER: commute_out,
            }

            logger.info(
                "[%s] district_count=%s "
                "final_metrics=%s",
                region_code,
                len(district_metrics_list),
                region_metrics,
            )

            TrafficCleanedDatasetService.save_region_metrics(
                db=db,
                region_code=region_code,
                metrics=region_metrics,
                data_version=data_version,
            )

            saved_region_count += 1

        # --------------------------------------------------
        # 8. Commit
        # --------------------------------------------------

        db.commit()

        logger.info(
            "Traffic metrics saved "
            "(mapped_districts=%s "
            "saved_regions=%s "
            "failed=%s "
            "data_version=%s)",
            mapped_count,
            saved_region_count,
            failed_count,
            data_version,
        )

        logger.info(
            "===== Traffic Pipeline Finished ====="
        )

    @classmethod
    def _load_district_master(
        cls,
        db: Session,
    ) -> list[dict]:

        is_fresh = (
            RawDatasetRepository.is_fresh(
                db=db,
                dataset_code=cls.DATASET_CODE,
                metric_key=cls.DISTRICT_MASTER_METRIC_KEY,
                refresh_days=cls.DISTRICT_MASTER_REFRESH_DAYS,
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
                dataset_code=cls.DATASET_CODE,
                source_region_code=dong_id,
                metric_key=cls.DISTRICT_MASTER_METRIC_KEY,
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
                dataset_code=cls.DATASET_CODE,
                metric_key=cls.DISTRICT_MASTER_METRIC_KEY,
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