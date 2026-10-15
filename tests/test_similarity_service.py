from app.batch.similarity.feature_vector_builder import FeatureVectorBuilder
from app.core.constants.metric import MetricKey
from app.services.similarity_service import SimilarityService


class FakeDb:
    def __init__(self) -> None:
        self.flushed = False
        self.committed = False

    def flush(self) -> None:
        self.flushed = True

    def commit(self) -> None:
        self.committed = True


class FakeVectorBuilder:
    def build_all(self, **kwargs):
        assert kwargs["contract_type"] == "jeonse"
        return (
            {
                "A": {"traffic": [1.0], "population": [0.2]},
                "B": {"traffic": [0.9], "population": [0.2]},
                "C": {"traffic": [0.8], "population": [0.1]},
            },
            {
                "A": 0.3,
                "B": 0.4,
            },
        )


class FakeRepository:
    def __init__(self) -> None:
        self.deleted = []
        self.saved = []

    def delete_version(self, **kwargs) -> int:
        self.deleted.append(kwargs)
        return 0

    def upsert(self, **kwargs) -> None:
        self.saved.append(kwargs)


def test_similarity_uses_selected_housing_and_falls_back_when_missing() -> None:
    service = SimilarityService()
    service.vector_builder = FakeVectorBuilder()
    service.repository = FakeRepository()
    db = FakeDb()

    saved_count = service.build(
        db=db,
        feature_version="2026.08",
        housing_data_version="2025",
        population_data_version="202607",
        model_version="similarity-v3",
        contract_type="jeonse",
        top_n=10,
    )

    saved_pairs = {
        (item["region_code"], item["similar_region_code"])
        for item in service.repository.saved
    }

    # A/B는 전세금이 있어 전세금이 없는 C를 후보에서 제외한다.
    assert ("A", "C") not in saved_pairs
    assert ("B", "C") not in saved_pairs
    assert ("A", "B") in saved_pairs
    assert ("B", "A") in saved_pairs

    # C는 전세금이 없어 공통 벡터만으로 A/B를 비교한다.
    assert ("C", "A") in saved_pairs
    assert ("C", "B") in saved_pairs
    assert saved_count == 4
    assert db.flushed is True
    assert db.committed is True
    assert all(
        item["contract_type"] == "jeonse"
        for item in service.repository.saved
    )


def test_contract_type_selects_one_housing_metric() -> None:
    assert FeatureVectorBuilder._get_housing_metric_key("jeonse") == (
        MetricKey.HOUSING_JEONSE_DEPOSIT
    )
    assert FeatureVectorBuilder._get_housing_metric_key("monthly") == (
        MetricKey.HOUSING_MONTHLY_RENT
    )
