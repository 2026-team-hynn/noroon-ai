"""Split region similarity snapshots by housing contract type.

Revision ID: 20260929_01
Revises: 20260901_01
Create Date: 2026-09-29
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20260929_01"
down_revision: str | Sequence[str] | None = "20260901_01"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_constraint(
        "uq_similarity_pair",
        "region_similarity",
        type_="unique",
    )
    op.drop_constraint(
        "uq_similarity_rank",
        "region_similarity",
        type_="unique",
    )
    op.add_column(
        "region_similarity",
        sa.Column("contract_type", sa.String(length=10), nullable=True),
    )

    # 기존 snapshot은 전세/월세가 한 벡터에 섞여 있어 재사용할 수 없다.
    op.execute(sa.text("DELETE FROM region_similarity"))
    op.alter_column(
        "region_similarity",
        "contract_type",
        existing_type=sa.String(length=10),
        nullable=False,
    )

    op.create_unique_constraint(
        "uq_similarity_pair",
        "region_similarity",
        (
            "region_code",
            "similar_region_code",
            "contract_type",
            "feature_version",
            "model_version",
        ),
    )
    op.create_unique_constraint(
        "uq_similarity_rank",
        "region_similarity",
        (
            "region_code",
            "rank_order",
            "contract_type",
            "feature_version",
            "model_version",
        ),
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_similarity_pair",
        "region_similarity",
        type_="unique",
    )
    op.drop_constraint(
        "uq_similarity_rank",
        "region_similarity",
        type_="unique",
    )

    # 두 계약 유형 snapshot을 기존 단일 키로 합칠 수 없어 제거한다.
    op.execute(sa.text("DELETE FROM region_similarity"))
    op.create_unique_constraint(
        "uq_similarity_pair",
        "region_similarity",
        (
            "region_code",
            "similar_region_code",
            "feature_version",
            "model_version",
        ),
    )
    op.create_unique_constraint(
        "uq_similarity_rank",
        "region_similarity",
        (
            "region_code",
            "rank_order",
            "feature_version",
            "model_version",
        ),
    )
    op.drop_column("region_similarity", "contract_type")
