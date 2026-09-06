"""rating_v2_configs table

Revision ID: 0014
Revises: 0013
Create Date: 2026-09-06
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0014"
down_revision: Union[str, Sequence[str], None] = "0013"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    table = op.create_table(
        "rating_v2_configs",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("anchor_ovr", sa.Numeric(5, 2), nullable=False, server_default="70.00"),
        sa.Column("spread_scale", sa.Numeric(5, 2), nullable=False, server_default="60.00"),
        sa.Column("lck_multiplier", sa.Numeric(4, 2), nullable=False, server_default="1.05"),
        sa.Column("lpl_multiplier", sa.Numeric(4, 2), nullable=False, server_default="0.98"),
        sa.Column("lec_multiplier", sa.Numeric(4, 2), nullable=False, server_default="1.00"),
        sa.Column("lcs_multiplier", sa.Numeric(4, 2), nullable=False, server_default="1.00"),
        sa.Column("cblol_multiplier", sa.Numeric(4, 2), nullable=False, server_default="1.00"),
        sa.Column("max_accolade_bonus", sa.Numeric(4, 2), nullable=False, server_default="2.50"),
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
                "id": 1,
                "anchor_ovr": 70.0,
                "spread_scale": 60.0,
                "lck_multiplier": 1.05,
                "lpl_multiplier": 0.98,
                "lec_multiplier": 1.00,
                "lcs_multiplier": 1.00,
                "cblol_multiplier": 1.00,
                "max_accolade_bonus": 2.5,
            }
        ],
    )


def downgrade() -> None:
    op.drop_table("rating_v2_configs")
