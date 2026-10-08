"""Run database initialization and data pipelines in a defined order.

Examples:
    python -m app.batch.bootstrap --profile test
    python -m app.batch.bootstrap --profile full
    python -m app.batch.bootstrap --profile full --skip-init
"""

import argparse
from collections.abc import Callable
from pathlib import Path

from app.batch.build_percentile_snapshots import (
    run as build_percentile_snapshots,
)
from app.batch.build_region_feature import main as build_region_feature
from app.batch.build_score_snapshot import main as build_score_snapshot
from app.batch.calculate_similarity import main as calculate_similarity
from app.batch.ingest.load_area_data import main as load_area_data
from app.batch.ingest.load_commercial_data import main as load_commercial_data
from app.batch.ingest.load_housing_data import main as load_housing_data
from app.batch.ingest.load_living_data import main as load_living_data
from app.batch.ingest.load_noise_data import main as load_noise_data
from app.batch.ingest.load_population_data import main as load_population_data
from app.batch.ingest.load_safety_data import main as load_safety_data
from app.batch.ingest.load_traffic_data import main as load_traffic_data
from app.batch.ingest.load_subway_data import run as load_subway_data
from app.batch.init import main as initialize_database
from app.core.config import settings


Step = tuple[str, Callable[[], None]]

TEST_STEPS: list[Step] = [
    ("load area data", load_area_data),
    ("build region features", build_region_feature),
]

FULL_STEPS: list[Step] = [
    ("load area data", load_area_data),
    ("load noise data", load_noise_data),
    ("load safety data", load_safety_data),
    ("load commercial data", load_commercial_data),
    ("load population data", load_population_data),
    ("load living data", load_living_data),
    ("load traffic data", load_traffic_data),
    (
        "load subway accessibility data",
        lambda: load_subway_data(Path(settings.SUBWAY_SNAPSHOT_PATH)),
    ),
    ("load housing data", load_housing_data),
    ("build region features", build_region_feature),
    ("build score snapshots", build_score_snapshot),
    (
        "build percentile snapshots",
        lambda: build_percentile_snapshots(settings.FEATURE_VERSION),
    ),
    ("calculate region similarities", calculate_similarity),
]

FULL_REQUIRED_SETTINGS = (
    "MOIS_FLOOD_API_KEY",
    "MOIS_CCTV_API_KEY",
    "MOIS_CONSTRUCTION_API_KEY",
    "SEMAS_API_KEY",
    "MOIS_API_KEY",
    "MOIS_ELEMENTARY_SCHOOL_API_KEY",
    "MOIS_MIDDLE_SCHOOL_API_KEY",
    "MOIS_HIGH_SCHOOL_API_KEY",
    "SEOUL_BUS_API_KEY",
    "SEOUL_DISTRICT_API_KEY",
    "SUBWAY_SNAPSHOT_PATH",
    "MOLIT_OFFICETEL_API_KEY",
    "MOLIT_ROWHOUSE_API_KEY",
    "MOLIT_APARTMENT_API_KEY",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Initialize and populate the Noroon AI database.",
    )
    parser.add_argument(
        "--profile",
        choices=("test", "full"),
        default="test",
        help=(
            "test uses bundled local data; full also calls external APIs "
            "and builds all derived data"
        ),
    )
    parser.add_argument(
        "--skip-init",
        action="store_true",
        help="skip schema and reference-data initialization",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="print the execution plan without changing the database",
    )
    return parser.parse_args()


def build_steps(profile: str, skip_init: bool) -> list[Step]:
    steps: list[Step] = []

    if not skip_init:
        steps.append(("initialize database", initialize_database))

    steps.extend(TEST_STEPS if profile == "test" else FULL_STEPS)
    return steps


def validate_full_profile_settings() -> None:
    missing = [
        name
        for name in FULL_REQUIRED_SETTINGS
        if not str(getattr(settings, name, "")).strip()
    ]

    if not missing:
        return

    formatted = "\n".join(f"  - {name}" for name in missing)
    raise SystemExit(
        "Full profile cannot start because required settings are missing "
        f"from .env:\n{formatted}\n"
        "Set these values or use --profile test for an offline API test."
    )


def main() -> None:
    args = parse_args()
    steps = build_steps(args.profile, args.skip_init)

    print(f"profile={args.profile}")
    print("execution plan:")
    for index, (name, _) in enumerate(steps, start=1):
        print(f"  {index}. {name}")

    if args.dry_run:
        print("Dry run complete; no database changes were made.")
        return

    if args.profile == "full":
        validate_full_profile_settings()

    for index, (name, run) in enumerate(steps, start=1):
        print(f"\n[{index}/{len(steps)}] {name}")
        run()

    print("\nBootstrap complete.")


if __name__ == "__main__":
    main()
