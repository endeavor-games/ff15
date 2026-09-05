"""Adiciona manager_runs.round_start_reroll_count (dedup de re-roll por rodada)

Sem essa coluna, um re-roll dentro da mesma rodada não tinha como excluir as
cartas já mostradas nas mãos anteriores DA MESMA rodada — só excluía cartas de
jogadores já pickados. `round_start_reroll_count` guarda o valor de
`INICIAL - rerolls_remaining` (rerolls globais já gastos) no instante em que a
rodada atual começou; a diferença entre esse baseline e o valor corrente é
"quantos re-rolls foram gastos NESTA rodada", usado por `draft_round_hand`
pra regenerar as mãos em sequência e nunca repetir quem já foi oferecido.

Revision ID: 0009
Revises: 0008
Create Date: 2026-09-05
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0009"
down_revision: Union[str, Sequence[str], None] = "0008"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "manager_runs",
        sa.Column(
            "round_start_reroll_count",
            sa.SmallInteger(),
            server_default="0",
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column("manager_runs", "round_start_reroll_count")
