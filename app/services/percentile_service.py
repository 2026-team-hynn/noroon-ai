from decimal import Decimal
from decimal import ROUND_HALF_UP

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.constants.metric_definition import (
    METRIC_DEFINITIONS,
    MetricDefinition,
)
from app.models.cleaned_dataset_value import CleanedDatasetValue
from app.models.region import Region
from app.models.region_feature import RegionFeature
from app.repositories.percentile_repository import (
    PercentileRepository,
)


class PercentileService:
    INVERTED_DISPLAY_LABEL_METRICS = {
        "flood_event_count",
        "noise_construction_site_count",
        "noise_complaint_count",
        "commute_bus_passenger_density",
    }

    CATEGORY_SCORE_FIELDS = {
        "convenience": "convenience_score",
        "safety": "safety_score",
        "noise": "noise_score",
        "traffic": "traffic_score",
    }

    def __init__(self) -> None:
        self.repository = PercentileRepository()

    def build(
        self,
        db: Session,
        feature_version: str,
        calculation_version: str,
    ) -> dict[str, int]:
        metric_count = 0

        for definition in METRIC_DEFINITIONS:
            metric_count += self._build_metric(
                db=db,
                definition=definition,
                calculation_version=calculation_version,
            )

        category_count = 0

        for category_key, score_field in self.CATEGORY_SCORE_FIELDS.items():
            category_count += self._build_category(
                db=db,
                category_key=category_key,
                score_field=score_field,
                feature_version=feature_version,
                calculation_version=calculation_version,
            )

        db.commit()
        return {
            "metric_snapshot_count": metric_count,
            "category_snapshot_count": category_count,
        }

    def _build_metric(
        self,
        db: Session,
        definition: MetricDefinition,
        calculation_version: str,
    ) -> int:
        data_version = (
            db.query(func.max(CleanedDatasetValue.data_version))
            .filter(CleanedDatasetValue.metric_key == definition.comparison_metric_key)
            .scalar()
        )

        if data_version is None:
            return 0

        comparison_rows = (
            db.query(
                CleanedDatasetValue.region_code,
                CleanedDatasetValue.metric_value,
            )
            .join(
                Region,
                Region.region_code == CleanedDatasetValue.region_code,
            )
            .filter(
                Region.sido_code == "11",
                CleanedDatasetValue.metric_key == definition.comparison_metric_key,
                CleanedDatasetValue.data_version == data_version,
            )
            .all()
        )

        display_rows = (
            db.query(
                CleanedDatasetValue.region_code,
                CleanedDatasetValue.metric_value,
            )
            .join(
                Region,
                Region.region_code == CleanedDatasetValue.region_code,
            )
            .filter(
                Region.sido_code == "11",
                CleanedDatasetValue.metric_key == definition.display_metric_key,
                CleanedDatasetValue.data_version == data_version,
            )
            .all()
        )

        display_values = {
            str(row.region_code): Decimal(row.metric_value) for row in display_rows
        }
        values = [
            (str(row.region_code), Decimal(row.metric_value))
            for row in comparison_rows
            if str(row.region_code) in display_values
        ]
        ranked = self.rank_values(
            values=values,
            direction=definition.direction,
        )

        snapshots = [
            {
                "region_code": region_code,
                "category_key": definition.category_key,
                "metric_key": definition.metric_key,
                "data_version": str(data_version),
                "calculation_version": calculation_version,
                "display_value": display_values[region_code],
                "comparison_value": comparison_value,
                "direction": definition.direction,
                "rank_order": rank_order,
                "cohort_size": cohort_size,
                "top_percent": top_percent,
            }
            for (
                region_code,
                comparison_value,
                rank_order,
                cohort_size,
                top_percent,
            ) in ranked
        ]

        return self.repository.replace_metric_snapshots(
            db=db,
            metric_key=definition.metric_key,
            data_version=str(data_version),
            calculation_version=calculation_version,
            snapshots=snapshots,
        )

    def _build_category(
        self,
        db: Session,
        category_key: str,
        score_field: str,
        feature_version: str,
        calculation_version: str,
    ) -> int:
        score_column = getattr(RegionFeature, score_field)
        rows = (
            db.query(
                RegionFeature.region_code,
                score_column.label("score"),
            )
            .join(
                Region,
                Region.region_code == RegionFeature.region_code,
            )
            .filter(
                Region.sido_code == "11",
                RegionFeature.feature_version == feature_version,
                score_column.isnot(None),
            )
            .all()
        )
        values = [(str(row.region_code), Decimal(row.score)) for row in rows]
        ranked = self.rank_values(
            values=values,
            direction="higher_is_better",
        )
        snapshots = [
            {
                "region_code": region_code,
                "category_key": category_key,
                "category_score": score,
                "feature_version": feature_version,
                "calculation_version": calculation_version,
                "rank_order": rank_order,
                "cohort_size": cohort_size,
                "top_percent": top_percent,
            }
            for (
                region_code,
                score,
                rank_order,
                cohort_size,
                top_percent,
            ) in ranked
        ]

        return self.repository.replace_category_snapshots(
            db=db,
            category_key=category_key,
            feature_version=feature_version,
            calculation_version=calculation_version,
            snapshots=snapshots,
        )

    @staticmethod
    def rank_values(
        values: list[tuple[str, Decimal]],
        direction: str,
    ) -> list[tuple[str, Decimal, int, int, Decimal]]:
        if direction not in {
            "higher_is_better",
            "lower_is_better",
            "composition",
        }:
            raise ValueError(f"지원하지 않는 백분위 방향입니다: {direction}")

        reverse = direction in {
            "higher_is_better",
            "composition",
        }
        ordered = sorted(
            values,
            key=lambda item: item[1],
            reverse=reverse,
        )
        cohort_size = len(ordered)
        ranked = []
        previous_value: Decimal | None = None
        previous_rank = 0

        for index, (region_code, value) in enumerate(
            ordered,
            start=1,
        ):
            if previous_value is None or value != previous_value:
                previous_rank = index

            top_percent = (
                Decimal(previous_rank) * Decimal("100") / Decimal(cohort_size)
            ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

            ranked.append(
                (
                    region_code,
                    value,
                    previous_rank,
                    cohort_size,
                    top_percent,
                )
            )
            previous_value = value

        return ranked

    @staticmethod
    def build_display_percentile(
        rank_order: int,
        cohort_size: int,
        top_percent: Decimal,
    ) -> tuple[str, int]:
        if cohort_size <= 0:
            raise ValueError("cohort_size must be positive")

        if top_percent <= Decimal("50"):
            label = "상위"
            calculated_percent = top_percent
        else:
            label = "하위"
            calculated_percent = (
                Decimal(cohort_size - rank_order + 1)
                * Decimal("100")
                / Decimal(cohort_size)
            )

        rounded_percent = int(
            calculated_percent.quantize(
                Decimal("1"),
                rounding=ROUND_HALF_UP,
            )
        )
        return label, max(1, min(50, rounded_percent))

    @classmethod
    def build_metric_display_percentile(
        cls,
        metric_key: str,
        rank_order: int,
        cohort_size: int,
        top_percent: Decimal,
    ) -> tuple[str, int]:
        label, display_percent = cls.build_display_percentile(
            rank_order=rank_order,
            cohort_size=cohort_size,
            top_percent=top_percent,
        )
        if metric_key in cls.INVERTED_DISPLAY_LABEL_METRICS:
            label = "하위" if label == "상위" else "상위"
        return label, display_percent
