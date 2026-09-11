from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_get_region_detail_scores_with_averages() -> None:
    response = client.get("/api/v1/regions/1130510300/detail")

    assert response.status_code == 200
    body = response.json()
    assert body["region_code"] == "1130510300"
    assert body["region_name"] == "수유동"
    assert body["sigungu_name"] == "강북구"
    assert set(body["scores"]) == {
        "convenience",
        "safety",
        "noise",
        "traffic",
    }
    for score in body["scores"].values():
        assert set(score) == {
            "region_score",
            "sigungu_average_score",
            "seoul_average_score",
        }
        assert all(isinstance(value, float) for value in score.values())
        assert all(0 <= value <= 100 for value in score.values())
