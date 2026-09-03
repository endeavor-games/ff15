"""team_season_overall cache table

Cria a tabela de cache do bounded context 'rating' (`team_season_overall`) e
dropa as 2 colunas especulativas nunca usadas de `team_seasons`
(`overall_cache`, `overall_cache_updated_at`). Autogerada de Base.metadata e
revisada à mão.

Revision ID: 0002
Revises: 0001
Create Date: 2026-09-02 22:26:13.626164

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '0002'
down_revision: Union[str, Sequence[str], None] = '0001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'team_season_overall',
        sa.Column('team_season_id', sa.Integer(), nullable=False),
        sa.Column('geral', sa.Numeric(precision=6, scale=2, asdecimal=False), nullable=False),
        sa.Column('role_overalls', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('source_watermark', sa.DateTime(timezone=True), nullable=False),
        sa.Column('computed_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['team_season_id'], ['team_seasons.id'], name=op.f('fk_team_season_overall_team_season_id_team_seasons')),
        sa.PrimaryKeyConstraint('team_season_id', name=op.f('pk_team_season_overall')),
    )
    op.drop_column('team_seasons', 'overall_cache')
    op.drop_column('team_seasons', 'overall_cache_updated_at')


def downgrade() -> None:
    """Downgrade schema."""
    op.add_column(
        "team_seasons",
        sa.Column("overall_cache_updated_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "team_seasons",
        sa.Column("overall_cache", sa.Numeric(precision=6, scale=2), nullable=True),
    )
    op.drop_table("team_season_overall")
