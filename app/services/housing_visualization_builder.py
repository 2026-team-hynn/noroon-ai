from datetime import datetime

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.cleaned_dataset_value import CleanedDatasetValue
from app.services.housing_value_formatter import format_housing_value


class HousingVisualizationBuilder:

    HOUSING_TYPES = (
        "officetel",
        "rowhouse",
        "apartment",
    )

    end = datetime.strptime(settings.HOUSING_DEAL_YMD, "%Y%m")
    end_index = end.year * 12 + end.month - 1
    DEAL_YMDS = tuple(
        f"{index // 12:04d}{index % 12 + 1:02d}"
        for index in range(end_index - 59, end_index + 1)
    )

    @classmethod
    def build(
        cls,
        db: Session,
        region_code: str,
        contract_type: str,
    ) -> dict:

        value_suffix = (
            "jeonse_deposit" if contract_type == "jeonse" else "monthly_rent"
        )
        count_suffix = (
            "jeonse_count" if contract_type == "jeonse" else "monthly_count"
        )
        metric_keys = tuple(
            key
            for housing_type in cls.HOUSING_TYPES
            for key in (
                f"{housing_type}_{value_suffix}",
                f"{housing_type}_{count_suffix}",
            )
        )
        rows = (
            db.query(CleanedDatasetValue)
            .filter(
                CleanedDatasetValue.dataset_code == "housing",
                CleanedDatasetValue.data_version == settings.DATA_VERSION,
                CleanedDatasetValue.metric_key.in_(metric_keys),
            )
            .all()
        )
        region_metrics = {
            row.metric_key: float(row.metric_value)
            for row in rows
            if row.region_code == region_code
        }
        region_result = {
            housing_type: {
                "count": int(region_metrics.get(f"{housing_type}_{count_suffix}", 0)),
                "value": format_housing_value(
                    region_metrics.get(f"{housing_type}_{value_suffix}"),
                    contract_type,
                ),
            }
            for housing_type in cls.HOUSING_TYPES
        }
        values_by_metric = {
            f"{housing_type}_{value_suffix}": []
            for housing_type in cls.HOUSING_TYPES
        }
        for row in rows:
            if row.metric_key in values_by_metric:
                values_by_metric[row.metric_key].append(float(row.metric_value))
        seoul_result = {
            housing_type: cls._build_seoul_statistics(
                count=len(values_by_metric[f"{housing_type}_{value_suffix}"]),
                average=(
                    sum(values_by_metric[f"{housing_type}_{value_suffix}"])
                    / len(values_by_metric[f"{housing_type}_{value_suffix}"])
                    if values_by_metric[f"{housing_type}_{value_suffix}"]
                    else None
                ),
                contract_type=contract_type,
            )
            for housing_type in cls.HOUSING_TYPES
        }

        return {
            "region": region_result,
            "seoul": seoul_result,
        }

    @staticmethod
    def _build_seoul_statistics(
        count: int,
        average: float | None,
        contract_type: str,
    ) -> dict:

        if count == 0 or average is None:

            return {
                "count": 0,
                "average": None,
            }

        return {
            "count": count,
            "average": format_housing_value(average, contract_type),
        }
