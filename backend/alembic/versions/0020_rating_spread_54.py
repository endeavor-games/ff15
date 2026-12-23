"""Amplitude da nota de 60 para 54 em rating_v2_configs

Só troca a linha que ainda está no padrão antigo: valor ajustado no painel fica.
Depois dela, rode recompute_card_overalls e recompute_ratings.

Revision ID: 0020
Revises: 0019
Create Date: 2026-12-23
"""
from typing import Sequence, Union

from alembic import op

revision: str = "0020"
down_revision: Union[str, Sequence[str], None] = "0019"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("UPDATE rating_v2_configs SET spread_scale = 54 WHERE id = 1 AND spread_scale = 60")
    op.alter_column("rating_v2_configs", "spread_scale", server_default="54.00")


def downgrade() -> None:
    op.alter_column("rating_v2_configs", "spread_scale", server_default="60.00")
    op.execute("UPDATE rating_v2_configs SET spread_scale = 60 WHERE id = 1 AND spread_scale = 54")
