"""Add percentile snapshot tables.

Revision ID: 20260831_01
Revises: 20260825_01
Create Date: 2026-08-31
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20260831_01"
down_revision: str | Sequence[str] | None = "20260825_01"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


METRIC_TABLE = "region_metric_percentile_snapshot"
CATEGORY_TABLE = "region_category_percentile_snapshot"


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if not inspector.has_table(METRIC_TABLE):
        op.create_table(
            METRIC_TABLE,
            sa.Column(
                "id",
                sa.BigInteger(),
                autoincrement=True,
                nullable=False,
            ),
            sa.Column("region_code", sa.String(10), nullable=False),
            sa.Column("category_key", sa.String(30), nullable=False),
            sa.Column("metric_key", sa.String(50), nullable=False),
            sa.Column("data_version", sa.String(30), nullable=False),
            sa.Column(
                "calculation_version",
                sa.String(30),
                nullable=False,
            ),
            sa.Column(
                "display_value",
                sa.Numeric(18, 6),
                nullable=False,
            ),
            sa.Column(
                "comparison_value",
                sa.Numeric(18, 6),
                nullable=False,
            ),
            sa.Column("direction", sa.String(30), nullable=False),
            sa.Column("rank_order", sa.Integer(), nullable=False),
            sa.Column("cohort_size", sa.Integer(), nullable=False),
            sa.Column(
                "top_percent",
                sa.Numeric(5, 2),
                nullable=False,
            ),
            sa.Column(
                "created_at",
                sa.DateTime(),
                server_default=sa.text("CURRENT_TIMESTAMP"),
                nullable=False,
            ),
            sa.Column(
                "updated_at",
                sa.DateTime(),
                server_default=sa.text("CURRENT_TIMESTAMP"),
                nullable=False,
            ),
            sa.ForeignKeyConstraint(
                ["region_code"],
                ["region.region_code"],
                name="fk_metric_percentile_region",
                ondelete="CASCADE",
            ),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint(
                "region_code",
                "metric_key",
                "data_version",
                "calculation_version",
                name="uq_region_metric_percentile_snapshot",
            ),
        )
        op.create_index(
            "idx_metric_percentile_region",
            METRIC_TABLE,
            ["region_code"],
        )
        op.create_index(
            "idx_metric_percentile_metric",
            METRIC_TABLE,
            ["metric_key"],
        )
        op.create_index(
            "idx_metric_percentile_version",
            METRIC_TABLE,
            ["calculation_version"],
        )

    if not inspector.has_table(CATEGORY_TABLE):
        op.create_table(
            CATEGORY_TABLE,
            sa.Column(
                "id",
                sa.BigInteger(),
                autoincrement=True,
                nullable=False,
            ),
            sa.Column("region_code", sa.String(10), nullable=False),
            sa.Column("category_key", sa.String(30), nullable=False),
            sa.Column(
                "category_score",
                sa.Numeric(5, 2),
                nullable=False,
            ),
            sa.Column("feature_version", sa.String(30), nullable=False),
            sa.Column(
                "calculation_version",
                sa.String(30),
                nullable=False,
            ),
            sa.Column("rank_order", sa.Integer(), nullable=False),
            sa.Column("cohort_size", sa.Integer(), nullable=False),
            sa.Column(
                "top_percent",
                sa.Numeric(5, 2),
                nullable=False,
            ),
            sa.Column(
                "created_at",
                sa.DateTime(),
                server_default=sa.text("CURRENT_TIMESTAMP"),
                nullable=False,
            ),
            sa.Column(
                "updated_at",
                sa.DateTime(),
                server_default=sa.text("CURRENT_TIMESTAMP"),
                nullable=False,
            ),
            sa.ForeignKeyConstraint(
                ["region_code"],
                ["region.region_code"],
                name="fk_category_percentile_region",
                ondelete="CASCADE",
            ),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint(
                "region_code",
                "category_key",
                "feature_version",
                "calculation_version",
                name="uq_region_category_percentile_snapshot",
            ),
        )
        op.create_index(
            "idx_category_percentile_region",
            CATEGORY_TABLE,
            ["region_code"],
        )
        op.create_index(
            "idx_category_percentile_category",
            CATEGORY_TABLE,
            ["category_key"],
        )
        op.create_index(
            "idx_category_percentile_version",
            CATEGORY_TABLE,
            ["calculation_version"],
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if inspector.has_table(CATEGORY_TABLE):
        op.drop_table(CATEGORY_TABLE)
    if inspector.has_table(METRIC_TABLE):
        op.drop_table(METRIC_TABLE)
