from pathlib import Path

import pandas as pd
from sqlalchemy.orm import Session

from app.batch.ingest.load_region_mapping import (
    get_admin_name_candidates,
    load_region_mapping,
)
from app.core.constants.aggregation import (
    AggregationMethod,
)
from app.core.constants.dataset import (
    DatasetCode,
)
from app.core.constants.metric import (
    MetricKey,
)
from app.core.constants.normalization import (
    NormalizationMethod,
)
from app.repositories.dataset_repository import (
    DatasetRepository,
)


class AreaPipeline:

    DATASET_CODE = DatasetCode.AREA
    METRIC_KEY = MetricKey.ESTIMATED_LEGAL_DONG_AREA

    SOURCE_FILE = Path(
        "data/raw/행정구역면적_2025.csv"
    )

    DATA_VERSION = "2025"

    @classmethod
    def run(
        cls,
        db: Session,
    ) -> dict:

        print(
            "===== Area Pipeline Started ====="
        )

        mapping = load_region_mapping()

        region_area = cls._build_region_area(
            mapping=mapping,
        )

        print(
            f"Estimated legal-dong areas="
            f"{len(region_area)}"
        )

        saved_count = 0

        for region_code, area_km2 in region_area.items():

            DatasetRepository.upsert_metric(
                db=db,
                dataset_code=cls.DATASET_CODE,
                region_code=region_code,
                metric_key=cls.METRIC_KEY,
                metric_value=area_km2,
                aggregation_method=(
                    AggregationMethod.SUM
                ),
                normalization_method=(
                    NormalizationMethod.NONE
                ),
                data_version=cls.DATA_VERSION,
            )

            saved_count += 1

        db.commit()

        total_area = sum(
            region_area.values()
        )

        print(
            "Area metrics saved "
            f"(regions={saved_count} "
            f"total_area={total_area:.2f} "
            f"data_version={cls.DATA_VERSION})"
        )

        print(
            "===== Area Pipeline Finished ====="
        )

        return {
            "region_count": len(
                region_area
            ),
            "saved_count": saved_count,
            "total_area": total_area,
        }

    @classmethod
    def _build_region_area(
        cls,
        mapping: dict,
    ) -> dict[str, float]:

        if not cls.SOURCE_FILE.exists():
            raise FileNotFoundError(
                "행정구역면적 CSV를 찾을 수 없습니다: "
                f"{cls.SOURCE_FILE}"
            )

        df = pd.read_csv(
            cls.SOURCE_FILE,
            header=[0, 1, 2],
            encoding="utf-8-sig",
        )

        df.columns = [
            str(column[2]).strip()
            for column in df.columns
        ]

        df = df.iloc[
            :,
            [0, 1, 2, 3],
        ]

        df.columns = [
            "sido",
            "sigungu",
            "dong",
            "area_km2",
        ]

        df = df[
            (df["sido"] == "서울시")
            & (df["sigungu"] != "소계")
            & (df["dong"] != "소계")
        ].copy()

        df["area_km2"] = pd.to_numeric(
            df["area_km2"],
            errors="coerce",
        )

        df = df[
            df["area_km2"].notna()
        ].copy()

        region_area: dict[str, float] = {}

        failed: list[
            tuple[str, str]
        ] = []

        for _, row in df.iterrows():

            sigungu = str(
                row["sigungu"]
            ).strip()

            dong = str(
                row["dong"]
            ).strip()

            area_km2 = float(
                row["area_km2"]
            )

            result = cls._find_mapping(
                mapping=mapping,
                sigungu=sigungu,
                dong=dong,
            )

            if result is None:

                failed.append(
                    (
                        sigungu,
                        dong,
                    )
                )

                continue

            region_codes = result[
                "region_codes"
            ]

            if not region_codes:
                failed.append(
                    (
                        sigungu,
                        dong,
                    )
                )

                continue

            allocated_area = (
                area_km2
                / len(region_codes)
            )

            for region_code in region_codes:

                region_area[
                    region_code
                ] = (
                    region_area.get(
                        region_code,
                        0.0,
                    )
                    + allocated_area
                )

        if failed:

            raise ValueError(
                "행정동 → 법정동 면적 매핑 실패 "
                f"{len(failed)}건: "
                f"{failed[:20]}"
            )

        return region_area

    @staticmethod
    def _find_mapping(
        mapping: dict,
        sigungu: str,
        dong: str,
    ) -> dict | None:

        for candidate in (
            get_admin_name_candidates(
                dong
            )
        ):

            key = (
                "서울특별시",
                sigungu,
                candidate,
            )

            result = mapping.get(
                key
            )

            if result is not None:
                return result

        return None