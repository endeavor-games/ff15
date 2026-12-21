"""league_runs.final_standings — colocação simulada fora de team_seasons

A simulação de liga gravava a colocação em `team_seasons.final_standing`, que é
a colocação REAL (ETL E3b) e alimenta as honrarias das cartas. Agora a
simulada fica em `league_runs.final_standings` (JSONB {team_season_id: posição}).

Runs antigas só tinham a colocação simulada em `final_standing`: o upgrade a
copia pra run e zera a coluna nas seasons com run, pra o ETL (que só preenche
NULL) restaurar a real. Seasons sem run não são tocadas.

Revision ID: 0016
Revises: 0015
Create Date: 2026-12-21
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0016"
down_revision: Union[str, Sequence[str], None] = "0015"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "league_runs",
        sa.Column("final_standings", postgresql.JSONB(astext_type=sa.Text()),
                  server_default=sa.text("'{}'::jsonb"), nullable=False),
    )
    op.execute(
        """
        UPDATE league_runs lr SET final_standings = COALESCE((
            SELECT jsonb_object_agg(ts.id::text, ts.final_standing)
            FROM team_seasons ts
            WHERE ts.season_id = lr.season_id AND ts.final_standing IS NOT NULL
        ), '{}'::jsonb)
        """
    )
    op.execute(
        "UPDATE team_seasons SET final_standing = NULL "
        "WHERE season_id IN (SELECT season_id FROM league_runs)"
    )


def downgrade() -> None:
    # Não devolve a colocação simulada pra team_seasons (era o bug).
    op.drop_column("league_runs", "final_standings")
