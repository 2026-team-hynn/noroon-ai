import re

import pandas as pd


KIKMIX_PATH = "data/raw/KIKmix_20260325.xlsx"


def load_region_mapping() -> dict[tuple[str, str, str], dict]:
    """
    KIKmix를 기반으로
    (시도명, 시군구명, 읍면동명)
    -> 행정동코드 + 법정동코드 목록
    매핑을 생성한다.

    서울시 교통 데이터에서 사용하는 행정동만 대상으로 한다.
    """

    df = pd.read_excel(KIKMIX_PATH)

    required_columns = [
        "행정동코드",
        "시도명",
        "시군구명",
        "읍면동명",
        "법정동코드",
        "말소일자",
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"KIKmix 필수 컬럼 누락: {missing_columns}"
        )

    # 서울시 데이터만 사용
    df = df[
        df["시도명"].astype(str).str.strip()
        == "서울특별시"
    ].copy()

    # 폐지된 매핑 제외
    df = df[
        df["말소일자"].isna()
        | (
            df["말소일자"]
            .astype(str)
            .str.strip()
            == ""
        )
    ].copy()

    result: dict[tuple[str, str, str], dict] = {}

    grouped = df.groupby(
        [
            "시도명",
            "시군구명",
            "읍면동명",
        ],
        dropna=True,
    )

    for (
        sido_name,
        sigungu_name,
        admin_name,
    ), group in grouped:

        sido_name = str(
            sido_name
        ).strip()

        sigungu_name = str(
            sigungu_name
        ).strip()

        admin_name = str(
            admin_name
        ).strip()

        admin_codes = (
            group["행정동코드"]
            .astype(str)
            .str.strip()
            .unique()
            .tolist()
        )

        if len(admin_codes) != 1:
            raise ValueError(
                "동일한 시도/시군구/행정동명에 "
                f"여러 행정동코드가 존재합니다: "
                f"{sido_name} "
                f"{sigungu_name} "
                f"{admin_name} "
                f"-> {admin_codes}"
            )

        region_codes = (
            group["법정동코드"]
            .astype(str)
            .str.strip()
            .unique()
            .tolist()
        )

        result[
            (
                sido_name,
                sigungu_name,
                admin_name,
            )
        ] = {
            "admin_code": admin_codes[0],
            "region_codes": region_codes,
        }

    return result


def normalize_sido_name(
    sido_name: str,
) -> str:
    """
    서울시 행정동 마스터 API의 시도명을
    KIKmix의 시도명 형식으로 변환한다.
    """

    if sido_name == "서울":
        return "서울특별시"

    return sido_name


def get_admin_name_candidates(
    admin_name: str,
) -> list[str]:
    """
    서울시 행정동 마스터 API와 KIKmix 간의
    행정동 명칭 차이를 고려하여 검색 후보를 생성한다.

    검색 우선순위:
    1. 원본 명칭
    2. 쉼표 -> 마침표 변환
    3. 제N동 형식 변환
    4. 쉼표 -> 마침표 + 제N동 변환
    """

    admin_name = admin_name.strip()

    candidates = []

    def add_candidate(
        candidate: str,
    ) -> None:
        candidate = candidate.strip()

        if candidate and candidate not in candidates:
            candidates.append(candidate)

    # 1. 원본
    add_candidate(admin_name)

    # 2. 쉼표 -> 마침표
    dot_name = admin_name.replace(
        ",",
        ".",
    )

    add_candidate(dot_name)

    # 3. 숫자 묶음이 있는 N동 / N.N동 형식
    #
    # 예:
    # 상일1동
    # 면목3.8동
    # 상계3.4동
    # 종로1.2.3.4가동
    #
    # '가동'과 '동' 모두 대응
    match = re.match(
        r"^(.*?)(\d+(?:\.\d+)*)(가?동)$",
        dot_name,
    )

    if match:
        prefix = match.group(1)
        numbers = match.group(2)
        suffix = match.group(3)

        add_candidate(
            f"{prefix}제{numbers}{suffix}"
        )

    return candidates


def get_region_mapping_for_district(
    mapping: dict[tuple[str, str, str], dict],
    district_row: dict,
) -> dict:
    """
    서울시 행정동 마스터 API row를
    KIKmix 기반 지역 매핑으로 변환한다.

    KIKmix와 행정동 마스터의 명칭 차이를 고려하여
    여러 후보명을 순차적으로 조회한다.
    """

    sido_name = normalize_sido_name(
        str(
            district_row["CTPV_NM"]
        ).strip()
    )

    sigungu_name = str(
        district_row["CGG_NM"]
    ).strip()

    original_admin_name = str(
        district_row["DONG_NM"]
    ).strip()

    if (
        sigungu_name == "동대문구"
        and original_admin_name == "용신동"
    ):
        return {
            "admin_code": "11060810",
            "region_codes": [
                "1123010100",
                "1123010200",
            ],
        }

    candidates = get_admin_name_candidates(
        original_admin_name
    )

    result = None
    matched_admin_name = None

    for admin_name in candidates:

        key = (
            sido_name,
            sigungu_name,
            admin_name,
        )

        result = mapping.get(key)

        if result is not None:
            matched_admin_name = admin_name
            break

    if result is None:
        raise KeyError(
            "KIKmix 매핑을 찾을 수 없습니다: "
            f"{sido_name} "
            f"{sigungu_name} "
            f"{original_admin_name} "
            f"(후보={candidates})"
        )

    return {
        "dong_id": str(
            district_row["DONG_ID"]
        ).strip(),
        "admin_code": result["admin_code"],
        "region_codes": result["region_codes"],
    }