from app.core.database import SessionLocal
from app.services.similarity_service import (
    SimilarityService,
)


FEATURE_VERSION = "2026.08"
HOUSING_DATA_VERSION = "2025"
POPULATION_DATA_VERSION = "202607"

MODEL_VERSION = "basic-v1"
TOP_N = 10


def main():
    db = SessionLocal()

    try:
        service = SimilarityService()

        saved_count = service.build(
            db=db,
            feature_version=FEATURE_VERSION,
            housing_data_version=(
                HOUSING_DATA_VERSION
            ),
            population_data_version=(
                POPULATION_DATA_VERSION
            ),
            model_version=MODEL_VERSION,
            top_n=TOP_N,
        )

        print("===== region similarity =====")
        print(
            f"saved_similarity_count={saved_count}"
        )
        print("=============================")

    finally:
        db.close()


if __name__ == "__main__":
    main()