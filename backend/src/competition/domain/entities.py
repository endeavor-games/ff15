"""Entidades do bounded context 'competition' — séries, jogos e eventos.

`matches` é a série (Bo1/Bo3/Bo5); cada `game` carrega seu próprio patch/lado.
Timeline e objetivos suportam o carry-over de estado (fatores v2).
Schema em docs/reference/ff15_schema_v1.sql.
"""
from __future__ import annotations

from datetime import date, datetime
from enum import Enum

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from src.shared_kernel.database import Base
from src.shared_kernel.sql_types import match_format_enum, role_enum, side_enum
from src.shared_kernel.value_objects import MatchFormat, Role, Side


class ObjectiveType(str, Enum):
    """Espelha o ENUM objective_type do schema."""
    DRAGON = "DRAGON"
    HERALD = "HERALD"
    VOID_GRUB = "VOID_GRUB"
    BARON = "BARON"
    TOWER = "TOWER"


objective_type_enum = SAEnum(ObjectiveType, name="objective_type", metadata=Base.metadata)


class MatchStage(str, Enum):
    """Fase da partida numa liga. NULL = exhibition (POST /simulation/matches)."""
    GROUP = "GROUP"
    PLAYOFF = "PLAYOFF"


match_stage_enum = SAEnum(MatchStage, name="match_stage", metadata=Base.metadata)


class Match(Base):
    __tablename__ = "matches"
    __table_args__ = (
        CheckConstraint(
            "team_season_home_id <> team_season_away_id", name="teams_differ"
        ),
        Index("idx_matches_season", "season_id"),
        Index(
            "idx_matches_league", "season_id", "stage", "round",
            postgresql_where=text("stage IS NOT NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    season_id: Mapped[int | None] = mapped_column(
        ForeignKey("seasons.id"), nullable=True
    )
    team_season_home_id: Mapped[int] = mapped_column(ForeignKey("team_seasons.id"))
    team_season_away_id: Mapped[int] = mapped_column(ForeignKey("team_seasons.id"))
    match_date: Mapped[date] = mapped_column(Date)
    format: Mapped[MatchFormat] = mapped_column(
        match_format_enum, server_default=MatchFormat.BO3.value
    )
    winner_team_season_id: Mapped[int | None] = mapped_column(
        ForeignKey("team_seasons.id"), nullable=True
    )
    is_simulated: Mapped[bool] = mapped_column(Boolean, server_default="false")
    narrative_log: Mapped[list] = mapped_column(
        JSONB, server_default=text("'[]'::jsonb")
    )
    stage: Mapped[MatchStage | None] = mapped_column(match_stage_enum, nullable=True)
    round: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class Game(Base):
    __tablename__ = "games"
    __table_args__ = (
        UniqueConstraint("match_id", "game_number"),
        Index("idx_games_match", "match_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    match_id: Mapped[int] = mapped_column(ForeignKey("matches.id"))
    game_number: Mapped[int] = mapped_column(SmallInteger)
    patch: Mapped[str] = mapped_column(String(16))
    duration_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    blue_side_team_season_id: Mapped[int] = mapped_column(ForeignKey("team_seasons.id"))
    winner_team_season_id: Mapped[int | None] = mapped_column(
        ForeignKey("team_seasons.id"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class GamePlayerStats(Base):
    __tablename__ = "game_player_stats"
    __table_args__ = (
        UniqueConstraint("game_id", "player_id"),
        Index("idx_game_player_stats_player", "player_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    game_id: Mapped[int] = mapped_column(ForeignKey("games.id"))
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"))
    champion_id: Mapped[int] = mapped_column(ForeignKey("champions.id"))
    role: Mapped[Role] = mapped_column(role_enum)
    side: Mapped[Side] = mapped_column(side_enum)
    kills: Mapped[int] = mapped_column(SmallInteger, server_default="0")
    deaths: Mapped[int] = mapped_column(SmallInteger, server_default="0")
    assists: Mapped[int] = mapped_column(SmallInteger, server_default="0")
    cs: Mapped[int] = mapped_column(SmallInteger, server_default="0")
    gold: Mapped[int] = mapped_column(Integer, server_default="0")
    damage_dealt: Mapped[int] = mapped_column(Integer, server_default="0")
    vision_score: Mapped[int] = mapped_column(SmallInteger, server_default="0")


class GamePlayerTimelineSnapshot(Base):
    __tablename__ = "game_player_timeline_snapshots"
    __table_args__ = (
        UniqueConstraint("game_id", "player_id", "minute_mark"),
        Index("idx_timeline_snapshots_game_player", "game_id", "player_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    game_id: Mapped[int] = mapped_column(ForeignKey("games.id"))
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"))
    minute_mark: Mapped[int] = mapped_column(SmallInteger)
    gold: Mapped[int] = mapped_column(Integer)
    xp: Mapped[int] = mapped_column(Integer)
    cs: Mapped[int] = mapped_column(SmallInteger)


class GameObjective(Base):
    __tablename__ = "game_objectives"
    __table_args__ = (
        Index("idx_game_objectives_team_season", "team_season_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    game_id: Mapped[int] = mapped_column(ForeignKey("games.id"))
    objective_type: Mapped[ObjectiveType] = mapped_column(objective_type_enum)
    team_season_id: Mapped[int] = mapped_column(ForeignKey("team_seasons.id"))
    game_time_seconds: Mapped[int] = mapped_column(Integer)
    side_at_time: Mapped[Side] = mapped_column(side_enum)


class LeagueRun(Base):
    """Um run de simulação de liga por season (UNIQUE season_id). Guarda o root
    seed para reproduzir tie-breakers na leitura dos standings."""

    __tablename__ = "league_runs"
    __table_args__ = (
        UniqueConstraint("season_id", name="uq_league_runs_season_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    season_id: Mapped[int] = mapped_column(ForeignKey("seasons.id"))
    seed: Mapped[int] = mapped_column(BigInteger)
    champion_team_season_id: Mapped[int] = mapped_column(
        ForeignKey("team_seasons.id")
    )
    # Colocação SIMULADA {str(team_season_id): posição}. Nunca vai pra
    # team_seasons.final_standing, que guarda a colocação REAL (ETL E3b).
    final_standings: Mapped[dict[str, int]] = mapped_column(
        JSONB, server_default=text("'{}'::jsonb")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
