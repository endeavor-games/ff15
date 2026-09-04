"""Entidades do bounded context 'manager' — a run e seus 5 slots de draft."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    Integer,
    SmallInteger,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.shared_kernel.database import Base
from src.shared_kernel.sql_types import role_enum
from src.shared_kernel.value_objects import Role


class ManagerRun(Base):
    __tablename__ = "manager_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    seed: Mapped[int] = mapped_column(BigInteger)
    status: Mapped[str] = mapped_column(String(16))
    rerolls_remaining: Mapped[int] = mapped_column(SmallInteger)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    slots: Mapped[list["ManagerRunSlot"]] = relationship(
        back_populates="run",
        cascade="all, delete-orphan",
        order_by="ManagerRunSlot.role",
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
