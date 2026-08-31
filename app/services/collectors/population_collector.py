import logging
from concurrent.futures import (
    ThreadPoolExecutor,
    as_completed,
)

from app.services.collectors.population_client import (
    PopulationClient,
)


logger = logging.getLogger(__name__)


class PopulationCollector:

    MAX_WORKERS = 8

    def __init__(
        self,
        client: PopulationClient | None = None,
    ) -> None:

        self.client = (
            client
            or PopulationClient()
        )

    def collect(
        self,
        admm_codes: list[str],
        srch_fr_ym: str,
        srch_to_ym: str,
        reg_se_cd: str = "1",
        num_of_rows: int = 100,
    ) -> list[dict]:

        normalized_codes = [
            str(code).strip()
            for code in admm_codes
            if str(code).strip()
        ]

        total_count = len(
            normalized_codes
        )

        collected_rows: list[dict] = []

        print(
            f"[POPULATION] collection started "
            f"requested={total_count}, "
            f"reg_se_cd={reg_se_cd}, "
            f"workers={self.MAX_WORKERS}",
            flush=True,
        )

        def collect_one(
            admm_cd: str,
        ) -> tuple[str, list[dict]]:

            try:

                rows = self.client.collect(
                    admm_cd=admm_cd,
                    srch_fr_ym=srch_fr_ym,
                    srch_to_ym=srch_to_ym,
                    level="7",
                    reg_se_cd=reg_se_cd,
                    num_of_rows=num_of_rows,
                )

                return (
                    admm_cd,
                    rows,
                )

            except Exception as e:

                logger.warning(
                    "Population collection failed "
                    "(admm_cd=%s): %s",
                    admm_cd,
                    e,
                )

                return (
                    admm_cd,
                    [],
                )

        completed_count = 0

        with ThreadPoolExecutor(
            max_workers=self.MAX_WORKERS,
        ) as executor:

            futures = {
                executor.submit(
                    collect_one,
                    admm_cd,
                ): admm_cd
                for admm_cd in normalized_codes
            }

            for future in as_completed(
                futures
            ):

                admm_cd = futures[
                    future
                ]

                try:

                    (
                        result_code,
                        rows,
                    ) = future.result()

                except Exception as e:

                    logger.warning(
                        "Population future failed "
                        "(admm_cd=%s): %s",
                        admm_cd,
                        e,
                    )

                    rows = []

                completed_count += 1

                print(
                    f"[POPULATION] progress "
                    f"{completed_count}/{total_count} "
                    f"admm_cd={admm_cd} "
                    f"rows={len(rows)}",
                    flush=True,
                )

                for row in rows:

                    normalized_row = (
                        self._normalize_row(
                            row=row,
                            default_admm_cd=(
                                result_code
                            ),
                            reg_se_cd=reg_se_cd,
                        )
                    )

                    collected_rows.append(
                        normalized_row
                    )

        print(
            f"[POPULATION] collection finished "
            f"requested={total_count}, "
            f"collected_rows={len(collected_rows)}",
            flush=True,
        )
        return collected_rows

    def _normalize_row(
        self,
        row: dict,
        default_admm_cd: str,
        reg_se_cd: str,
    ) -> dict:

        normalized_row = {
            "admm_cd": str(
                row.get(
                    "admmCd",
                    default_admm_cd,
                )
            ).strip(),

            "stats_ym": str(
                row.get(
                    "statsYm",
                    "",
                )
            ).strip(),

            "reg_se_cd": str(
                row.get(
                    "regSeCd",
                    reg_se_cd,
                )
            ).strip(),

            "ctpv_nm": row.get(
                "ctpvNm"
            ),

            "sgg_nm": row.get(
                "sggNm"
            ),

            "dong_nm": row.get(
                "dongNm"
            ),

            "tong": row.get(
                "tong"
            ),

            "ban": row.get(
                "ban"
            ),

            "total": self._to_float(
                row.get(
                    "totNmprCnt"
                )
            ),

            "male": self._to_float(
                row.get(
                    "maleNmprCnt"
                )
            ),

            "female": self._to_float(
                row.get(
                    "femlNmprCnt"
                )
            ),
        }

        for age in range(
            0,
            11,
        ):

            if age == 10:

                age_key = (
                    "100_plus"
                )

            else:

                age_key = (
                    f"{age * 10}_"
                    f"{age * 10 + 9}"
                )

            normalized_row[
                f"male_{age_key}"
            ] = self._to_float(
                row.get(
                    self._male_field(
                        age
                    )
                )
            )

            normalized_row[
                f"female_{age_key}"
            ] = self._to_float(
                row.get(
                    self._female_field(
                        age
                    )
                )
            )

        return normalized_row

    @staticmethod
    def _male_field(
        age: int,
    ) -> str:

        return (
            f"male{age * 10}"
            f"AgeNmprCnt"
        )

    @staticmethod
    def _female_field(
        age: int,
    ) -> str:

        return (
            f"feml{age * 10}"
            f"AgeNmprCnt"
        )

    @staticmethod
    def _to_float(
        value,
    ) -> float:

        if value is None:
            return 0.0

        value = str(
            value
        ).strip()

        if not value:
            return 0.0

        return float(value)
