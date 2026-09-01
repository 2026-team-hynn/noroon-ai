import json

import pytest
import requests

from app.clients.seoul_district_client import SeoulDistrictClient
from app.services.collectors.construction_collector import (
    ConstructionCollector,
)


ACTIVE_CONSTRUCTION = {
    "BGNCST_YMD": "20200101",
    "CMCN_PRNMNT_YMD": "20991231",
    "STDG_CD": "1111010200",
}


@pytest.mark.parametrize(
    "body",
    [
        [ACTIVE_CONSTRUCTION],
        {
            "items": [ACTIVE_CONSTRUCTION],
            "totalCount": 1,
        },
    ],
)
def test_construction_collector_accepts_both_body_shapes(body) -> None:
    collector = ConstructionCollector()
    collector.client.get_construction_sites = lambda page_no: json.dumps({"body": body})

    assert collector.collect() == [
        {"admin_code": "1111010200"},
    ]


def test_construction_collector_keeps_rows_regardless_of_schedule() -> None:
    rows = [
        {
            "STDG_CD": "1168010100",
            "BGNCST_YMD": "20200101",
            "CMCN_PRNMNT_YMD": "20200102",
        }
    ]

    assert ConstructionCollector._extract_construction_sites(rows) == [
        {"admin_code": "1168010100"},
    ]


def test_seoul_district_client_reports_non_json_without_api_key(
    monkeypatch,
) -> None:
    response = requests.Response()
    response.status_code = 200
    response.headers["content-type"] = "text/plain"
    response._content = b"blocked response"

    monkeypatch.setattr(
        "app.clients.seoul_district_client.requests.get",
        lambda *args, **kwargs: response,
    )

    with pytest.raises(RuntimeError) as exc_info:
        SeoulDistrictClient("do-not-expose-this-key").get_districts()

    message = str(exc_info.value)
    assert "non-JSON response" in message
    assert "blocked response" in message
    assert "do-not-expose-this-key" not in message
