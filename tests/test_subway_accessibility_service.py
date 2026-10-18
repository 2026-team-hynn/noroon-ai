from decimal import Decimal
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from app.core.constants.metric import MetricKey
from app.core.constants.metric_definition import CATEGORY_METRIC_WEIGHTS
from app.feature.feature_normalizer import FeatureNormalizer
from app.services.subway_accessibility_service import (
    SubwayAccessibilityService,
    SubwayRegionValue,
    SubwaySnapshotValidationError,
)


def _db_with_regions(*region_codes: str) -> MagicMock:
    db = MagicMock()
    db.query.return_value.filter.return_value.all.return_value = [
        (region_code,) for region_code in region_codes
    ]
    return db


def _sample_points(snapshot: dict) -> dict[str, list[tuple[float, float]]]:
    return {
        region["region_code"]: [(region["center_lat"], region["center_lng"])]
        for region in snapshot["regions"]
    }


def _region(
    region_code: str,
    stations: list[dict],
    center_lat: float = 37.0,
    center_lng: float = 127.0,
) -> dict:
    stations = [
        {"lat": center_lat, "lng": center_lng, **station} for station in stations
    ]
    lines = {line for station in stations for line in station.get("lines", [])}
    return {
        "region_code": region_code,
        "center_lat": center_lat,
        "center_lng": center_lng,
        "station_count": len(stations),
        "available_subway_line_count": len(lines),
        "nearby_stations": stations,
    }


def test_extracts_distance_weighted_distinct_lines() -> None:
    snapshot = {
        "schema_version": "1.1",
        "data_version": "2026.10.04",
        "mapping_policy": {"empty_region_max_stations": 3},
        "regions": [
            _region(
                "1111010100",
                [
                    {
                        "station_id": "a",
                        "lines": ["1", "2"],
                        "mapping_type": "inside",
                    },
                    {
                        "station_id": "b",
                        "lines": ["2"],
                        "mapping_type": "boundary_buffer",
                    },
                ],
            )
        ],
    }

    values, audit = SubwayAccessibilityService().validate_and_extract(
        db=_db_with_regions("1111010100"),
        snapshot=snapshot,
        sample_points=_sample_points(snapshot),
    )

    assert len(values) == 1
    assert values[0].region_code == "1111010100"
    assert abs(float(values[0].spatial_line_access) - 2**0.5) < 0.0001
    assert audit["missing_region_count"] == 0
    assert audit["missing_mapping_type_region_count"] == 0


def test_rejects_snapshot_without_mapping_type() -> None:
    snapshot = {
        "schema_version": "1.1",
        "data_version": "2026.10.04",
        "regions": [
            _region(
                "1111010100",
                [{"station_id": "a", "lines": ["1"]}],
            )
        ],
    }

    with pytest.raises(SubwaySnapshotValidationError, match="mapping_type 누락"):
        SubwayAccessibilityService().validate_and_extract(
            db=_db_with_regions("1111010100"),
            snapshot=snapshot,
            sample_points=_sample_points(snapshot),
        )


def test_rejects_legacy_snapshot_schema() -> None:
    snapshot = {
        "schema_version": "1.0",
        "data_version": "2026.10.04",
        "regions": [],
    }

    with pytest.raises(SubwaySnapshotValidationError, match="1.1"):
        SubwayAccessibilityService().validate_and_extract(
            db=_db_with_regions("1111010100"),
            snapshot=snapshot,
            sample_points=_sample_points(snapshot),
        )


def test_rejects_fallback_mixed_with_primary_mapping() -> None:
    snapshot = {
        "schema_version": "1.1",
        "data_version": "2026.10.04",
        "regions": [
            _region(
                "1111010100",
                [
                    {
                        "station_id": "a",
                        "lines": ["1"],
                        "mapping_type": "inside",
                    },
                    {
                        "station_id": "b",
                        "lines": ["2"],
                        "mapping_type": "fallback",
                    },
                ],
            )
        ],
    }

    with pytest.raises(SubwaySnapshotValidationError, match="함께 사용할 수 없습니다"):
        SubwayAccessibilityService().validate_and_extract(
            db=_db_with_regions("1111010100"),
            snapshot=snapshot,
            sample_points=_sample_points(snapshot),
        )


def test_score_is_smooth_and_maps_p95_to_ninety() -> None:
    score = SubwayAccessibilityService.calculate_score(
        value=SubwayRegionValue(
            region_code="1111010100",
            spatial_line_access=Decimal("1.5"),
        ),
        access_p95=Decimal("3"),
    )

    assert score == Decimal("68.38")


def test_subway_metric_is_pre_scored_and_traffic_metrics_are_independent() -> None:
    normalized = FeatureNormalizer().normalize(
        metric_key=MetricKey.SUBWAY_ACCESSIBILITY_SCORE,
        value=Decimal("73.456"),
        min_value=Decimal("10"),
        max_value=Decimal("90"),
    )

    assert normalized == Decimal("73.46")
    assert CATEGORY_METRIC_WEIGHTS["traffic"] == {
        MetricKey.COMMUTE_BUS_PASSENGER_DENSITY: Decimal("0.05"),
        MetricKey.SUBWAY_ACCESSIBILITY_SCORE: Decimal("0.95"),
    }


def test_station_across_region_boundary_counts_by_distance() -> None:
    snapshot = {
        "schema_version": "1.1",
        "data_version": "2026.10.04",
        "mapping_policy": {"empty_region_max_stations": 3},
        "regions": [
            _region(
                "1111010100",
                [{"station_id": "near", "lines": ["1"], "mapping_type": "inside"}],
            ),
            _region(
                "1111010200",
                [
                    {
                        "station_id": "far",
                        "lines": ["2"],
                        "mapping_type": "fallback",
                        "lat": 37.04,
                    }
                ],
                center_lat=37.001,
            ),
        ],
    }

    values, _ = SubwayAccessibilityService().validate_and_extract(
        db=_db_with_regions("1111010100", "1111010200"),
        snapshot=snapshot,
        sample_points=_sample_points(snapshot),
    )

    assert abs(values[0].spatial_line_access - Decimal("1.0")) < Decimal("0.001")
    assert Decimal("0") < values[1].spatial_line_access < Decimal("2")


def test_existing_seoul_snapshot_supports_distance_based_scoring() -> None:
    snapshot_path = (
        Path(__file__).resolve().parents[1] / "data/subway/station-region-snapshot.json"
    )
    snapshot = SubwayAccessibilityService.load_snapshot(snapshot_path)
    codes = [region["region_code"] for region in snapshot["regions"]]
    sample_points = SubwayAccessibilityService.load_sample_points(
        snapshot_path.with_name("region-sample-points.json")
    )
    values, audit = SubwayAccessibilityService().validate_and_extract(
        db=_db_with_regions(*codes), snapshot=snapshot, sample_points=sample_points
    )
    p95 = SubwayAccessibilityService._nearest_rank_p95(
        [value.spatial_line_access for value in values]
    )
    scores = {
        value.region_code: SubwayAccessibilityService.calculate_score(value, p95)
        for value in values
    }

    assert len(scores) == 467
    assert audit["sample_point_count"] == 12501
    assert sum(audit["mapping_type_counts"].values()) == 1023
    assert all(Decimal("0") <= score <= Decimal("100") for score in scores.values())
    assert scores["1114016800"] > scores["1150011100"]
