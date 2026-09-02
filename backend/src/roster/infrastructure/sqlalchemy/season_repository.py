"""Implementação SQLAlchemy de SeasonRepository."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.roster.domain.entities import Season


class SqlAlchemySeasonRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_all(self) -> list[Season]:
        return list(self._session.scalars(select(Season).order_by(Season.id)))

    def get(self, season_id: int) -> Season | None:
        return self._session.get(Season, season_id)
