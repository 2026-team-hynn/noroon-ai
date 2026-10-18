from app.core.config import settings
from app.core.database import SessionLocal
from app.services.feature_service import FeatureService


def main():
    db = SessionLocal()

    try:
        service = FeatureService()

        saved_count = service.build(
            db=db,
            feature_version=settings.FEATURE_VERSION,
        )

        print("===== region feature =====")
        print(
            f"saved_feature_count={saved_count}"
        )
        print("==========================")

    finally:
        db.close()


if __name__ == "__main__":
    main()
