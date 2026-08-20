from app.core.database import SessionLocal
from app.pipelines.housing_pipeline import HousingPipeline


DEAL_YMDS = (
    "202409",
    "202410",
    "202411",
    "202412",
    "202501",
    "202502",
    "202503",
    "202504",
    "202505",
    "202506",
)


def main() -> None:

    for deal_ymd in DEAL_YMDS:

        print(
            f"===== Housing History: {deal_ymd} ====="
        )

        db = SessionLocal()

        try:

            HousingPipeline.run(
                db=db,
                deal_ymd=deal_ymd,
                build_metrics=False,
            )

        finally:

            db.close()


if __name__ == "__main__":
    main()