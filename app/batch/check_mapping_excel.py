from pathlib import Path

import pandas as pd


def main() -> None:
    file_path = (
        Path("data/raw")
        / "KIKmix_20260325.xlsx"
    )

    df = pd.read_excel(
        file_path
    )

    row = df.iloc[2]

    print(
        row["행정동코드"],
        type(row["행정동코드"])
    )

    print(
        row["법정동코드"],
        type(row["법정동코드"])
    )


if __name__ == "__main__":
    main()