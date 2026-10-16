from unittest.mock import MagicMock
from unittest.mock import patch

from app.models.raw_dataset_value import RawDatasetValue
from app.services.housing_raw_dataset_service import HousingRawDatasetService


def test_replace_deal_data_excludes_low_monthly_rent_and_keeps_jeonse() -> None:
    db = MagicMock()
    rows = [
        {
            "region_code": "1111010100",
            "housing_type": "rowhouse",
            "deposit": 20000,
            "monthly_rent": 0,
        },
        {
            "region_code": "1111010100",
            "housing_type": "rowhouse",
            "deposit": 1000,
            "monthly_rent": 29,
        },
        {
            "region_code": "1111010100",
            "housing_type": "rowhouse",
            "deposit": 1000,
            "monthly_rent": 30,
        },
    ]

    with patch.object(HousingRawDatasetService, "_delete_existing"):
        saved_count = HousingRawDatasetService.replace_deal_data(
            db=db,
            rows=rows,
            data_version="2025",
            deal_ymd="202507",
        )

    assert saved_count == 2
    entities = db.bulk_insert_mappings.call_args.args[1]
    assert [entity["metric_value"] for entity in entities] == [20000, 30]
    assert [entity["metric_key"] for entity in entities] == [
        "housing_jeonse_deposit",
        "housing_monthly_rent",
    ]
    assert db.bulk_insert_mappings.call_args.args[0] is RawDatasetValue
