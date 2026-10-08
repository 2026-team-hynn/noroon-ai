from dataclasses import dataclass
from decimal import Decimal

from app.core.constants.metric import MetricKey


@dataclass(frozen=True)
class MetricDefinition:
    category_key: str
    metric_key: str
    display_metric_key: str
    comparison_metric_key: str
    display_name: str
    unit: str
    direction: str
    weight: Decimal | None


METRIC_DEFINITIONS = (
    MetricDefinition(
        "housing",
        MetricKey.HOUSING_JEONSE_DEPOSIT,
        MetricKey.HOUSING_JEONSE_DEPOSIT,
        MetricKey.HOUSING_JEONSE_DEPOSIT,
        "대표 전세금",
        "hundred_million_krw",
        "lower_is_better",
        None,
    ),
    MetricDefinition(
        "housing",
        MetricKey.HOUSING_MONTHLY_RENT,
        MetricKey.HOUSING_MONTHLY_RENT,
        MetricKey.HOUSING_MONTHLY_RENT,
        "대표 월세",
        "ten_thousand_krw",
        "lower_is_better",
        None,
    ),
    MetricDefinition(
        "convenience",
        MetricKey.RESTAURANT_COUNT,
        MetricKey.RESTAURANT_COUNT,
        MetricKey.RESTAURANT_COUNT_PER_AREA,
        "식당 수",
        "count",
        "higher_is_better",
        Decimal("0.20"),
    ),
    MetricDefinition(
        "convenience",
        MetricKey.CONVENIENCE_FACILITY_COUNT,
        MetricKey.CONVENIENCE_FACILITY_COUNT,
        MetricKey.CONVENIENCE_FACILITY_COUNT_PER_AREA,
        "편의시설 수",
        "count",
        "higher_is_better",
        Decimal("0.25"),
    ),
    MetricDefinition(
        "convenience",
        MetricKey.MEDICAL_FACILITY_COUNT,
        MetricKey.MEDICAL_FACILITY_COUNT,
        MetricKey.MEDICAL_FACILITY_COUNT_PER_AREA,
        "의료시설 수",
        "count",
        "higher_is_better",
        Decimal("0.35"),
    ),
    MetricDefinition(
        "convenience",
        MetricKey.EDUCATION_LEISURE_FACILITY_COUNT,
        MetricKey.EDUCATION_LEISURE_FACILITY_COUNT,
        MetricKey.EDUCATION_LEISURE_FACILITY_COUNT_PER_AREA,
        "여가 및 교육시설 수",
        "count",
        "higher_is_better",
        Decimal("0.20"),
    ),
    MetricDefinition(
        "safety",
        MetricKey.CCTV_COUNT,
        MetricKey.CCTV_COUNT,
        MetricKey.CCTV_COUNT_PER_AREA,
        "CCTV 수",
        "count",
        "higher_is_better",
        Decimal("0.40"),
    ),
    MetricDefinition(
        "safety",
        MetricKey.FLOOD_EVENT_COUNT,
        MetricKey.FLOOD_EVENT_COUNT,
        MetricKey.FLOOD_EVENT_COUNT_PER_AREA,
        "피해침수 발생 건수",
        "count",
        "lower_is_better",
        Decimal("0.60"),
    ),
    MetricDefinition(
        "noise",
        MetricKey.NOISE_CONSTRUCTION_SITE_COUNT,
        MetricKey.NOISE_CONSTRUCTION_SITE_COUNT,
        MetricKey.NOISE_CONSTRUCTION_SITE_COUNT_PER_AREA,
        "대규모공사장 수",
        "count",
        "lower_is_better",
        Decimal("0.40"),
    ),
    MetricDefinition(
        "noise",
        MetricKey.NOISE_COMPLAINT_COUNT,
        MetricKey.NOISE_COMPLAINT_COUNT,
        MetricKey.NOISE_COMPLAINT_COUNT_PER_AREA,
        "소음진동민원 발생 수",
        "count",
        "lower_is_better",
        Decimal("0.60"),
    ),
    MetricDefinition(
        "traffic",
        MetricKey.COMMUTE_BUS_PASSENGER_DENSITY,
        MetricKey.COMMUTE_BUS_PASSENGER_DENSITY,
        MetricKey.COMMUTE_BUS_PASSENGER_DENSITY,
        "출퇴근 시간대 버스 이용 밀도",
        "passengers_per_km2",
        "higher_is_better",
        Decimal("0.50"),
    ),
    MetricDefinition(
        "traffic",
        MetricKey.SUBWAY_ACCESSIBILITY_SCORE,
        MetricKey.SUBWAY_ACCESSIBILITY_SCORE,
        MetricKey.SUBWAY_ACCESSIBILITY_SCORE,
        "지하철 접근성",
        "score",
        "higher_is_better",
        Decimal("0.50"),
    ),
    MetricDefinition(
        "population",
        MetricKey.POPULATION_AGE_UNDER_20_RATIO,
        MetricKey.POPULATION_AGE_UNDER_20_RATIO,
        MetricKey.POPULATION_AGE_UNDER_20_RATIO,
        "10대 이하 비율",
        "percent",
        "composition",
        None,
    ),
    MetricDefinition(
        "population",
        MetricKey.POPULATION_AGE_20_39_RATIO,
        MetricKey.POPULATION_AGE_20_39_RATIO,
        MetricKey.POPULATION_AGE_20_39_RATIO,
        "20·30대 비율",
        "percent",
        "composition",
        None,
    ),
    MetricDefinition(
        "population",
        MetricKey.POPULATION_AGE_40_59_RATIO,
        MetricKey.POPULATION_AGE_40_59_RATIO,
        MetricKey.POPULATION_AGE_40_59_RATIO,
        "40·50대 비율",
        "percent",
        "composition",
        None,
    ),
    MetricDefinition(
        "population",
        MetricKey.POPULATION_AGE_60_79_RATIO,
        MetricKey.POPULATION_AGE_60_79_RATIO,
        MetricKey.POPULATION_AGE_60_79_RATIO,
        "60·70대 비율",
        "percent",
        "composition",
        None,
    ),
    MetricDefinition(
        "population",
        MetricKey.POPULATION_AGE_80_PLUS_RATIO,
        MetricKey.POPULATION_AGE_80_PLUS_RATIO,
        MetricKey.POPULATION_AGE_80_PLUS_RATIO,
        "80대 이상 비율",
        "percent",
        "composition",
        None,
    ),
    MetricDefinition(
        "population",
        MetricKey.POPULATION_DOMESTIC_RATIO,
        MetricKey.POPULATION_DOMESTIC_RATIO,
        MetricKey.POPULATION_DOMESTIC_RATIO,
        "내국인 비율",
        "percent",
        "composition",
        None,
    ),
    MetricDefinition(
        "population",
        MetricKey.POPULATION_FOREIGN_RATIO,
        MetricKey.POPULATION_FOREIGN_RATIO,
        MetricKey.POPULATION_FOREIGN_RATIO,
        "외국인 비율",
        "percent",
        "composition",
        None,
    ),
)


CATEGORY_METRIC_WEIGHTS = {
    category_key: {
        definition.comparison_metric_key: definition.weight
        for definition in METRIC_DEFINITIONS
        if definition.category_key == category_key and definition.weight is not None
    }
    for category_key in ("convenience", "safety", "noise", "traffic")
}
