"""Implementação SQLAlchemy de TeamSeasonDirectory."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.performance.domain.entities import PlayerSeasonProfile
from src.rating.application.ports import TeamSeasonRef
from src.roster.domain.entities import Region, Team, TeamSeason


class SqlAlchemyTeamSeasonDirectory:
    def __init__(self, session: Session) -> None:
        self._session = session

    def resolve(self, team_season_id: int) -> TeamSeasonRef | None:
        row = self._session.execute(
            select(TeamSeason.season_id, Team.region_id, Region.code)
            .join(Team, Team.id == TeamSeason.team_id)
            .join(Region, Region.id == Team.region_id)
            .where(TeamSeason.id == team_season_id)
        ).first()
        if row is None:
            return None
        return TeamSeasonRef(season_id=row[0], region_id=row[1], region_code=row[2])

    def team_season_ids(self, season_id: int | None) -> list[int]:
        stmt = select(TeamSeason.id).order_by(TeamSeason.id)
        if season_id is not None:
            stmt = stmt.where(TeamSeason.season_id == season_id)
        return list(self._session.scalars(stmt))

    def source_watermark(self, season_id: int) -> datetime | None:
        return self._session.scalar(
            select(func.max(PlayerSeasonProfile.created_at))
            .join(TeamSeason, TeamSeason.id == PlayerSeasonProfile.team_season_id)
            .where(TeamSeason.season_id == season_id)
        )
