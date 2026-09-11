"""Adopt the current Noroon schema as the Alembic baseline.

Revision ID: 20260825_01
Revises:
Create Date: 2026-08-25
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

import app.models  # noqa: F401
from app.core.database import Base


revision: str = "20260825_01"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


SCORE_TABLES = (
    "region_feature",
    "region_score_snapshot",
)


def _column_names(bind: sa.Connection, table_name: str) -> set[str]:
    return {
        column["name"]
        for column in sa.inspect(bind).get_columns(table_name)
    }


def _align_score_table(bind: sa.Connection, table_name: str) -> None:
    columns = _column_names(bind, table_name)

    if "convenience_score" not in columns:
        if "commercial_score" in columns:
            op.alter_column(
                table_name,
                "commercial_score",
                new_column_name="convenience_score",
                existing_type=sa.Numeric(5, 2),
                existing_nullable=False,
            )
        else:
            op.add_column(
                table_name,
                sa.Column(
                    "convenience_score",
                    sa.Numeric(5, 2),
                    nullable=False,
                    server_default="0",
                ),
            )

    columns = _column_names(bind, table_name)
    for column_name in ("education_score", "traffic_score"):
        if column_name not in columns:
            op.add_column(
                table_name,
                sa.Column(
                    column_name,
                    sa.Numeric(5, 2),
                    nullable=False,
                    server_default="0",
                ),
            )


def upgrade() -> None:
    bind = op.get_bind()

    # Supports both a new empty database and databases created by the legacy
    # numbered SQL files. create_all only creates missing tables.
    Base.metadata.create_all(bind=bind)

    for table_name in SCORE_TABLES:
        _align_score_table(bind, table_name)

    raw_columns = _column_names(bind, "raw_dataset_value")
    if "data_version" not in raw_columns:
        op.add_column(
            "raw_dataset_value",
            sa.Column("data_version", sa.String(30), nullable=True),
        )

    raw_indexes = {
        index["name"]
        for index in sa.inspect(bind).get_indexes("raw_dataset_value")
    }
    if "idx_raw_data_version" not in raw_indexes:
        op.create_index(
            "idx_raw_data_version",
            "raw_dataset_value",
            ["data_version"],
        )


def downgrade() -> None:
    # This baseline may adopt a database containing team data. Dropping its
    # schema automatically would be destructive, so downgrade is a no-op.
    pass
