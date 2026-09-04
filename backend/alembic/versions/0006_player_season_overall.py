"""player_season_overall — cache do overall por carta (player_season)

Tabela de cache do contexto 'rating', granularidade por player_season (o
team_season_overall é por team_season). Derivada, nunca fonte de verdade.
Autogerada de Base.metadata e revisada à mão.

Revision ID: 0006
Revises: 0005
Create Date: 2026-09-03 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = '0006'
down_revision: Union[str, Sequence[str], None] = '0005'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'player_season_overall',
        sa.Column('player_season_id', sa.Integer(), nullable=False),
        sa.Column('overall', sa.Numeric(precision=4, scale=1, asdecimal=False), nullable=False),
        sa.Column('cohort_size', sa.Integer(), nullable=False),
        sa.Column('source_watermark', sa.DateTime(timezone=True), nullable=False),
        sa.Column('computed_at', sa.DateTime(timezone=True),
                  server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(
            ['player_season_id'], ['player_seasons.id'], ondelete='CASCADE',
            name=op.f('fk_player_season_overall_player_season_id_player_seasons')),
        sa.PrimaryKeyConstraint('player_season_id', name=op.f('pk_player_season_overall')),
    )


def downgrade() -> None:
    op.drop_table('player_season_overall')
