from collections import defaultdict
from decimal import Decimal

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.constants.aggregation import AggregationMethod
from app.core.constants.dataset import DatasetCode
from app.core.constants.metric import MetricKey
from app.core.constants.normalization import NormalizationMethod
from app.models.cleaned_dataset_value import CleanedDatasetValue
from app.repositories.dataset_repository import DatasetRepository


class CommuteBusDensityService:
    SOURCE_METRICS = (
        MetricKey.BUS_MORNING_PASSENGER,
        MetricKey.BUS_EVENING_PASSENGER,
        MetricKey.ESTIMATED_LEGAL_DONG_AREA,
    )

    def build(self, db: Session) -> tuple[int, str]:
        versions = {
            metric_key: db.query(func.max(CleanedDatasetValue.data_version))
            .filter(CleanedDatasetValue.metric_key == metric_key)
            .scalar()
            for metric_key in self.SOURCE_METRICS
        }
        missing_versions = [
            metric_key
            for metric_key, data_version in versions.items()
            if data_version is None
        ]
        if missing_versions:
            raise ValueError(
                "출퇴근 버스 밀도 원천 데이터가 없습니다: "
                + ", ".join(missing_versions)
            )

        values: dict[str, dict[str, Decimal]] = defaultdict(dict)
        for metric_key, data_version in versions.items():
            rows = (
                db.query(
                    CleanedDatasetValue.region_code,
                    CleanedDatasetValue.metric_value,
                )
                .filter(
                    CleanedDatasetValue.metric_key == metric_key,
                    CleanedDatasetValue.data_version == data_version,
                )
                .all()
            )
            for region_code, metric_value in rows:
                values[str(region_code)][metric_key] = Decimal(metric_value)

        morning_regions = {
            region_code
            for region_code, region_values in values.items()
            if MetricKey.BUS_MORNING_PASSENGER in region_values
        }
        invalid_regions = []
        for region_code in morning_regions:
            region_values = values[region_code]
            if not all(key in region_values for key in self.SOURCE_METRICS):
                invalid_regions.append(region_code)
                continue
            if (
                region_values[MetricKey.BUS_MORNING_PASSENGER] < 0
                or region_values[MetricKey.BUS_EVENING_PASSENGER] < 0
                or region_values[MetricKey.ESTIMATED_LEGAL_DONG_AREA] <= 0
            ):
                invalid_regions.append(region_code)
        if invalid_regions:
            raise ValueError(
                "출퇴근 버스 밀도를 계산할 수 없는 지역이 있습니다: "
                + ", ".join(sorted(invalid_regions)[:10])
            )

        traffic_version = str(versions[MetricKey.BUS_MORNING_PASSENGER])
        saved_count = 0
        for region_code, region_values in values.items():
            if region_code not in morning_regions:
                continue
            area = region_values[MetricKey.ESTIMATED_LEGAL_DONG_AREA]
            morning = region_values[MetricKey.BUS_MORNING_PASSENGER]
            evening = region_values[MetricKey.BUS_EVENING_PASSENGER]
            density = ((morning + evening) / Decimal("2")) / area
            DatasetRepository.upsert_metric(
                db=db,
                dataset_code=DatasetCode.LIVING,
                region_code=region_code,
                metric_key=MetricKey.COMMUTE_BUS_PASSENGER_DENSITY,
                metric_value=float(density),
                aggregation_method=AggregationMethod.AVERAGE,
                normalization_method=NormalizationMethod.LOG,
                data_version=traffic_version,
            )
            saved_count += 1

        db.flush()
        return saved_count, traffic_version
