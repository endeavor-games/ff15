"""matches season_id nullable + narrative_log

Afrouxa `matches.season_id` para nullable (partida simulada cross-era grava
`NULL` — não pertence a nenhuma season) e adiciona `matches.narrative_log`
(`JSONB NOT NULL DEFAULT '[]'::jsonb`), o log narrativo gerado pelo motor de
orquestração de partida. Autogerada de Base.metadata e revisada à mão.

ATENÇÃO: `downgrade()` é destrutivo. O `ALTER COLUMN season_id SET NOT NULL`
falha se houver `matches` com `season_id IS NULL` (partidas simuladas
cross-era). É o comportamento correto — o downgrade remove a capacidade de
cross-era, e apagar/reatribuir essas linhas é decisão consciente do operador.

Revision ID: 0003
Revises: 0002
Create Date: 2026-09-03 10:01:52.044081

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '0003'
down_revision: Union[str, Sequence[str], None] = '0002'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "matches",
        sa.Column(
            "narrative_log",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
    )
    op.alter_column(
        "matches", "season_id", existing_type=sa.INTEGER(), nullable=True
    )


def downgrade() -> None:
    """Downgrade schema."""
    # ATENÇÃO: destrutivo. Falha se houver matches com season_id IS NULL
    # (partidas simuladas cross-era). É o comportamento correto — o downgrade
    # remove a capacidade de cross-era.
    op.alter_column(
        "matches", "season_id", existing_type=sa.INTEGER(), nullable=False
    )
    op.drop_column("matches", "narrative_log")
