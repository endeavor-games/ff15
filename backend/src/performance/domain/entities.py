"""Entidades do bounded context 'performance' — estatísticas e champion pool.

Perfil PRO (`PlayerSeasonProfile`) e perfil SOLO QUEUE (`SoloQSnapshot`) são
sinais distintos do mesmo jogador. Schema em docs/reference/ff15_schema_v1.sql.
"""
from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from src.shared_kernel.database import Base
from src.shared_kernel.sql_types import champion_class_enum, data_source_enum, role_enum
from src.shared_kernel.value_objects import ChampionClass, DataSource, Role


class Champion(Base):
    __tablename__ = "champions"
    __table_args__ = (UniqueConstraint("name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(64))
    primary_class: Mapped[ChampionClass] = mapped_column(champion_class_enum)
    release_year: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class PlayerSeasonProfile(Base):
    """Perfil PRO — uma linha por jogador por passagem num time numa season."""

    __tablename__ = "player_seasons"
    __table_args__ = (
        UniqueConstraint("player_id", "team_season_id"),
        Index("idx_player_seasons_team_season", "team_season_id"),
        Index("idx_player_seasons_player", "player_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"))
    team_season_id: Mapped[int] = mapped_column(ForeignKey("team_seasons.id"))
    role: Mapped[Role] = mapped_column(role_enum)
    games_played: Mapped[int] = mapped_column(SmallInteger, server_default="0")
    kda: Mapped[float] = mapped_column(Numeric(5, 2, asdecimal=False))
    cs_per_min: Mapped[float] = mapped_column(Numeric(4, 2, asdecimal=False))
    gold_share: Mapped[float] = mapped_column(Numeric(5, 4, asdecimal=False))
    kill_participation: Mapped[float] = mapped_column(Numeric(5, 4, asdecimal=False))
    damage_share: Mapped[float] = mapped_column(Numeric(5, 4, asdecimal=False))
    vision_score_per_min: Mapped[float] = mapped_column(Numeric(4, 2, asdecimal=False))
    consistency_score: Mapped[float] = mapped_column(Numeric(5, 2, asdecimal=False))
    source: Mapped[DataSource] = mapped_column(
        data_source_enum, server_default=DataSource.LEAGUEPEDIA.value
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    def as_metrics_dict(self) -> dict[str, float]:
        """Formato esperado por OverallCalculator.compute()."""
        return {
            "kda": self.kda,
            "cs_per_min": self.cs_per_min,
            "gold_share": self.gold_share,
            "kill_participation": self.kill_participation,
            "damage_share": self.damage_share,
            "vision_score_per_min": self.vision_score_per_min,
            "consistency_score": self.consistency_score,
        }


class SoloQSnapshot(Base):
    """Perfil SOLO QUEUE — snapshot datado, granularidade distinta do pro."""

    __tablename__ = "player_soloq_snapshots"
    __table_args__ = (
        # Índice (player_id, snapshot_date DESC). Mantido como expressão
        # (text) de propósito: a forma column + postgresql_ops={"snapshot_date":
        # "DESC"} gera DDL idêntica, mas `alembic check` (autogenerate) 1.19.1
        # descarta o qualificador DESC do lado do model ao comparar índices de
        # coluna, produzindo um falso positivo permanente contra o índice DESC
        # já materializado no banco. Índices baseados em expressão são pulados
        # pelo autogenerate, então esta forma mantém o `alembic check` limpo.
        Index(
            "idx_soloq_snapshots_player_date",
            text("player_id"),
            text("snapshot_date DESC"),
        ),
        # E2: upsert idempotente por dia — rodar a ETL 2x no mesmo dia
        # atualiza a mesma linha em vez de duplicar.
        UniqueConstraint(
            "player_id", "snapshot_date", name="uq_soloq_snapshots_player_date"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"))
    season_id: Mapped[int | None] = mapped_column(ForeignKey("seasons.id"), nullable=True)
    snapshot_date: Mapped[date] = mapped_column(Date)
    server_region: Mapped[str] = mapped_column(String(8))
    rank_tier: Mapped[str | None] = mapped_column(String(32), nullable=True)
    lp: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source: Mapped[DataSource] = mapped_column(
        data_source_enum, server_default=DataSource.RIOT_API.value
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class PlayerChampionPoolPro(Base):
    __tablename__ = "player_champion_pool_pro"
    __table_args__ = (
        UniqueConstraint("player_season_id", "champion_id"),
        Index("idx_champion_pool_pro_player_season", "player_season_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    player_season_id: Mapped[int] = mapped_column(ForeignKey("player_seasons.id"))
    champion_id: Mapped[int] = mapped_column(ForeignKey("champions.id"))
    games: Mapped[int] = mapped_column(SmallInteger, server_default="0")
    wins: Mapped[int] = mapped_column(SmallInteger, server_default="0")
    patch_range: Mapped[str | None] = mapped_column(String(32), nullable=True)

    @property
    def winrate(self) -> float:
        return self.wins / self.games if self.games else 0.0


class PlayerChampionPoolSoloq(Base):
    __tablename__ = "player_champion_pool_soloq"
    __table_args__ = (UniqueConstraint("player_soloq_snapshot_id", "champion_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    player_soloq_snapshot_id: Mapped[int] = mapped_column(
        ForeignKey("player_soloq_snapshots.id")
    )
    champion_id: Mapped[int] = mapped_column(ForeignKey("champions.id"))
    games: Mapped[int] = mapped_column(SmallInteger, server_default="0")
    wins: Mapped[int] = mapped_column(SmallInteger, server_default="0")
    mastery_points: Mapped[int | None] = mapped_column(Integer, nullable=True)

    @property
    def winrate(self) -> float:
        return self.wins / self.games if self.games else 0.0
