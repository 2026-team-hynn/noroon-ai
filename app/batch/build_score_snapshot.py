from app.core.config import settings
from app.core.database import SessionLocal
from app.services.score_snapshot_service import (
    ScoreSnapshotService,
)


def main():
    db = SessionLocal()

    try:
        service = ScoreSnapshotService()

        saved_count = service.build(
            db=db,
            feature_version=settings.FEATURE_VERSION,
            model_version=settings.MODEL_VERSION,
        )

        print("===== score snapshot =====")
        print(
            f"saved_snapshot_count={saved_count}"
        )
        print("==========================")

    finally:
        db.close()


if __name__ == "__main__":
    main()
