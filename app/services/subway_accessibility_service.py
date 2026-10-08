import json
import math
from collections import Counter
from dataclasses import dataclass
from decimal import Decimal
from decimal import ROUND_HALF_UP
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.constants.aggregation import AggregationMethod
from app.core.constants.dataset import DatasetCode
from app.core.constants.metric import MetricKey
from app.core.constants.normalization import NormalizationMethod
from app.models.cleaned_dataset_value import CleanedDatasetValue
from app.models.dataset_catalog import DatasetCatalog
from app.models.region import Region
from app.repositories.dataset_repository import DatasetRepository


class SubwaySnapshotValidationError(ValueError):
    pass


@dataclass(frozen=True)
class SubwayRegionValue:
    region_code: str
    available_line_count: int
    weighted_station_count: Decimal


class SubwayAccessibilityService:
    MAPPING_WEIGHTS = {
        "inside": Decimal("1.0"),
        "boundary_buffer": Decimal("0.7"),
        "fallback": Decimal("0.3"),
    }
    LINE_SCORE_WEIGHT = Decimal("50")
    STATION_SCORE_WEIGHT = Decimal("50")

    def build(self, db: Session, snapshot_path: Path) -> dict[str, object]:
        snapshot = self.load_snapshot(snapshot_path)
        values, audit = self.validate_and_extract(db=db, snapshot=snapshot)

        line_p95 = self._nearest_rank_p95(
            [Decimal(value.available_line_count) for value in values]
        )
        station_p95 = self._nearest_rank_p95(
            [value.weighted_station_count for value in values]
        )
        if line_p95 <= 0 or station_p95 <= 0:
            raise SubwaySnapshotValidationError(
                "지하철 접근성 P95 기준값은 0보다 커야 합니다."
            )

        data_version = str(snapshot["data_version"])
        self._ensure_dataset_catalog(db)
        db.query(CleanedDatasetValue).filter(
            CleanedDatasetValue.dataset_code == DatasetCode.SUBWAY,
            CleanedDatasetValue.metric_key
            == MetricKey.SUBWAY_ACCESSIBILITY_SCORE,
            CleanedDatasetValue.data_version == data_version,
        ).delete(synchronize_session=False)

        scores: list[Decimal] = []
        for value in values:
            score = self.calculate_score(
                value=value,
                line_p95=line_p95,
                station_p95=station_p95,
            )
            DatasetRepository.upsert_metric(
                db=db,
                dataset_code=DatasetCode.SUBWAY,
                region_code=value.region_code,
                metric_key=MetricKey.SUBWAY_ACCESSIBILITY_SCORE,
                metric_value=float(score),
                aggregation_method=AggregationMethod.WEIGHTED_SUM,
                normalization_method=NormalizationMethod.PRE_SCORED,
                data_version=data_version,
            )
            scores.append(score)

        db.flush()
        return {
            **audit,
            "data_version": data_version,
            "saved_count": len(scores),
            "line_count_p95": line_p95,
            "weighted_station_count_p95": station_p95,
            "minimum_score": min(scores),
            "maximum_score": max(scores),
        }

    @staticmethod
    def load_snapshot(snapshot_path: Path) -> dict:
        if not snapshot_path.is_file():
            raise SubwaySnapshotValidationError(
                f"지하철 snapshot 파일을 찾을 수 없습니다: {snapshot_path}"
            )
        with snapshot_path.open(encoding="utf-8") as file:
            snapshot = json.load(file)
        if not isinstance(snapshot, dict):
            raise SubwaySnapshotValidationError("snapshot 최상위 값은 객체여야 합니다.")
        return snapshot

    def validate_and_extract(
        self,
        db: Session,
        snapshot: dict,
    ) -> tuple[list[SubwayRegionValue], dict[str, object]]:
        data_version = snapshot.get("data_version")
        schema_version = snapshot.get("schema_version")
        regions = snapshot.get("regions")
        if schema_version != "1.1":
            raise SubwaySnapshotValidationError(
                "지하철 snapshot schema_version은 1.1이어야 합니다."
            )
        if not data_version:
            raise SubwaySnapshotValidationError("data_version이 없습니다.")
        if not isinstance(regions, list) or not regions:
            raise SubwaySnapshotValidationError("regions가 비어 있습니다.")

        db_region_codes = {
            str(code)
            for (code,) in db.query(Region.region_code)
            .filter(Region.sido_code == "11")
            .all()
        }
        snapshot_codes = [str(region.get("region_code", "")) for region in regions]
        duplicate_codes = sorted(
            code for code, count in Counter(snapshot_codes).items() if count > 1
        )
        missing_region_codes = sorted(db_region_codes - set(snapshot_codes))
        unknown_region_codes = sorted(set(snapshot_codes) - db_region_codes)

        errors = []
        if duplicate_codes:
            errors.append("중복 지역: " + ", ".join(duplicate_codes[:10]))
        if missing_region_codes:
            errors.append("누락 지역: " + ", ".join(missing_region_codes[:10]))
        if unknown_region_codes:
            errors.append("DB에 없는 지역: " + ", ".join(unknown_region_codes[:10]))

        mapping_type_counts: Counter[str] = Counter()
        missing_mapping_regions = []
        values = []
        for region in regions:
            region_code = str(region.get("region_code", ""))
            stations = region.get("nearby_stations")
            if not isinstance(stations, list) or not stations:
                errors.append(f"{region_code}: nearby_stations가 비어 있습니다.")
                continue

            station_ids = [str(station.get("station_id", "")) for station in stations]
            if len(station_ids) != len(set(station_ids)):
                errors.append(f"{region_code}: 중복 역이 있습니다.")

            mapping_types = []
            line_ids = set()
            weighted_station_count = Decimal("0")
            for station in stations:
                mapping_type = station.get("mapping_type")
                if mapping_type is None:
                    missing_mapping_regions.append(region_code)
                    continue
                if mapping_type not in self.MAPPING_WEIGHTS:
                    errors.append(
                        f"{region_code}: 지원하지 않는 mapping_type={mapping_type}"
                    )
                    continue
                mapping_types.append(mapping_type)
                mapping_type_counts[mapping_type] += 1
                weighted_station_count += self.MAPPING_WEIGHTS[mapping_type]
                lines = station.get("lines")
                if not isinstance(lines, list) or not lines:
                    errors.append(
                        f"{region_code}/{station.get('station_id')}: lines가 비어 있습니다."
                    )
                    continue
                line_ids.update(str(line) for line in lines)

            if region_code in missing_mapping_regions:
                continue
            if "fallback" in mapping_types:
                if set(mapping_types) != {"fallback"}:
                    errors.append(
                        f"{region_code}: fallback과 다른 매핑 유형을 함께 사용할 수 없습니다."
                    )
                fallback_max = int(
                    snapshot.get("mapping_policy", {}).get(
                        "empty_region_max_stations",
                        3,
                    )
                )
                if len(stations) > fallback_max:
                    errors.append(
                        f"{region_code}: fallback 역이 최대 {fallback_max}개를 초과합니다."
                    )

            declared_station_count = region.get("station_count")
            if declared_station_count != len(stations):
                errors.append(
                    f"{region_code}: station_count와 nearby_stations 개수가 다릅니다."
                )
            declared_line_count = region.get("available_subway_line_count")
            if declared_line_count != len(line_ids):
                errors.append(
                    f"{region_code}: available_subway_line_count가 실제 호선 수와 다릅니다."
                )
            values.append(
                SubwayRegionValue(
                    region_code=region_code,
                    available_line_count=len(line_ids),
                    weighted_station_count=weighted_station_count,
                )
            )

        if missing_mapping_regions:
            unique_missing = sorted(set(missing_mapping_regions))
            errors.append(
                "mapping_type 누락 지역 "
                f"{len(unique_missing)}개: {', '.join(unique_missing[:10])}"
            )
        if errors:
            raise SubwaySnapshotValidationError("; ".join(errors))

        return values, {
            "db_region_count": len(db_region_codes),
            "snapshot_region_count": len(snapshot_codes),
            "missing_region_count": len(missing_region_codes),
            "unknown_region_count": len(unknown_region_codes),
            "missing_mapping_type_region_count": len(set(missing_mapping_regions)),
            "mapping_type_counts": dict(mapping_type_counts),
        }

    @staticmethod
    def _nearest_rank_p95(values: list[Decimal]) -> Decimal:
        if not values:
            raise SubwaySnapshotValidationError("P95를 계산할 값이 없습니다.")
        ordered = sorted(values)
        index = math.ceil(len(ordered) * 0.95) - 1
        return ordered[index]

    @classmethod
    def calculate_score(
        cls,
        value: SubwayRegionValue,
        line_p95: Decimal,
        station_p95: Decimal,
    ) -> Decimal:
        if line_p95 <= 0 or station_p95 <= 0:
            raise SubwaySnapshotValidationError(
                "지하철 접근성 P95 기준값은 0보다 커야 합니다."
            )
        line_score = min(
            Decimal(value.available_line_count) / line_p95,
            Decimal("1"),
        ) * cls.LINE_SCORE_WEIGHT
        station_score = min(
            value.weighted_station_count / station_p95,
            Decimal("1"),
        ) * cls.STATION_SCORE_WEIGHT
        return (line_score + station_score).quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP,
        )

    @staticmethod
    def _ensure_dataset_catalog(db: Session) -> None:
        exists = (
            db.query(DatasetCatalog.dataset_code)
            .filter(DatasetCatalog.dataset_code == DatasetCode.SUBWAY)
            .first()
        )
        if exists is None:
            raise SubwaySnapshotValidationError(
                "dataset_catalog에 subway가 없습니다. seed_dataset_catalog를 먼저 실행하세요."
            )
