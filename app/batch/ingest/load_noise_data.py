from pathlib import Path

import pandas as pd
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.utils.logger import (
    get_logger,
)

logger = get_logger(__name__)
from app.services.noise_service import NoiseService

BASE_DIR = Path(__file__).resolve().parents[3]

CSV_PATH = (
    BASE_DIR
    / "data"
    / "raw"
    / "noise"
    / "noise_complaint.csv"
)


def main() -> None:
    logger.info(
        "===== Noise Pipeline Started ====="
    )

    db: Session = SessionLocal()

    try:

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

            if str(column[1]).strip() == "자치구별(2)":
                district_column = column

            elif str(column[1]).strip() == "소음진동 민원":
                noise_column = column

        if district_column is None:
            raise RuntimeError("자치구 컬럼을 찾을 수 없습니다.")

        if noise_column is None:
            raise RuntimeError("소음진동 민원 컬럼을 찾을 수 없습니다.")

        rows = []

        for _, row in df.iterrows():

            district = str(row[district_column]).strip()

            # 헤더행 / 합계행 제거
            if district in (
                "",
                "자치구별(2)",
                "소계",
            ):
                continue

            complaint = row[noise_column]

            if pd.isna(complaint):
                continue

            try:
                complaint = int(complaint)
            except (ValueError, TypeError):
                continue

            rows.append(
                {
                    "district_name": district,
                    "complaint_count": complaint,
                }
            )

        grouped = NoiseService.group_by_district(rows)

        for district_name, complaint_count in grouped.items():

            saved_count = NoiseService.save_noise_metrics(
                db=db,
                district_name=district_name,
                complaint_count=complaint_count,
            )
            logger.info(
                "%s -> %s regions",
                district_name,
                saved_count,
            )
            logger.info(
                "%s saved",
                district_name,
            )


        db.commit()
        logger.info(
            "Noise metrics saved"
        )
        
        logger.info(
            "Saved districts=%s",
            len(grouped),
        )

    finally:
        logger.info(
            "===== Noise Pipeline Finished ====="
        )
        db.close()


if __name__ == "__main__":
    main()