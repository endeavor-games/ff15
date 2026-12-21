"""Adiciona o dono (id anônimo do navegador) em manager_runs

Runs criadas antes desta migration ficam com player_id NULL: continuam no banco,
mas a API não as mostra a ninguém.

Revision ID: 0019
Revises: 0018
Create Date: 2026-12-21
"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

revision: str = "0019"
down_revision: Union[str, Sequence[str], None] = "0018"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("manager_runs", sa.Column("player_id", sa.Uuid(), nullable=True))
    op.create_index("ix_manager_runs_player_id", "manager_runs", ["player_id"])


def downgrade() -> None:
    op.drop_index("ix_manager_runs_player_id", table_name="manager_runs")
    op.drop_column("manager_runs", "player_id")
