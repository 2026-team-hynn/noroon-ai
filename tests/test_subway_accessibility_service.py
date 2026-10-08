from decimal import Decimal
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


def _region(
    region_code: str,
    stations: list[dict],
) -> dict:
    lines = {
        line
        for station in stations
        for line in station.get("lines", [])
    }
    return {
        "region_code": region_code,
        "station_count": len(stations),
        "available_subway_line_count": len(lines),
        "nearby_stations": stations,
    }


def test_extracts_weighted_station_count_and_distinct_lines() -> None:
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
    )

    assert values == [
        SubwayRegionValue(
            region_code="1111010100",
            available_line_count=2,
            weighted_station_count=Decimal("1.7"),
        )
    ]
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
        )


def test_score_uses_half_lines_and_half_weighted_stations() -> None:
    score = SubwayAccessibilityService.calculate_score(
        value=SubwayRegionValue(
            region_code="1111010100",
            available_line_count=2,
            weighted_station_count=Decimal("1.5"),
        ),
        line_p95=Decimal("4"),
        station_p95=Decimal("3"),
    )

    assert score == Decimal("50.00")


def test_subway_metric_is_pre_scored_and_traffic_metrics_are_independent() -> None:
    normalized = FeatureNormalizer().normalize(
        metric_key=MetricKey.SUBWAY_ACCESSIBILITY_SCORE,
        value=Decimal("73.456"),
        min_value=Decimal("10"),
        max_value=Decimal("90"),
    )

    assert normalized == Decimal("73.46")
    assert CATEGORY_METRIC_WEIGHTS["traffic"] == {
        MetricKey.COMMUTE_BUS_PASSENGER_DENSITY: Decimal("0.50"),
        MetricKey.SUBWAY_ACCESSIBILITY_SCORE: Decimal("0.50"),
    }
