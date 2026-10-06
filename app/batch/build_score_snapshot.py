from app.core.database import SessionLocal
from app.services.score_snapshot_service import (
    ScoreSnapshotService,
)


FEATURE_VERSION = "2026.10"
MODEL_VERSION = "basic-v2"


def main():
    db = SessionLocal()

    try:
        service = ScoreSnapshotService()

        saved_count = service.build(
            db=db,
            feature_version=FEATURE_VERSION,
            model_version=MODEL_VERSION,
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
