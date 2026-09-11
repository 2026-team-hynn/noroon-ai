from pathlib import Path

import pandas as pd

from app.core.database import SessionLocal
from app.models.region import Region
from app.models.region_mapping import RegionMapping


def load_regions() -> list[Region]:
    file_path = (
        Path("data/raw")
        / "법정동코드_전체자료.txt"
    )

    rows = []

    current_sido_code = ""
    current_sido_name = ""

    current_sigungu_code = ""
    current_sigungu_name = ""

    with open(
        file_path,
        encoding="euc-kr",
    ) as file:
        lines = file.readlines()

    for line in lines[1:]:
        cols = [
            value.strip()
            for value in line.split("\t")
        ]

        if len(cols) < 3:
            continue

        code = cols[0]
        name = cols[1]
        status = cols[2]

        if status != "존재":
            continue

        suffix8 = code[2:]
        suffix5 = code[5:]

        if suffix8 == "00000000":
            current_sido_code = code[:2]
            current_sido_name = name
            continue

        if suffix5 == "00000":
            current_sigungu_code = code[:5]
            current_sigungu_name = (
                name.split(" ")[-1]
            )
            continue

        rows.append(
            Region(
                region_code=code,
                region_name=name.split(" ")[-1],
                sigungu_code=current_sigungu_code,
                sigungu_name=current_sigungu_name,
                sido_code=current_sido_code,
                sido_name=current_sido_name,
            )
        )

    return rows


def load_region_mappings() -> list[RegionMapping]:
    file_path = (
        Path("data/raw")
        / "KIKmix_20260325.xlsx"
    )

    df = pd.read_excel(
        file_path
    )

    db = SessionLocal()

    try:
        valid_region_codes = {
            region_code
            for (
                region_code,
            ) in db.query(
                Region.region_code
            ).all()
        }
    finally:
        db.close()

    mappings = []

    seen = set()

    for _, row in df.iterrows():
        admin_name_value = row.get(
            "읍면동명"
        )

        if pd.isna(
            admin_name_value
        ):
            continue

        admin_name = str(
            admin_name_value
        ).strip()

        admin_code = str(
            int(
                row["행정동코드"]
            )
        )

        region_code = str(
            int(
                row["법정동코드"]
            )
        )

        end_date = row.get(
            "말소일자"
        )

        if pd.notna(
            end_date
        ):
            continue

        if (
            len(admin_code) != 10
            or len(region_code) != 10
        ):
            continue

        if region_code.endswith(
            "0000"
        ):
            continue

        if (
            region_code
            not in valid_region_codes
        ):
            continue

        key = (
            f"{region_code}_{admin_code}"
        )

        if key in seen:
            continue

        seen.add(key)

        mappings.append(
            RegionMapping(
                region_code=region_code,
                admin_code=admin_code,
                admin_name=admin_name,
            )
        )

    print(
        f"parsed mappings={len(mappings)}"
    )

    if mappings:
        print(
            "sample="
            f"{mappings[0].region_code}, "
            f"{mappings[0].admin_code}, "
            f"{mappings[0].admin_name}"
        )

    return mappings

def main() -> None:
    db = SessionLocal()

    try:
        region_count = (
            db.query(Region)
            .count()
        )

        if region_count == 0:
            print(
                "loading regions..."
            )

            regions = load_regions()

            print(
                f"regions={len(regions)}"
            )

            db.bulk_save_objects(
                regions
            )

            db.commit()

            print(
                "region insert complete"
            )
        else:
            print(
                f"region already exists ({region_count})"
            )

        mapping_count = (
            db.query(
                RegionMapping
            ).count()
        )

        if mapping_count == 0:
            mappings = (
                load_region_mappings()
            )

            print(
                f"mappings={len(mappings)}"
            )

            db.bulk_save_objects(
                mappings
            )

            db.commit()

            print(
                "mapping insert complete"
            )
        else:
            print(
                f"mapping already exists ({mapping_count})"
            )

    finally:
        db.close()


if __name__ == "__main__":
    main()