from app.core.constants.housing import HousingType
from app.services.collectors.housing_collector import HousingCollector


def _response(items: int, total_count: int, page_no: int) -> str:
    rows = "".join(
        "<item>"
        f"<deposit>{page_no * 1000 + index}</deposit>"
        "<monthlyRent>10</monthlyRent>"
        "<contractTerm>24</contractTerm>"
        "<sggCd>11110</sggCd>"
        "<umdNm>청운동</umdNm>"
        "<dealYear>2025</dealYear>"
        "<dealMonth>7</dealMonth>"
        "</item>"
        for index in range(items)
    )
    return (
        "<response><body>"
        f"<pageNo>{page_no}</pageNo><numOfRows>1000</numOfRows>"
        f"<totalCount>{total_count}</totalCount><items>{rows}</items>"
        "</body></response>"
    )


def test_collect_fetches_all_housing_pages() -> None:
    collector = HousingCollector()
    calls: list[int] = []

    def get_page(**kwargs: object) -> str:
        page_no = int(kwargs["page_no"])
        calls.append(page_no)
        return _response(1000 if page_no == 1 else 201, 1201, page_no)

    collector.collectors[HousingType.APARTMENT] = get_page

    rows = collector.collect(HousingType.APARTMENT, "11110", "202507")

    assert calls == [1, 2]
    assert len(rows) == 1201


def test_collect_stops_after_single_page() -> None:
    collector = HousingCollector()
    calls: list[int] = []

    def get_page(**kwargs: object) -> str:
        page_no = int(kwargs["page_no"])
        calls.append(page_no)
        return _response(2, 2, page_no)

    collector.collectors[HousingType.OFFICETEL] = get_page

    rows = collector.collect(HousingType.OFFICETEL, "11110", "202507")

    assert calls == [1]
    assert len(rows) == 2
