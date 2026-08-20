from app.core.database import SessionLocal
from app.pipelines.traffic_pipeline import (
    TrafficPipeline,
)


def main() -> None:

    db = SessionLocal()

    try:

        TrafficPipeline.run(
            db=db,
            crtr_dd="20260803",
        )

    finally:

        db.close()


if __name__ == "__main__":
    main()