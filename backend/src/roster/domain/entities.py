"""Entidades do bounded context 'roster' — estrutura competitiva.

As classes aqui são simultaneamente entidades de domínio e models
SQLAlchemy. Schema original comentado em docs/reference/ff15_schema_v1.sql.
"""
from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    Date,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    SmallInteger,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.shared_kernel.database import Base
from src.shared_kernel.sql_types import role_enum
from src.shared_kernel.value_objects import Role


class Region(Base):
    __tablename__ = "regions"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(64))
    code: Mapped[str] = mapped_column(String(8), unique=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class League(Base):
    __tablename__ = "leagues"
    __table_args__ = (UniqueConstraint("region_id", "name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    region_id: Mapped[int] = mapped_column(ForeignKey("regions.id"))
    name: Mapped[str] = mapped_column(String(64))
    tier: Mapped[int] = mapped_column(SmallInteger, server_default="1")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    region: Mapped[Region] = relationship()


class Season(Base):
    __tablename__ = "seasons"
    __table_args__ = (UniqueConstraint("league_id", "year", "split_name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    league_id: Mapped[int] = mapped_column(ForeignKey("leagues.id"))
    year: Mapped[int] = mapped_column(SmallInteger)
    split_name: Mapped[str] = mapped_column(String(32))
    patch_start: Mapped[str] = mapped_column(String(16))
    patch_end: Mapped[str] = mapped_column(String(16))
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    league: Mapped[League] = relationship()


class Team(Base):
    __tablename__ = "teams"
    __table_args__ = (UniqueConstraint("short_code", "region_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(128))
    short_code: Mapped[str] = mapped_column(String(16))
    region_id: Mapped[int] = mapped_column(ForeignKey("regions.id"))
    founded_year: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    region: Mapped[Region] = relationship()


class TeamSeason(Base):
    """Âncora do roster — participação de um time numa season específica."""

    __tablename__ = "team_seasons"
    __table_args__ = (
        UniqueConstraint("team_id", "season_id"),
        Index("idx_team_seasons_season", "season_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"))
    season_id: Mapped[int] = mapped_column(ForeignKey("seasons.id"))
    final_standing: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    team: Mapped[Team] = relationship()
    season: Mapped[Season] = relationship()


class Player(Base):
    __tablename__ = "players"
    __table_args__ = (
        UniqueConstraint("handle"),
        Index("idx_players_home_region", "home_region_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    handle: Mapped[str] = mapped_column(String(64))
    real_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    country: Mapped[str | None] = mapped_column(String(64), nullable=True)
    home_region_id: Mapped[int | None] = mapped_column(
        ForeignKey("regions.id"), nullable=True
    )
    birth_year: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    primary_role: Mapped[Role | None] = mapped_column(role_enum, nullable=True)
    debut_year: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class Award(Base):
    """Catálogo parametrizado de prêmios (MVP, All-Pro, Rookie)."""

    __tablename__ = "awards"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True)
    name: Mapped[str] = mapped_column(String(64))
    default_weight: Mapped[float] = mapped_column(
        Numeric(4, 2, asdecimal=False), server_default="1.0"
    )
    description: Mapped[str | None] = mapped_column(String(256), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class PlayerAward(Base):
    """Premiação individual conquistada por um pro-player numa season."""

    __tablename__ = "player_awards"
    __table_args__ = (
        UniqueConstraint("player_id", "season_id", "award_id", name="uq_player_season_award"),
        Index("idx_player_awards_player", "player_id"),
        Index("idx_player_awards_season", "season_id"),
        Index("idx_player_awards_award", "award_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="CASCADE"))
    season_id: Mapped[int] = mapped_column(ForeignKey("seasons.id", ondelete="CASCADE"))
    award_id: Mapped[int] = mapped_column(ForeignKey("awards.id", ondelete="RESTRICT"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    player: Mapped[Player] = relationship()
    season: Mapped[Season] = relationship()
    award: Mapped[Award] = relationship()
