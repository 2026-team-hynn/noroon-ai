from collections import defaultdict

from sqlalchemy.orm import Session

from app.core.constants.dataset import DatasetCode
from app.core.constants.metric import MetricKey
from app.models.cleaned_dataset_value import CleanedDatasetValue
from app.models.region import Region

from app.services.collectors.complaint_csv_collector import (
    ComplaintCsvCollector,
)
from app.services.collectors.construction_collector import (
    ConstructionCollector,
)
from app.services.complaint_aggregator import (
    ComplaintAggregator,
)
from app.services.construction_aggregator import (
    ConstructionAggregator,
)
from app.services.noise_cleaned_dataset_service import (
    NoiseCleanedDatasetService,
)
from app.utils.logger import (
    get_logger,
)
from app.utils.region_mapper import (
    RegionMapper,
)

logger = get_logger(__name__)


class NoisePipeline:

    AREA_DATASET_CODE = DatasetCode.AREA
    AREA_METRIC_KEY = MetricKey.ESTIMATED_LEGAL_DONG_AREA
    AREA_DATA_VERSION = "2025"

    @classmethod
    def run(
        cls,
        db: Session,
    ) -> None:

        logger.info("===== Noise Pipeline Started =====")

        complaint_rows = ComplaintCsvCollector.collect()

        construction_collector = ConstructionCollector()

        construction_rows = construction_collector.collect()

        logger.info(
            "Complaint rows=%s",
            len(complaint_rows),
        )

        logger.info(
            "Construction rows=%s",
            len(construction_rows),
        )

        complaint_region_rows = defaultdict(list)

        mapped_count = 0
        failed_count = 0

        for row in complaint_rows:

            sigungu_code = RegionMapper.find_sigungu_code(
                db=db,
                sigungu_name=row["sigungu_name"],
            )

            if sigungu_code is None:
                failed_count += 1
                continue

            regions = RegionMapper.find_regions_by_sigungu(
                db=db,
                sigungu_code=sigungu_code,
            )

            for region in regions:

                complaint_region_rows[region.region_code].append(row)

                mapped_count += 1

        logger.info(
            "Complaint mapping completed " "(mapped=%s failed=%s)",
            mapped_count,
            failed_count,
        )

        seoul_construction_rows = [
            row
            for row in construction_rows
            if str(row.get("admin_code", "")).startswith("11")
        ]

        logger.info(
            "Construction rows filtered for Seoul " "(total=%s seoul=%s)",
            len(construction_rows),
            len(seoul_construction_rows),
        )

        construction_region_rows = defaultdict(list)

        construction_failed = 0

        for row in seoul_construction_rows:

            region_code = RegionMapper.find_region_code_by_region_code(
                db=db,
                region_code=row["admin_code"],
            )

            if region_code is None:
                construction_failed += 1
                continue

            construction_region_rows[region_code].append(row)

        logger.info(
            "Construction mapping completed " "(mapped=%s failed=%s)",
            len(seoul_construction_rows) - construction_failed,
            construction_failed,
        )

        region_codes = set(complaint_region_rows.keys()) | set(
            construction_region_rows.keys()
        )

        (
            region_areas,
            sigungu_areas,
            region_sigungu_codes,
        ) = cls._load_area_context(db)

        saved_count = 0

        for region_code in region_codes:

            metrics = {}

            if region_code in complaint_region_rows:

                metrics.update(
                    ComplaintAggregator.build_metrics(
                        complaint_region_rows[region_code]
                    )
                )

            if region_code in construction_region_rows:

                metrics.update(
                    ConstructionAggregator.build_metrics(
                        construction_region_rows[region_code]
                    )
                )

            if not metrics:
                continue

            area = region_areas.get(region_code)
            complaint_count = metrics.get(MetricKey.NOISE_COMPLAINT_COUNT)
            sigungu_code = region_sigungu_codes.get(region_code)
            sigungu_area = sigungu_areas.get(sigungu_code or "")

            if (
                complaint_count is not None
                and sigungu_area is not None
                and sigungu_area > 0
            ):
                metrics[MetricKey.NOISE_COMPLAINT_COUNT_PER_AREA] = (
                    float(complaint_count) / sigungu_area
                )

            construction_count = float(
                metrics.get(
                    MetricKey.NOISE_CONSTRUCTION_SITE_COUNT,
                    0.0,
                )
            )
            metrics[MetricKey.NOISE_CONSTRUCTION_SITE_COUNT] = construction_count

            if area is not None and area > 0:
                metrics[MetricKey.NOISE_CONSTRUCTION_SITE_COUNT_PER_AREA] = (
                    construction_count / area
                )

            logger.info(
                "[%s] metrics=%s",
                region_code,
                metrics,
            )

            NoiseCleanedDatasetService.save_region_metrics(
                db=db,
                region_code=region_code,
                metrics=metrics,
            )

            saved_count += 1

        db.commit()

        logger.info(
            "Noise metrics saved " "(regions=%s)",
            saved_count,
        )

        logger.info("===== Noise Pipeline Finished =====")

    @classmethod
    def _load_area_context(
        cls,
        db: Session,
    ) -> tuple[
        dict[str, float],
        dict[str, float],
        dict[str, str],
    ]:
        area_rows = (
            db.query(
                CleanedDatasetValue.region_code,
                CleanedDatasetValue.metric_value,
            )
            .filter(
                CleanedDatasetValue.dataset_code == cls.AREA_DATASET_CODE,
                CleanedDatasetValue.metric_key == cls.AREA_METRIC_KEY,
                CleanedDatasetValue.data_version == cls.AREA_DATA_VERSION,
            )
            .all()
        )

        region_areas = {
            str(row.region_code): float(row.metric_value)
            for row in area_rows
            if row.metric_value is not None and float(row.metric_value) > 0
        }

        regions = (
            db.query(
                Region.region_code,
                Region.sigungu_code,
            )
            .filter(Region.sido_code == "11")
            .all()
        )

        region_sigungu_codes = {
            str(row.region_code): str(row.sigungu_code) for row in regions
        }
        sigungu_areas: dict[str, float] = defaultdict(float)

        for region_code, sigungu_code in region_sigungu_codes.items():
            area = region_areas.get(region_code)
            if area is not None:
                sigungu_areas[sigungu_code] += area

        return (
            region_areas,
            dict(sigungu_areas),
            region_sigungu_codes,
        )
