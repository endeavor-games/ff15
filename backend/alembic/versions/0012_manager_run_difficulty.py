"""Adiciona coluna difficulty em manager_runs

Revision ID: 0012
Revises: 0011
Create Date: 2026-09-06
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0012"
down_revision: Union[str, Sequence[str], None] = "0011"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "manager_runs",
        sa.Column(
            "difficulty",
            sa.String(length=32),
            server_default="normal",
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column("manager_runs", "difficulty")
