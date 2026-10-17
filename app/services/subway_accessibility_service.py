import json
import math
from collections import Counter
from collections.abc import Iterable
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
    spatial_line_access: Decimal


class SubwayAccessibilityService:
    MAPPING_TYPES = {"inside", "boundary_buffer", "fallback"}
    MAX_STATION_DISTANCE_KM = 5.0
    DISTANCE_DECAY_KM = 0.7
    SCORING_VERSION = "access-v3"

    def build(self, db: Session, snapshot_path: Path) -> dict[str, object]:
        snapshot = self.load_snapshot(snapshot_path)
        sample_points = self.load_sample_points(
            snapshot_path.with_name("region-sample-points.json")
        )
        values, audit = self.validate_and_extract(
            db=db, snapshot=snapshot, sample_points=sample_points
        )

        access_p95 = self._nearest_rank_p95(
            [value.spatial_line_access for value in values]
        )
        if access_p95 <= 0:
            raise SubwaySnapshotValidationError(
                "지하철 접근성 P95 기준값은 0보다 커야 합니다."
            )

        data_version = f"{snapshot['data_version']}-{self.SCORING_VERSION}"
        self._ensure_dataset_catalog(db)
        db.query(CleanedDatasetValue).filter(
            CleanedDatasetValue.dataset_code == DatasetCode.SUBWAY,
            CleanedDatasetValue.metric_key == MetricKey.SUBWAY_ACCESSIBILITY_SCORE,
            CleanedDatasetValue.data_version == data_version,
        ).delete(synchronize_session=False)

        scores: list[Decimal] = []
        for value in values:
            score = self.calculate_score(
                value=value,
                access_p95=access_p95,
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
            "spatial_line_access_p95": access_p95,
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

    @staticmethod
    def load_sample_points(sample_path: Path) -> dict[str, list[tuple[float, float]]]:
        if not sample_path.is_file():
            raise SubwaySnapshotValidationError(
                f"법정동 다지점 snapshot 파일을 찾을 수 없습니다: {sample_path}"
            )
        with sample_path.open(encoding="utf-8") as file:
            payload = json.load(file)
        if payload.get("schema_version") != "1.0":
            raise SubwaySnapshotValidationError(
                "법정동 다지점 snapshot schema_version은 1.0이어야 합니다."
            )
        regions = payload.get("regions")
        if not isinstance(regions, list) or not regions:
            raise SubwaySnapshotValidationError("법정동 다지점 regions가 비어 있습니다.")
        result: dict[str, list[tuple[float, float]]] = {}
        for region in regions:
            code = str(region.get("region_code", ""))
            points = region.get("points")
            if code in result or not isinstance(points, list) or not points:
                raise SubwaySnapshotValidationError(
                    f"{code}: 다지점 좌표가 중복되었거나 비어 있습니다."
                )
            parsed = []
            for point in points:
                if not isinstance(point, list) or len(point) != 2:
                    raise SubwaySnapshotValidationError(f"{code}: 다지점 좌표 형식 오류")
                try:
                    lat, lng = map(float, point)
                except (TypeError, ValueError) as exc:
                    raise SubwaySnapshotValidationError(
                        f"{code}: 다지점 좌표 형식 오류"
                    ) from exc
                if not SubwayAccessibilityService._valid_coordinates(lat, lng):
                    raise SubwaySnapshotValidationError(f"{code}: 다지점 좌표 범위 오류")
                parsed.append((lat, lng))
            result[code] = parsed
        return result

    def validate_and_extract(
        self,
        db: Session,
        snapshot: dict,
        sample_points: dict[str, list[tuple[float, float]]],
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
        missing_sample_codes = sorted(set(snapshot_codes) - set(sample_points))
        unknown_sample_codes = sorted(set(sample_points) - set(snapshot_codes))

        errors = []
        if duplicate_codes:
            errors.append("중복 지역: " + ", ".join(duplicate_codes[:10]))
        if missing_region_codes:
            errors.append("누락 지역: " + ", ".join(missing_region_codes[:10]))
        if unknown_region_codes:
            errors.append("DB에 없는 지역: " + ", ".join(unknown_region_codes[:10]))
        if missing_sample_codes:
            errors.append("다지점 누락 지역: " + ", ".join(missing_sample_codes[:10]))
        if unknown_sample_codes:
            errors.append("다지점 초과 지역: " + ", ".join(unknown_sample_codes[:10]))

        mapping_type_counts: Counter[str] = Counter()
        missing_mapping_regions = []
        region_centers: dict[str, tuple[float, float]] = {}
        station_pool: dict[str, tuple[float, float, tuple[str, ...]]] = {}
        for region in regions:
            region_code = str(region.get("region_code", ""))
            try:
                center_lat = float(region["center_lat"])
                center_lng = float(region["center_lng"])
                if not self._valid_coordinates(center_lat, center_lng):
                    raise ValueError("invalid coordinates")
                region_centers[region_code] = (center_lat, center_lng)
            except (KeyError, TypeError, ValueError):
                errors.append(f"{region_code}: 지역 중심 좌표가 잘못되었습니다.")
            stations = region.get("nearby_stations")
            if not isinstance(stations, list) or not stations:
                errors.append(f"{region_code}: nearby_stations가 비어 있습니다.")
                continue

            station_ids = [str(station.get("station_id", "")) for station in stations]
            if len(station_ids) != len(set(station_ids)):
                errors.append(f"{region_code}: 중복 역이 있습니다.")

            mapping_types = []
            line_ids = set()
            for station in stations:
                mapping_type = station.get("mapping_type")
                if mapping_type is None:
                    missing_mapping_regions.append(region_code)
                    continue
                if mapping_type not in self.MAPPING_TYPES:
                    errors.append(
                        f"{region_code}: 지원하지 않는 mapping_type={mapping_type}"
                    )
                    continue
                mapping_types.append(mapping_type)
                mapping_type_counts[mapping_type] += 1
                lines = station.get("lines")
                if not isinstance(lines, list) or not lines:
                    errors.append(
                        f"{region_code}/{station.get('station_id')}: lines가 비어 있습니다."
                    )
                    continue
                line_ids.update(str(line) for line in lines)
                station_id = str(station.get("station_id", ""))
                try:
                    lat = float(station["lat"])
                    lng = float(station["lng"])
                    if not station_id or not self._valid_coordinates(lat, lng):
                        raise ValueError("invalid station")
                    station_value = (
                        lat,
                        lng,
                        tuple(sorted(str(line) for line in lines)),
                    )
                    previous = station_pool.setdefault(station_id, station_value)
                    if previous != station_value:
                        errors.append(
                            f"{station_id}: 역 좌표 또는 호선이 일치하지 않습니다."
                        )
                except (KeyError, TypeError, ValueError):
                    errors.append(
                        f"{region_code}/{station_id}: 역 좌표가 잘못되었습니다."
                    )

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
        if missing_mapping_regions:
            unique_missing = sorted(set(missing_mapping_regions))
            errors.append(
                "mapping_type 누락 지역 "
                f"{len(unique_missing)}개: {', '.join(unique_missing[:10])}"
            )
        if errors:
            raise SubwaySnapshotValidationError("; ".join(errors))

        values = [
            SubwayRegionValue(
                region_code=code,
                spatial_line_access=self._spatial_line_access(
                    points=sample_points[code], stations=station_pool.values()
                ),
            )
            for code in snapshot_codes
        ]

        return values, {
            "db_region_count": len(db_region_codes),
            "snapshot_region_count": len(snapshot_codes),
            "missing_region_count": len(missing_region_codes),
            "unknown_region_count": len(unknown_region_codes),
            "missing_mapping_type_region_count": len(set(missing_mapping_regions)),
            "mapping_type_counts": dict(mapping_type_counts),
            "sample_point_count": sum(len(points) for points in sample_points.values()),
        }

    @staticmethod
    def _nearest_rank_p95(values: list[Decimal]) -> Decimal:
        if not values:
            raise SubwaySnapshotValidationError("P95를 계산할 값이 없습니다.")
        ordered = sorted(values)
        index = math.ceil(len(ordered) * 0.95) - 1
        return ordered[index]

    @staticmethod
    def _valid_coordinates(lat: float, lng: float) -> bool:
        return (
            math.isfinite(lat)
            and math.isfinite(lng)
            and -90 <= lat <= 90
            and -180 <= lng <= 180
        )

    @staticmethod
    def _distance_km(a: tuple[float, float], b: tuple[float, float]) -> float:
        lat1, lng1 = map(math.radians, a)
        lat2, lng2 = map(math.radians, b)
        delta_lat = lat2 - lat1
        delta_lng = lng2 - lng1
        chord = (
            math.sin(delta_lat / 2) ** 2
            + math.cos(lat1) * math.cos(lat2) * math.sin(delta_lng / 2) ** 2
        )
        return 6371.0088 * 2 * math.asin(min(1.0, math.sqrt(chord)))

    @classmethod
    def _point_line_access(
        cls,
        point: tuple[float, float],
        stations: Iterable[tuple[float, float, tuple[str, ...]]],
    ) -> Decimal:
        # Each line contributes its nearest station. The Euclidean norm gives
        # additional lines diminishing returns without discarding them.
        line_access: dict[str, float] = {}
        for lat, lng, lines in stations:
            distance = cls._distance_km(point, (lat, lng))
            if distance > cls.MAX_STATION_DISTANCE_KM:
                continue
            contribution = math.exp(-distance / cls.DISTANCE_DECAY_KM)
            for line in lines:
                line_access[line] = max(line_access.get(line, 0.0), contribution)
        return Decimal(str(math.sqrt(sum(value**2 for value in line_access.values()))))

    @classmethod
    def _spatial_line_access(
        cls,
        points: list[tuple[float, float]],
        stations: Iterable[tuple[float, float, tuple[str, ...]]],
    ) -> Decimal:
        station_pool = tuple(stations)
        return sum(
            (cls._point_line_access(point, station_pool) for point in points),
            Decimal("0"),
        ) / Decimal(len(points))

    @classmethod
    def calculate_score(
        cls,
        value: SubwayRegionValue,
        access_p95: Decimal,
    ) -> Decimal:
        if access_p95 <= 0:
            raise SubwaySnapshotValidationError(
                "지하철 접근성 P95 기준값은 0보다 커야 합니다."
            )
        calibration = float(access_p95) / math.log(10)
        score = 100 * (1 - math.exp(-float(value.spatial_line_access) / calibration))
        return Decimal(str(score)).quantize(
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
