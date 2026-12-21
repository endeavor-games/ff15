"""Entidades do bounded context 'manager' — a run, seus 5 slots de draft e o torneio."""
from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    SmallInteger,
    String,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.shared_kernel.database import Base
from src.shared_kernel.sql_types import role_enum
from src.shared_kernel.value_objects import Role


class ManagerRun(Base):
    __tablename__ = "manager_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Id anônimo do navegador; NULL só nas runs anteriores à migration 0019.
    player_id: Mapped[UUID | None] = mapped_column(index=True)
    seed: Mapped[int] = mapped_column(BigInteger)
    status: Mapped[str] = mapped_column(String(32))
    difficulty: Mapped[str] = mapped_column(
        String(32), server_default="normal", default="normal"
    )
    rerolls_remaining: Mapped[int] = mapped_column(SmallInteger)
    # rerolls_remaining (global, INICIAL - atual) no instante em que a rodada
    # corrente começou. rerolls_used_nesta_rodada = (INICIAL - rerolls_remaining)
    # - round_start_reroll_count. Sem isso, um re-roll não sabia distinguir
    # "primeira mão da rodada" de "N-ésimo re-roll da mesma rodada" e podia
    # devolver a carta que acabou de ser recusada.
    round_start_reroll_count: Mapped[int] = mapped_column(
        SmallInteger, server_default="0", default=0
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    slots: Mapped[list[ManagerRunSlot]] = relationship(
        back_populates="run",
        cascade="all, delete-orphan",
        order_by="ManagerRunSlot.role",
    )
    tournament: Mapped[ManagerRunTournament | None] = relationship(
        "ManagerRunTournament",
        back_populates="run",
        uselist=False,
        cascade="all, delete-orphan",
    )


class ManagerRunSlot(Base):
    __tablename__ = "manager_run_slots"

    run_id: Mapped[int] = mapped_column(
        ForeignKey("manager_runs.id", ondelete="CASCADE"), primary_key=True
    )
    role: Mapped[Role] = mapped_column(role_enum, primary_key=True)
    reroll_count: Mapped[int] = mapped_column(SmallInteger, server_default="0")
    picked_player_season_id: Mapped[int | None] = mapped_column(
        ForeignKey("player_seasons.id"), nullable=True
    )

    run: Mapped[ManagerRun] = relationship(back_populates="slots")


class ManagerRunTournament(Base):
    __tablename__ = "manager_run_tournaments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("manager_runs.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    current_phase: Mapped[str] = mapped_column(String(32), nullable=False, default="GROUPS")
    current_round: Mapped[int] = mapped_column(
        SmallInteger, server_default="1", nullable=False, default=1
    )
    state_data: Mapped[dict] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    run: Mapped[ManagerRun] = relationship("ManagerRun", back_populates="tournament")


class DraftRarityConfigModel(Base):
    __tablename__ = "draft_rarity_configs"

    difficulty: Mapped[str] = mapped_column(String(32), primary_key=True)
    weight_horrivel: Mapped[float] = mapped_column(Numeric(6, 2, asdecimal=False))
    weight_ruim: Mapped[float] = mapped_column(Numeric(6, 2, asdecimal=False))
    weight_mediano: Mapped[float] = mapped_column(Numeric(6, 2, asdecimal=False))
    weight_bom: Mapped[float] = mapped_column(Numeric(6, 2, asdecimal=False))
    weight_muito_bom: Mapped[float] = mapped_column(Numeric(6, 2, asdecimal=False))
    weight_lendario: Mapped[float] = mapped_column(Numeric(6, 2, asdecimal=False))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
