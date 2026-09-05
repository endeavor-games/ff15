"""awards and player_awards catalog

Revision ID: 0011
Revises: 0010
Create Date: 2026-09-05 18:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None

_INITIAL_AWARDS = [
    {"code": "SPLIT_MVP", "name": "Split MVP", "default_weight": 10.0, "description": "Melhor jogador do split regular"},
    {"code": "FINALS_MVP", "name": "Finals MVP", "default_weight": 8.0, "description": "Melhor jogador da grande final"},
    {"code": "ALL_PRO_1ST", "name": "1st All-Pro Team", "default_weight": 5.0, "description": "Melhor jogador do role na seleção do split"},
    {"code": "ALL_PRO_2ND", "name": "2nd All-Pro Team", "default_weight": 3.0, "description": "Segundo melhor jogador do role no split"},
    {"code": "ALL_PRO_3RD", "name": "3rd All-Pro Team", "default_weight": 1.5, "description": "Terceiro melhor jogador do role no split"},
    {"code": "ROOKIE_OF_SPLIT", "name": "Rookie of the Split", "default_weight": 4.0, "description": "Melhor estreante da temporada"},
]


def upgrade() -> None:
    awards_table = op.create_table(
        "awards",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("code", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=64), nullable=False),
        sa.Column("default_weight", sa.Numeric(precision=4, scale=2), server_default="1.0", nullable=False),
        sa.Column("description", sa.String(length=256), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_awards")),
        sa.UniqueConstraint("code", name=op.f("uq_awards_code")),
    )

    op.create_table(
        "player_awards",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("player_id", sa.Integer(), nullable=False),
        sa.Column("season_id", sa.Integer(), nullable=False),
        sa.Column("award_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["award_id"], ["awards.id"], name=op.f("fk_player_awards_award_id_awards"), ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["player_id"], ["players.id"], name=op.f("fk_player_awards_player_id_players"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["season_id"], ["seasons.id"], name=op.f("fk_player_awards_season_id_seasons"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_player_awards")),
        sa.UniqueConstraint("player_id", "season_id", "award_id", name="uq_player_season_award"),
    )
    op.create_index("idx_player_awards_player", "player_awards", ["player_id"], unique=False)
    op.create_index("idx_player_awards_season", "player_awards", ["season_id"], unique=False)
    op.create_index("idx_player_awards_award", "player_awards", ["award_id"], unique=False)

    op.bulk_insert(awards_table, _INITIAL_AWARDS)


def downgrade() -> None:
    op.drop_index("idx_player_awards_award", table_name="player_awards")
    op.drop_index("idx_player_awards_season", table_name="player_awards")
    op.drop_index("idx_player_awards_player", table_name="player_awards")
    op.drop_table("player_awards")
    op.drop_table("awards")
