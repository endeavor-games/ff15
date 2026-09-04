"""external_identity: mapa id-externo -> id interno pro ETL

Tabela genérica (source, external_id, entity_type, entity_id) ligando um id de
fonte externa ao id da nossa entidade correspondente. Sem FK em entity_id —
aponta pra players, teams ou champions conforme entity_type; invariante
garantida pelo ETL (TD-28).

Reusa o ENUM data_source já materializado pela 0001 (create_type=False, sem
chamada a .create()).

Revision ID: 0005
Revises: 0004
Create Date: 2026-09-03 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '0005'
down_revision: Union[str, Sequence[str], None] = '0004'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

data_source = postgresql.ENUM(
    'LEAGUEPEDIA', 'ORACLES_ELIXIR', 'RIOT_API', 'MANUAL',
    name='data_source', create_type=False,
)


def upgrade() -> None:
    op.create_table(
        'external_identity',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('source', data_source, nullable=False),
        sa.Column('external_id', sa.String(length=128), nullable=False),
        sa.Column('entity_type', sa.String(length=32), nullable=False),
        sa.Column('entity_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True),
                  server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_external_identity')),
        sa.UniqueConstraint('source', 'external_id',
                            name='uq_external_identity_source_ext'),
    )
    op.create_index('idx_external_identity_entity', 'external_identity',
                    ['entity_type', 'entity_id'], unique=False)


def downgrade() -> None:
    op.drop_index('idx_external_identity_entity', table_name='external_identity')
    op.drop_table('external_identity')
