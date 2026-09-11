"""Apply migrations and initialize reference data.

Run from the repository root:

    python -m app.batch.init

This command is intentionally non-destructive and can be run more than once.
"""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect

from app.batch.seed_dataset_catalog import main as seed_dataset_catalog
from app.batch.seed_region import main as seed_region
from app.core.database import engine


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _run_migrations() -> None:
    config = Config(str(PROJECT_ROOT / "alembic.ini"))
    command.upgrade(config, "head")


def _print_table_summary() -> None:
    inspector = inspect(engine)
    table_names = sorted(inspector.get_table_names())

    print("===== local database tables =====")
    for table_name in table_names:
        print(f"- {table_name}")
    print(f"total={len(table_names)}")
    print("=================================")


def main() -> None:
    print("[1/3] Applying database migrations...")
    _run_migrations()

    print("[2/3] Seeding dataset catalog...")
    seed_dataset_catalog()

    print("[3/3] Seeding regions and region mappings...")
    seed_region()

    _print_table_summary()
    print("Local database initialization complete.")


if __name__ == "__main__":
    main()
