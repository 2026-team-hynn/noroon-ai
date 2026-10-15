"""Add pre-generated region analysis summary snapshots.

Revision ID: 20261010_01
Revises: 20260929_01
Create Date: 2026-10-10
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20261010_01"
down_revision: str | Sequence[str] | None = "20260929_01"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "region_analysis_summary_snapshot",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("region_code", sa.String(length=10), nullable=False),
        sa.Column("snapshot_version", sa.String(length=50), nullable=False),
        sa.Column("calculation_version", sa.String(length=50), nullable=False),
        sa.Column("feature_version", sa.String(length=30), nullable=False),
        sa.Column("rag_version", sa.String(length=30), nullable=False),
        sa.Column("prompt_version", sa.String(length=30), nullable=False),
        sa.Column("model_name", sa.String(length=100), nullable=False),
        sa.Column("summaries_json", sa.JSON(), nullable=False),
        sa.Column("content_hash", sa.String(length=64), nullable=False),
        sa.Column("data_warning", sa.Boolean(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column(
            "generated_at",
            sa.DateTime(),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column("activated_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(
            ["region_code"],
            ["region.region_code"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "region_code",
            "snapshot_version",
            name="uq_region_analysis_summary_snapshot",
        ),
    )
    op.create_index(
        "idx_analysis_summary_snapshot_region",
        "region_analysis_summary_snapshot",
        ["region_code"],
    )
    op.create_index(
        "idx_analysis_summary_snapshot_version",
        "region_analysis_summary_snapshot",
        ["snapshot_version"],
    )
    op.create_index(
        "idx_analysis_summary_snapshot_status",
        "region_analysis_summary_snapshot",
        ["status"],
    )


def downgrade() -> None:
    op.drop_index(
        "idx_analysis_summary_snapshot_status",
        table_name="region_analysis_summary_snapshot",
    )
    op.drop_index(
        "idx_analysis_summary_snapshot_version",
        table_name="region_analysis_summary_snapshot",
    )
    op.drop_index(
        "idx_analysis_summary_snapshot_region",
        table_name="region_analysis_summary_snapshot",
    )
    op.drop_table("region_analysis_summary_snapshot")
