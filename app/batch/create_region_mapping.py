from sqlalchemy import text

from app.core.database import SessionLocal


def main() -> None:
    db = SessionLocal()

    try:
        db.execute(
            text(
                """
                CREATE TABLE region_mapping (
                    id BIGINT NOT NULL AUTO_INCREMENT,

                    region_code VARCHAR(10) NOT NULL,

                    admin_code VARCHAR(10) NOT NULL,

                    admin_name VARCHAR(100) NOT NULL,

                    created_at DATETIME NOT NULL
                        DEFAULT CURRENT_TIMESTAMP,

                    updated_at DATETIME NOT NULL
                        DEFAULT CURRENT_TIMESTAMP
                        ON UPDATE CURRENT_TIMESTAMP,

                    PRIMARY KEY (id),

                    CONSTRAINT fk_region_mapping_region
                        FOREIGN KEY (region_code)
                        REFERENCES region(region_code)
                        ON DELETE CASCADE,

                    CONSTRAINT uq_region_admin
                        UNIQUE (
                            region_code,
                            admin_code
                        ),

                    INDEX idx_region_mapping_region_code (
                        region_code
                    ),

                    INDEX idx_region_mapping_admin_code (
                        admin_code
                    )
                )
                """
            )
        )

        db.commit()

        print(
            "region_mapping created"
        )

    finally:
        db.close()


if __name__ == "__main__":
    main()