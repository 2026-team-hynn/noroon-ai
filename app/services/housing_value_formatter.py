from decimal import Decimal
from decimal import ROUND_HALF_UP

from app.core.constants.metric import MetricKey


HOUSING_CONTRACT_BY_METRIC = {
    MetricKey.HOUSING_JEONSE_DEPOSIT: "jeonse",
    MetricKey.HOUSING_MONTHLY_RENT: "monthly",
}


def format_housing_value(
    value: Decimal | float | int | None,
    contract_type: str,
) -> int | float | None:
    if value is None:
        return None

    decimal_value = Decimal(str(value))
    if contract_type == "monthly":
        return int(decimal_value.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    if contract_type == "jeonse":
        return float(
            decimal_value.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
        )

    raise ValueError(f"Unsupported contract type: {contract_type}")


def format_housing_metric_value(
    metric_key: str,
    value: Decimal | float | int,
) -> Decimal | int | float:
    contract_type = HOUSING_CONTRACT_BY_METRIC.get(metric_key)
    if contract_type is None:
        return value
    formatted = format_housing_value(value, contract_type)
    assert formatted is not None
    return formatted
