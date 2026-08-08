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
        df["시도명"].astype(str).str.strip() == "서울특별시"
    ].copy()

    # 폐지된 매핑 제외
    df = df[
        df["말소일자"].isna()
        | (df["말소일자"].astype(str).str.strip() == "")
    ].copy()

    result: dict[tuple[str, str, str], dict] = {}

    grouped = df.groupby(
        ["시도명", "시군구명", "읍면동명"],
        dropna=True,
    )

    for (
        sido_name,
        sigungu_name,
        admin_name,
    ), group in grouped:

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
                f"{sido_name} {sigungu_name} {admin_name} "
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
def normalize_sido_name(sido_name: str) -> str:
    """
    서울시 행정동 마스터 API의 시도명을
    KIKmix의 시도명 형식으로 변환한다.
    """

    if sido_name == "서울":
        return "서울특별시"

    return sido_name


def get_region_mapping_for_district(
    mapping: dict[tuple[str, str, str], dict],
    district_row: dict,
) -> dict:
    """
    서울시 행정동 마스터 API row를
    KIKmix 기반 지역 매핑으로 변환한다.
    """

    sido_name = normalize_sido_name(
        str(district_row["CTPV_NM"]).strip()
    )

    sigungu_name = str(
        district_row["CGG_NM"]
    ).strip()

    admin_name = str(
        district_row["DONG_NM"]
    ).strip()

    key = (
        sido_name,
        sigungu_name,
        admin_name,
    )

    result = mapping.get(key)

    if result is None:
        raise KeyError(
            "KIKmix 매핑을 찾을 수 없습니다: "
            f"{sido_name} {sigungu_name} {admin_name}"
        )

    return {
        "dong_id": str(
            district_row["DONG_ID"]
        ).strip(),
        "admin_code": result["admin_code"],
        "region_codes": result["region_codes"],
    }