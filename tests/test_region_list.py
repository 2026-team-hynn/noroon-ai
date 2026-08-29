from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_get_all_regions() -> None:
    response = client.get("/api/v1/regions")

    assert response.status_code == 200

    regions = response.json()["regions"]
    assert len(regions) == 467
    assert set(regions[0]) == {
        "region_code",
        "region_name",
        "sigungu_code",
        "sigungu_name",
    }
