import pytest

from app.batch.similarity.similarity_calculator import SimilarityCalculator


def test_similarity_compares_absolute_levels_instead_of_vector_direction() -> None:
    score = SimilarityCalculator().calculate(
        source_vector={"traffic": [0.8], "population": [0.8, 0.8]},
        target_vector={"traffic": [0.4], "population": [0.4, 0.4]},
    )

    assert score == pytest.approx(0.6)


def test_similarity_balances_groups_with_different_dimensions() -> None:
    score = SimilarityCalculator().calculate(
        source_vector={"traffic": [1.0], "population": [1.0] * 12},
        target_vector={"traffic": [1.0], "population": [0.0] * 12},
    )

    assert score == pytest.approx(1 - (0.5 ** 0.5))


def test_similarity_rejects_different_groups() -> None:
    with pytest.raises(ValueError, match="groups do not match"):
        SimilarityCalculator().calculate(
            source_vector={"traffic": [1.0]},
            target_vector={"safety": [1.0]},
        )
