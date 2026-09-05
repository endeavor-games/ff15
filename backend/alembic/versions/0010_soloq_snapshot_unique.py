"""Adiciona UniqueConstraint(player_id, snapshot_date) em
player_soloq_snapshots — fecha a lacuna que impedia um upsert idempotente
por dia (sub-projeto E2: ETL Riot API / solo queue).

Revision ID: 0010
Revises: 0009
Create Date: 2026-09-05
"""
from typing import Sequence, Union

from alembic import op

revision: str = "0010"
down_revision: Union[str, Sequence[str], None] = "0009"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_unique_constraint(
        "uq_soloq_snapshots_player_date",
        "player_soloq_snapshots",
        ["player_id", "snapshot_date"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_soloq_snapshots_player_date",
        "player_soloq_snapshots",
        type_="unique",
    )
