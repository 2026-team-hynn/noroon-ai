from pathlib import Path

import pandas as pd

from app.utils.logger import (
    get_logger,
)

logger = get_logger(__name__)

BASE_DIR = Path(__file__).resolve().parents[3]

CSV_PATH = (
    BASE_DIR
    / "data"
    / "raw"
    / "noise"
    / "noise_complaint.csv"
)


class ComplaintCsvCollector:

    @classmethod
    def collect(
        cls,
    ) -> list[dict]:

        df = pd.read_csv(
            CSV_PATH,
            header=[0, 1],
        )

        logger.info(
            "Noise data loaded rows=%s",
            len(df),
        )

        district_column = None
        noise_column = None

        for column in df.columns:

            if (
                str(column[1]).strip()
                == "자치구별(2)"
            ):
                district_column = column

            elif (
                str(column[1]).strip()
                == "소음진동 민원"
            ):
                noise_column = column

        if district_column is None:
            raise RuntimeError(
                "자치구 컬럼을 찾을 수 없습니다."
            )

        if noise_column is None:
            raise RuntimeError(
                "소음진동 민원 컬럼을 찾을 수 없습니다."
            )

        rows = []

        for _, row in df.iterrows():

            district = str(
                row[district_column]
            ).strip()

            if district in (
                "",
                "자치구별(2)",
                "소계",
            ):
                continue

            complaint = row[
                noise_column
            ]

            if pd.isna(
                complaint
            ):
                continue

            try:

                complaint = int(
                    complaint
                )

            except (
                ValueError,
                TypeError,
            ):
                continue

            rows.append(
                {
                    "sigungu_name": district,
                    "complaint_count": complaint,
                }
            )

        logger.info(
            "Complaint rows=%s",
            len(rows),
        )

        return rows