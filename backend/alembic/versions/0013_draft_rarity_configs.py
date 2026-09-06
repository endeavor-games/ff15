"""draft_rarity_configs table

Revision ID: 0013
Revises: 0012
Create Date: 2026-09-06
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0013"
down_revision: Union[str, Sequence[str], None] = "0012"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    table = op.create_table(
        "draft_rarity_configs",
        sa.Column("difficulty", sa.String(length=32), primary_key=True),
        sa.Column("weight_horrivel", sa.Numeric(6, 2), nullable=False),
        sa.Column("weight_ruim", sa.Numeric(6, 2), nullable=False),
        sa.Column("weight_mediano", sa.Numeric(6, 2), nullable=False),
        sa.Column("weight_bom", sa.Numeric(6, 2), nullable=False),
        sa.Column("weight_muito_bom", sa.Numeric(6, 2), nullable=False),
        sa.Column("weight_lendario", sa.Numeric(6, 2), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )

    op.bulk_insert(
        table,
        [
            {
                "difficulty": "normal",
                "weight_horrivel": 2.0,
                "weight_ruim": 8.0,
                "weight_mediano": 35.0,
                "weight_bom": 65.0,
                "weight_muito_bom": 45.0,
                "weight_lendario": 25.0,
            },
            {
                "difficulty": "challenger",
                "weight_horrivel": 3.0,
                "weight_ruim": 12.0,
                "weight_mediano": 45.0,
                "weight_bom": 60.0,
                "weight_muito_bom": 28.0,
                "weight_lendario": 14.0,
            },
        ],
    )


def downgrade() -> None:
    op.drop_table("draft_rarity_configs")
