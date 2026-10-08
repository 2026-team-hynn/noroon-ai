from app.batch.collect_housing_history import build_month_range


def test_build_month_range_returns_five_year_window() -> None:
    months = build_month_range("202507")

    assert len(months) == 60
    assert months[0] == "202008"
    assert months[-1] == "202507"
