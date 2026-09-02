"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-09-02 18:12:08.759657

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = '0001'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# ENUMs compartilhados — criados uma vez e reusados pelas colunas
# (create_type=False evita CREATE TYPE duplicado dentro de create_table).
role_type = postgresql.ENUM(
    'TOP', 'JUNGLE', 'MID', 'ADC', 'SUPPORT',
    name='role_type', create_type=False,
)
data_source = postgresql.ENUM(
    'LEAGUEPEDIA', 'ORACLES_ELIXIR', 'RIOT_API', 'MANUAL',
    name='data_source', create_type=False,
)
match_format = postgresql.ENUM(
    'BO1', 'BO3', 'BO5',
    name='match_format', create_type=False,
)
side_type = postgresql.ENUM(
    'BLUE', 'RED',
    name='side_type', create_type=False,
)
champion_class = postgresql.ENUM(
    'TANK', 'FIGHTER', 'ASSASSIN', 'MAGE', 'MARKSMAN', 'SUPPORT',
    name='champion_class', create_type=False,
)
objective_type = postgresql.ENUM(
    'DRAGON', 'HERALD', 'VOID_GRUB', 'BARON', 'TOWER',
    name='objective_type', create_type=False,
)

ALL_ENUMS = (
    role_type, data_source, match_format,
    side_type, champion_class, objective_type,
)


def upgrade() -> None:
    """Upgrade schema."""
    bind = op.get_bind()
    for enum in ALL_ENUMS:
        enum.create(bind, checkfirst=True)

    op.create_table('champions',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(length=64), nullable=False),
    sa.Column('primary_class', champion_class, nullable=False),
    sa.Column('release_year', sa.SmallInteger(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_champions')),
    sa.UniqueConstraint('name', name=op.f('uq_champions_name'))
    )
    op.create_table('regions',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(length=64), nullable=False),
    sa.Column('code', sa.String(length=8), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_regions')),
    sa.UniqueConstraint('code', name=op.f('uq_regions_code'))
    )
    op.create_table('leagues',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('region_id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(length=64), nullable=False),
    sa.Column('tier', sa.SmallInteger(), server_default='1', nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['region_id'], ['regions.id'], name=op.f('fk_leagues_region_id_regions')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_leagues')),
    sa.UniqueConstraint('region_id', 'name', name=op.f('uq_leagues_region_id'))
    )
    op.create_table('players',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('handle', sa.String(length=64), nullable=False),
    sa.Column('real_name', sa.String(length=128), nullable=True),
    sa.Column('country', sa.String(length=64), nullable=True),
    sa.Column('home_region_id', sa.Integer(), nullable=True),
    sa.Column('birth_year', sa.SmallInteger(), nullable=True),
    sa.Column('primary_role', role_type, nullable=True),
    sa.Column('debut_year', sa.SmallInteger(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['home_region_id'], ['regions.id'], name=op.f('fk_players_home_region_id_regions')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_players')),
    sa.UniqueConstraint('handle', name=op.f('uq_players_handle'))
    )
    op.create_index('idx_players_home_region', 'players', ['home_region_id'], unique=False)
    op.create_table('teams',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(length=128), nullable=False),
    sa.Column('short_code', sa.String(length=16), nullable=False),
    sa.Column('region_id', sa.Integer(), nullable=False),
    sa.Column('founded_year', sa.SmallInteger(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['region_id'], ['regions.id'], name=op.f('fk_teams_region_id_regions')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_teams')),
    sa.UniqueConstraint('short_code', 'region_id', name=op.f('uq_teams_short_code'))
    )
    op.create_table('seasons',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('league_id', sa.Integer(), nullable=False),
    sa.Column('year', sa.SmallInteger(), nullable=False),
    sa.Column('split_name', sa.String(length=32), nullable=False),
    sa.Column('patch_start', sa.String(length=16), nullable=False),
    sa.Column('patch_end', sa.String(length=16), nullable=False),
    sa.Column('start_date', sa.Date(), nullable=False),
    sa.Column('end_date', sa.Date(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['league_id'], ['leagues.id'], name=op.f('fk_seasons_league_id_leagues')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_seasons')),
    sa.UniqueConstraint('league_id', 'year', 'split_name', name=op.f('uq_seasons_league_id'))
    )
    op.create_table('player_soloq_snapshots',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('player_id', sa.Integer(), nullable=False),
    sa.Column('season_id', sa.Integer(), nullable=True),
    sa.Column('snapshot_date', sa.Date(), nullable=False),
    sa.Column('server_region', sa.String(length=8), nullable=False),
    sa.Column('rank_tier', sa.String(length=32), nullable=True),
    sa.Column('lp', sa.Integer(), nullable=True),
    sa.Column('source', data_source, server_default='RIOT_API', nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['player_id'], ['players.id'], name=op.f('fk_player_soloq_snapshots_player_id_players')),
    sa.ForeignKeyConstraint(['season_id'], ['seasons.id'], name=op.f('fk_player_soloq_snapshots_season_id_seasons')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_player_soloq_snapshots'))
    )
    op.create_index('idx_soloq_snapshots_player_date', 'player_soloq_snapshots', ['player_id', 'snapshot_date'], unique=False, postgresql_ops={'snapshot_date': 'DESC'})
    op.create_table('team_seasons',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('team_id', sa.Integer(), nullable=False),
    sa.Column('season_id', sa.Integer(), nullable=False),
    sa.Column('final_standing', sa.SmallInteger(), nullable=True),
    sa.Column('overall_cache', sa.Numeric(precision=6, scale=2, asdecimal=False), nullable=True),
    sa.Column('overall_cache_updated_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['season_id'], ['seasons.id'], name=op.f('fk_team_seasons_season_id_seasons')),
    sa.ForeignKeyConstraint(['team_id'], ['teams.id'], name=op.f('fk_team_seasons_team_id_teams')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_team_seasons')),
    sa.UniqueConstraint('team_id', 'season_id', name=op.f('uq_team_seasons_team_id'))
    )
    op.create_index('idx_team_seasons_season', 'team_seasons', ['season_id'], unique=False)
    op.create_table('matches',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('season_id', sa.Integer(), nullable=False),
    sa.Column('team_season_home_id', sa.Integer(), nullable=False),
    sa.Column('team_season_away_id', sa.Integer(), nullable=False),
    sa.Column('match_date', sa.Date(), nullable=False),
    sa.Column('format', match_format, server_default='BO3', nullable=False),
    sa.Column('winner_team_season_id', sa.Integer(), nullable=True),
    sa.Column('is_simulated', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('team_season_home_id <> team_season_away_id', name=op.f('ck_matches_teams_differ')),
    sa.ForeignKeyConstraint(['season_id'], ['seasons.id'], name=op.f('fk_matches_season_id_seasons')),
    sa.ForeignKeyConstraint(['team_season_away_id'], ['team_seasons.id'], name=op.f('fk_matches_team_season_away_id_team_seasons')),
    sa.ForeignKeyConstraint(['team_season_home_id'], ['team_seasons.id'], name=op.f('fk_matches_team_season_home_id_team_seasons')),
    sa.ForeignKeyConstraint(['winner_team_season_id'], ['team_seasons.id'], name=op.f('fk_matches_winner_team_season_id_team_seasons')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_matches'))
    )
    op.create_index('idx_matches_season', 'matches', ['season_id'], unique=False)
    op.create_table('player_champion_pool_soloq',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('player_soloq_snapshot_id', sa.Integer(), nullable=False),
    sa.Column('champion_id', sa.Integer(), nullable=False),
    sa.Column('games', sa.SmallInteger(), server_default='0', nullable=False),
    sa.Column('wins', sa.SmallInteger(), server_default='0', nullable=False),
    sa.Column('mastery_points', sa.Integer(), nullable=True),
    sa.ForeignKeyConstraint(['champion_id'], ['champions.id'], name=op.f('fk_player_champion_pool_soloq_champion_id_champions')),
    sa.ForeignKeyConstraint(['player_soloq_snapshot_id'], ['player_soloq_snapshots.id'], name=op.f('fk_player_champion_pool_soloq_player_soloq_snapshot_id_player_soloq_snapshots')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_player_champion_pool_soloq')),
    sa.UniqueConstraint('player_soloq_snapshot_id', 'champion_id', name=op.f('uq_player_champion_pool_soloq_player_soloq_snapshot_id'))
    )
    op.create_table('player_seasons',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('player_id', sa.Integer(), nullable=False),
    sa.Column('team_season_id', sa.Integer(), nullable=False),
    sa.Column('role', role_type, nullable=False),
    sa.Column('games_played', sa.SmallInteger(), server_default='0', nullable=False),
    sa.Column('kda', sa.Numeric(precision=5, scale=2, asdecimal=False), nullable=False),
    sa.Column('cs_per_min', sa.Numeric(precision=4, scale=2, asdecimal=False), nullable=False),
    sa.Column('gold_share', sa.Numeric(precision=5, scale=4, asdecimal=False), nullable=False),
    sa.Column('kill_participation', sa.Numeric(precision=5, scale=4, asdecimal=False), nullable=False),
    sa.Column('damage_share', sa.Numeric(precision=5, scale=4, asdecimal=False), nullable=False),
    sa.Column('vision_score_per_min', sa.Numeric(precision=4, scale=2, asdecimal=False), nullable=False),
    sa.Column('consistency_score', sa.Numeric(precision=5, scale=2, asdecimal=False), nullable=False),
    sa.Column('source', data_source, server_default='LEAGUEPEDIA', nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['player_id'], ['players.id'], name=op.f('fk_player_seasons_player_id_players')),
    sa.ForeignKeyConstraint(['team_season_id'], ['team_seasons.id'], name=op.f('fk_player_seasons_team_season_id_team_seasons')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_player_seasons')),
    sa.UniqueConstraint('player_id', 'team_season_id', name=op.f('uq_player_seasons_player_id'))
    )
    op.create_index('idx_player_seasons_player', 'player_seasons', ['player_id'], unique=False)
    op.create_index('idx_player_seasons_team_season', 'player_seasons', ['team_season_id'], unique=False)
    op.create_table('games',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('match_id', sa.Integer(), nullable=False),
    sa.Column('game_number', sa.SmallInteger(), nullable=False),
    sa.Column('patch', sa.String(length=16), nullable=False),
    sa.Column('duration_seconds', sa.Integer(), nullable=True),
    sa.Column('blue_side_team_season_id', sa.Integer(), nullable=False),
    sa.Column('winner_team_season_id', sa.Integer(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['blue_side_team_season_id'], ['team_seasons.id'], name=op.f('fk_games_blue_side_team_season_id_team_seasons')),
    sa.ForeignKeyConstraint(['match_id'], ['matches.id'], name=op.f('fk_games_match_id_matches')),
    sa.ForeignKeyConstraint(['winner_team_season_id'], ['team_seasons.id'], name=op.f('fk_games_winner_team_season_id_team_seasons')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_games')),
    sa.UniqueConstraint('match_id', 'game_number', name=op.f('uq_games_match_id'))
    )
    op.create_index('idx_games_match', 'games', ['match_id'], unique=False)
    op.create_table('player_champion_pool_pro',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('player_season_id', sa.Integer(), nullable=False),
    sa.Column('champion_id', sa.Integer(), nullable=False),
    sa.Column('games', sa.SmallInteger(), server_default='0', nullable=False),
    sa.Column('wins', sa.SmallInteger(), server_default='0', nullable=False),
    sa.Column('patch_range', sa.String(length=32), nullable=True),
    sa.ForeignKeyConstraint(['champion_id'], ['champions.id'], name=op.f('fk_player_champion_pool_pro_champion_id_champions')),
    sa.ForeignKeyConstraint(['player_season_id'], ['player_seasons.id'], name=op.f('fk_player_champion_pool_pro_player_season_id_player_seasons')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_player_champion_pool_pro')),
    sa.UniqueConstraint('player_season_id', 'champion_id', name=op.f('uq_player_champion_pool_pro_player_season_id'))
    )
    op.create_index('idx_champion_pool_pro_player_season', 'player_champion_pool_pro', ['player_season_id'], unique=False)
    op.create_table('game_objectives',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('game_id', sa.Integer(), nullable=False),
    sa.Column('objective_type', objective_type, nullable=False),
    sa.Column('team_season_id', sa.Integer(), nullable=False),
    sa.Column('game_time_seconds', sa.Integer(), nullable=False),
    sa.Column('side_at_time', side_type, nullable=False),
    sa.ForeignKeyConstraint(['game_id'], ['games.id'], name=op.f('fk_game_objectives_game_id_games')),
    sa.ForeignKeyConstraint(['team_season_id'], ['team_seasons.id'], name=op.f('fk_game_objectives_team_season_id_team_seasons')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_game_objectives'))
    )
    op.create_index('idx_game_objectives_team_season', 'game_objectives', ['team_season_id'], unique=False)
    op.create_table('game_player_stats',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('game_id', sa.Integer(), nullable=False),
    sa.Column('player_id', sa.Integer(), nullable=False),
    sa.Column('champion_id', sa.Integer(), nullable=False),
    sa.Column('role', role_type, nullable=False),
    sa.Column('side', side_type, nullable=False),
    sa.Column('kills', sa.SmallInteger(), server_default='0', nullable=False),
    sa.Column('deaths', sa.SmallInteger(), server_default='0', nullable=False),
    sa.Column('assists', sa.SmallInteger(), server_default='0', nullable=False),
    sa.Column('cs', sa.SmallInteger(), server_default='0', nullable=False),
    sa.Column('gold', sa.Integer(), server_default='0', nullable=False),
    sa.Column('damage_dealt', sa.Integer(), server_default='0', nullable=False),
    sa.Column('vision_score', sa.SmallInteger(), server_default='0', nullable=False),
    sa.ForeignKeyConstraint(['champion_id'], ['champions.id'], name=op.f('fk_game_player_stats_champion_id_champions')),
    sa.ForeignKeyConstraint(['game_id'], ['games.id'], name=op.f('fk_game_player_stats_game_id_games')),
    sa.ForeignKeyConstraint(['player_id'], ['players.id'], name=op.f('fk_game_player_stats_player_id_players')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_game_player_stats')),
    sa.UniqueConstraint('game_id', 'player_id', name=op.f('uq_game_player_stats_game_id'))
    )
    op.create_index('idx_game_player_stats_player', 'game_player_stats', ['player_id'], unique=False)
    op.create_table('game_player_timeline_snapshots',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('game_id', sa.Integer(), nullable=False),
    sa.Column('player_id', sa.Integer(), nullable=False),
    sa.Column('minute_mark', sa.SmallInteger(), nullable=False),
    sa.Column('gold', sa.Integer(), nullable=False),
    sa.Column('xp', sa.Integer(), nullable=False),
    sa.Column('cs', sa.SmallInteger(), nullable=False),
    sa.ForeignKeyConstraint(['game_id'], ['games.id'], name=op.f('fk_game_player_timeline_snapshots_game_id_games')),
    sa.ForeignKeyConstraint(['player_id'], ['players.id'], name=op.f('fk_game_player_timeline_snapshots_player_id_players')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_game_player_timeline_snapshots')),
    sa.UniqueConstraint('game_id', 'player_id', 'minute_mark', name=op.f('uq_game_player_timeline_snapshots_game_id'))
    )
    op.create_index('idx_timeline_snapshots_game_player', 'game_player_timeline_snapshots', ['game_id', 'player_id'], unique=False)
    # ### end Alembic commands ###


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('idx_timeline_snapshots_game_player', table_name='game_player_timeline_snapshots')
    op.drop_table('game_player_timeline_snapshots')
    op.drop_index('idx_game_player_stats_player', table_name='game_player_stats')
    op.drop_table('game_player_stats')
    op.drop_index('idx_game_objectives_team_season', table_name='game_objectives')
    op.drop_table('game_objectives')
    op.drop_index('idx_champion_pool_pro_player_season', table_name='player_champion_pool_pro')
    op.drop_table('player_champion_pool_pro')
    op.drop_index('idx_games_match', table_name='games')
    op.drop_table('games')
    op.drop_index('idx_player_seasons_team_season', table_name='player_seasons')
    op.drop_index('idx_player_seasons_player', table_name='player_seasons')
    op.drop_table('player_seasons')
    op.drop_table('player_champion_pool_soloq')
    op.drop_index('idx_matches_season', table_name='matches')
    op.drop_table('matches')
    op.drop_index('idx_team_seasons_season', table_name='team_seasons')
    op.drop_table('team_seasons')
    op.drop_index('idx_soloq_snapshots_player_date', table_name='player_soloq_snapshots', postgresql_ops={'snapshot_date': 'DESC'})
    op.drop_table('player_soloq_snapshots')
    op.drop_table('seasons')
    op.drop_table('teams')
    op.drop_index('idx_players_home_region', table_name='players')
    op.drop_table('players')
    op.drop_table('leagues')
    op.drop_table('regions')
    op.drop_table('champions')

    bind = op.get_bind()
    for enum in reversed(ALL_ENUMS):
        enum.drop(bind, checkfirst=True)
