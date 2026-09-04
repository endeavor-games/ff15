"""Implementação SQLAlchemy de CardDirectory."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.performance.domain.entities import PlayerSeasonProfile
from src.rating.application.ports import CardRef
from src.roster.domain.entities import Team, TeamSeason


class SqlAlchemyCardDirectory:
    def __init__(self, session: Session) -> None:
        self._session = session

    def _base(self):
        return (
            select(
                PlayerSeasonProfile.id,
                PlayerSeasonProfile.role,
                TeamSeason.season_id,
                Team.region_id,
            )
            .join(TeamSeason, TeamSeason.id == PlayerSeasonProfile.team_season_id)
            .join(Team, Team.id == TeamSeason.team_id)
        )

    def resolve(self, player_season_id: int) -> CardRef | None:
        row = self._session.execute(
            self._base().where(PlayerSeasonProfile.id == player_season_id)
        ).first()
        if row is None:
            return None
        return CardRef(role=row[1], season_id=row[2], region_id=row[3])

    def card_refs(self, season_id: int | None) -> list[tuple[int, CardRef]]:
        stmt = self._base().order_by(PlayerSeasonProfile.id)
        if season_id is not None:
            stmt = stmt.where(TeamSeason.season_id == season_id)
        return [
            (row[0], CardRef(role=row[1], season_id=row[2], region_id=row[3]))
            for row in self._session.execute(stmt)
        ]

    def source_watermark(self, season_id: int) -> datetime | None:
        return self._session.scalar(
            select(func.max(PlayerSeasonProfile.created_at))
            .join(TeamSeason, TeamSeason.id == PlayerSeasonProfile.team_season_id)
            .where(TeamSeason.season_id == season_id)
        )
