"""Model do bounded context 'rating' — cache do overall por team_season.

TeamSeasonOverall NÃO é fonte de verdade: é sempre recomputável a partir de
player_seasons via RatingService. Existe só para servir reads sem refazer as
queries de cohort (ver docs/superpowers/specs/2026-09-02-pipeline-rating-design.md).
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from src.shared_kernel.database import Base


class TeamSeasonOverall(Base):
    __tablename__ = "team_season_overall"

    team_season_id: Mapped[int] = mapped_column(
        ForeignKey("team_seasons.id"), primary_key=True
    )
    geral: Mapped[float] = mapped_column(Numeric(6, 2, asdecimal=False))
    role_overalls: Mapped[dict] = mapped_column(JSONB)
    source_watermark: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    computed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class PlayerSeasonOverall(Base):
    """Cache do overall de uma carta (player_season). Derivado, nunca fonte de
    verdade: sempre recomputável de player_seasons via CardRatingService."""

    __tablename__ = "player_season_overall"

    player_season_id: Mapped[int] = mapped_column(
        ForeignKey("player_seasons.id", ondelete="CASCADE"), primary_key=True
    )
    overall: Mapped[float] = mapped_column(Numeric(4, 1, asdecimal=False))
    cohort_size: Mapped[int] = mapped_column(Integer)
    source_watermark: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    computed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class RatingV2ConfigModel(Base):
    __tablename__ = "rating_v2_configs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    anchor_ovr: Mapped[float] = mapped_column(Numeric(5, 2, asdecimal=False), default=70.0)
    spread_scale: Mapped[float] = mapped_column(Numeric(5, 2, asdecimal=False), default=60.0)
    lck_multiplier: Mapped[float] = mapped_column(Numeric(4, 2, asdecimal=False), default=1.05)
    lpl_multiplier: Mapped[float] = mapped_column(Numeric(4, 2, asdecimal=False), default=0.98)
    lec_multiplier: Mapped[float] = mapped_column(Numeric(4, 2, asdecimal=False), default=1.00)
    lcs_multiplier: Mapped[float] = mapped_column(Numeric(4, 2, asdecimal=False), default=1.00)
    cblol_multiplier: Mapped[float] = mapped_column(Numeric(4, 2, asdecimal=False), default=1.00)
    max_accolade_bonus: Mapped[float] = mapped_column(Numeric(4, 2, asdecimal=False), default=2.5)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

