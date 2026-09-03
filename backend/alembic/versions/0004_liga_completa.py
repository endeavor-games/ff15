"""liga completa: matches.stage/round + league_runs

Adiciona `matches.stage` (ENUM match_stage: GROUP|PLAYOFF, nullable — NULL =
partida exhibition de POST /simulation/matches) e `matches.round` (SmallInteger
nullable: grupo=0, QF=1, SF=2, Final=3), com índice parcial
`idx_matches_league` em (season_id, stage, round) WHERE stage IS NOT NULL.

Cria `league_runs` (1 run por season, UNIQUE season_id) guardando o root seed
e o campeão. Autogerada de Base.metadata e revisada à mão.

Revision ID: 0004
Revises: 0003
Create Date: 2026-09-03 17:24:46.651354

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '0004'
down_revision: Union[str, Sequence[str], None] = '0003'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

match_stage = postgresql.ENUM(
    'GROUP', 'PLAYOFF', name='match_stage', create_type=False,
)


def upgrade() -> None:
    match_stage.create(op.get_bind(), checkfirst=True)
    op.add_column(
        'matches',
        sa.Column('stage', match_stage, nullable=True),
    )
    op.add_column(
        'matches',
        sa.Column('round', sa.SmallInteger(), nullable=True),
    )
    op.create_index(
        'idx_matches_league', 'matches', ['season_id', 'stage', 'round'],
        unique=False, postgresql_where=sa.text('stage IS NOT NULL'),
    )
    op.create_table(
        'league_runs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('season_id', sa.Integer(), nullable=False),
        sa.Column('seed', sa.BigInteger(), nullable=False),
        sa.Column('champion_team_season_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True),
                  server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(
            ['season_id'], ['seasons.id'],
            name=op.f('fk_league_runs_season_id_seasons')),
        sa.ForeignKeyConstraint(
            ['champion_team_season_id'], ['team_seasons.id'],
            name=op.f('fk_league_runs_champion_team_season_id_team_seasons')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_league_runs')),
        sa.UniqueConstraint('season_id', name='uq_league_runs_season_id'),
    )


def downgrade() -> None:
    op.drop_table('league_runs')
    op.drop_index('idx_matches_league', table_name='matches',
                  postgresql_where=sa.text('stage IS NOT NULL'))
    op.drop_column('matches', 'round')
    op.drop_column('matches', 'stage')
    match_stage.drop(op.get_bind(), checkfirst=True)
