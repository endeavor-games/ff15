"""manager_run — run do Modo Manager + seus 5 slots de draft

manager_runs: uma run de draft (seed, status DRAFTING/ROSTER_LOCKED/ABANDONED,
orçamento de re-rolls). manager_run_slots: 5 linhas por run, uma por role, com
o pacote atual (reroll_count) e a carta escolhida (picked_player_season_id).
Reusa o ENUM role_type da 0001 (create_type=False, sem .create()).
Autogerada de Base.metadata e revisada à mão.

Revision ID: 0007
Revises: 0006
Create Date: 2026-09-04 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '0007'
down_revision: Union[str, Sequence[str], None] = '0006'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

role_type = postgresql.ENUM(
    'TOP', 'JUNGLE', 'MID', 'ADC', 'SUPPORT',
    name='role_type', create_type=False,
)


def upgrade() -> None:
    op.create_table(
        'manager_runs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('seed', sa.BigInteger(), nullable=False),
        sa.Column('status', sa.String(length=16), nullable=False),
        sa.Column('rerolls_remaining', sa.SmallInteger(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True),
                  server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_manager_runs')),
    )
    op.create_table(
        'manager_run_slots',
        sa.Column('run_id', sa.Integer(), nullable=False),
        sa.Column('role', role_type, nullable=False),
        sa.Column('reroll_count', sa.SmallInteger(),
                  server_default=sa.text('0'), nullable=False),
        sa.Column('picked_player_season_id', sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ['run_id'], ['manager_runs.id'], ondelete='CASCADE',
            name=op.f('fk_manager_run_slots_run_id_manager_runs')),
        sa.ForeignKeyConstraint(
            ['picked_player_season_id'], ['player_seasons.id'],
            name=op.f('fk_manager_run_slots_picked_player_season_id_player_seasons')),
        sa.PrimaryKeyConstraint('run_id', 'role', name=op.f('pk_manager_run_slots')),
    )


def downgrade() -> None:
    op.drop_table('manager_run_slots')
    op.drop_table('manager_runs')
