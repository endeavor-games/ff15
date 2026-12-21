"""Implementação SQLAlchemy de RunRepo."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from src.manager.application.ports import ROLES
from src.manager.domain.entities import ManagerRun, ManagerRunSlot

_INITIAL_REROLLS = 3


class SqlAlchemyRunRepo:
    def __init__(self, session: Session) -> None:
        self._session = session

    def active_drafting(self) -> ManagerRun | None:
        return self._session.scalar(
            select(ManagerRun)
            .where(ManagerRun.status == "DRAFTING")
            .order_by(ManagerRun.id.desc())
            .options(selectinload(ManagerRun.slots))
            .limit(1)
        )

    def create(self, seed: int, difficulty: str = "normal") -> ManagerRun:
        run = ManagerRun(
            seed=seed,
            status="DRAFTING",
            difficulty=difficulty,
            rerolls_remaining=_INITIAL_REROLLS,
            round_start_reroll_count=0,
            slots=[ManagerRunSlot(role=role, reroll_count=0) for role in ROLES],
        )
        self._session.add(run)
        self._session.flush()
        return run

    def get(self, run_id: int, for_update: bool = False) -> ManagerRun | None:
        stmt = (
            select(ManagerRun)
            .where(ManagerRun.id == run_id)
            .options(selectinload(ManagerRun.slots))
        )
        if for_update:
            # Serializa cliques simultâneos na mesma run até o commit do router.
            stmt = stmt.with_for_update()
        return self._session.scalar(stmt)

    def list_all(self) -> list[ManagerRun]:
        return list(
            self._session.scalars(
                select(ManagerRun).order_by(
                    ManagerRun.created_at.desc(), ManagerRun.id.desc()
                )
            )
        )

    def save(self, run: ManagerRun) -> None:
        self._session.flush()
