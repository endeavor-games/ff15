"""Adapter de TeamStrengthSource sobre o RatingService do contexto 'rating'."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.performance.infrastructure.sqlalchemy.player_season_repository import (
    SqlAlchemyPlayerSeasonRepository,
)
from src.rating.application.rating_service import RatingService, TeamSeasonNotFound
from src.rating.infrastructure.sqlalchemy.card_overall_cache_repo import (
    SqlAlchemyCardOverallCacheRepo,
)
from src.rating.infrastructure.sqlalchemy.overall_cache_repo import (
    SqlAlchemyOverallCacheRepo,
)
from src.rating.infrastructure.sqlalchemy.rating_repo import SqlAlchemyRatingConfigRepo
from src.rating.infrastructure.sqlalchemy.team_season_directory import (
    SqlAlchemyTeamSeasonDirectory,
)
from src.roster.domain.entities import Team, TeamSeason
from src.shared_kernel.value_objects import Role


class SqlAlchemyTeamStrengthSource:
    def __init__(self, session: Session) -> None:
        self._session = session

    def _rating(self) -> RatingService:
        return RatingService(
            SqlAlchemyPlayerSeasonRepository(self._session),
            SqlAlchemyTeamSeasonDirectory(self._session),
            SqlAlchemyOverallCacheRepo(self._session),
            card_cache=SqlAlchemyCardOverallCacheRepo(self._session),
            version=2,
            rating_config=SqlAlchemyRatingConfigRepo(self._session).get_config(),
        )

    def role_overalls(self, team_season_id: int) -> dict[Role, float]:
        rated = self._rating().get(team_season_id)  # read-through; propaga as exceções de rating
        return {role: o.value for role, o in rated.overall.role_overalls.items()}

    def label(self, team_season_id: int) -> str:
        short_code = self._session.scalar(
            select(Team.short_code)
            .join(TeamSeason, TeamSeason.team_id == Team.id)
            .where(TeamSeason.id == team_season_id)
        )
        if short_code is None:
            raise TeamSeasonNotFound(team_season_id)
        return short_code

    def season_id(self, team_season_id: int) -> int | None:
        return self._session.scalar(
            select(TeamSeason.season_id).where(TeamSeason.id == team_season_id)
        )
