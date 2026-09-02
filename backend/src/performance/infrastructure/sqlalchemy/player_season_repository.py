"""Implementação SQLAlchemy de PlayerSeasonRepository."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.performance.domain.entities import PlayerSeasonProfile
from src.roster.domain.entities import Team, TeamSeason
from src.shared_kernel.value_objects import Role


class SqlAlchemyPlayerSeasonRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_for_cohort(
        self, role: Role, season_id: int, region_id: int
    ) -> list[PlayerSeasonProfile]:
        stmt = (
            select(PlayerSeasonProfile)
            .join(TeamSeason, TeamSeason.id == PlayerSeasonProfile.team_season_id)
            .join(Team, Team.id == TeamSeason.team_id)
            .where(
                PlayerSeasonProfile.role == role,
                TeamSeason.season_id == season_id,
                Team.region_id == region_id,
            )
            .order_by(PlayerSeasonProfile.id)
        )
        return list(self._session.scalars(stmt))

    def list_for_team_season(
        self, team_season_id: int
    ) -> list[PlayerSeasonProfile]:
        stmt = (
            select(PlayerSeasonProfile)
            .where(PlayerSeasonProfile.team_season_id == team_season_id)
            .order_by(PlayerSeasonProfile.id)
        )
        return list(self._session.scalars(stmt))
