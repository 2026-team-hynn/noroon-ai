"""Allow optional feature scores to be null.

Revision ID: 20260901_01
Revises: 20260831_01
Create Date: 2026-09-01
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20260901_01"
down_revision: str | Sequence[str] | None = "20260831_01"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


SCORE_TABLES = (
    "region_feature",
    "region_score_snapshot",
)


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    for table_name in SCORE_TABLES:
        if not inspector.has_table(table_name):
            continue

        columns = {
            column["name"]: column
            for column in inspector.get_columns(table_name)
        }
        for column_name in ("education_score", "traffic_score"):
            column = columns.get(column_name)
            if column is not None and not column["nullable"]:
                op.alter_column(
                    table_name,
                    column_name,
                    existing_type=sa.Numeric(5, 2),
                    nullable=True,
                )


def downgrade() -> None:
    # Existing rows may contain null optional scores. Converting them back to
    # NOT NULL automatically could fail or silently invent score values.
    pass
