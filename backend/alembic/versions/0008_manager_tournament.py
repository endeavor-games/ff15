"""Cria tabela manager_run_tournaments vinculada a manager_runs

Revision ID: 0008
Revises: 0007
Create Date: 2026-09-04
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0008"
down_revision: Union[str, Sequence[str], None] = "0007"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column(
        "manager_runs",
        "status",
        existing_type=sa.String(length=16),
        type_=sa.String(length=32),
    )
    op.create_table(
        "manager_run_tournaments",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("run_id", sa.Integer(), nullable=False),
        sa.Column("current_phase", sa.String(length=32), nullable=False),
        sa.Column("current_round", sa.SmallInteger(), nullable=False, server_default="1"),
        sa.Column("state_data", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["run_id"], ["manager_runs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("run_id"),
    )


def downgrade() -> None:
    op.drop_table("manager_run_tournaments")
    # NÃO encolhe manager_runs.status de volta pra VARCHAR(16): o código grava
    # status como "TOURNAMENT_GROUPS"/"TOURNAMENT_PLAYOFFS" (17/19 chars) desde
    # esta mesma revisão pra frente, e uma run que já passou por isso faria o
    # ALTER COLUMN falhar com "value too long". Encolher a coluna não desfaz
    # nada de funcional — o que importa reverter é a tabela do torneio.
