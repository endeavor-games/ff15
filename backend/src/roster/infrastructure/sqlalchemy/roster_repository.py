"""Implementação SQLAlchemy de RosterRepository."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.performance.domain.entities import PlayerSeasonProfile
from src.roster.domain.entities import Player, TeamSeason


class SqlAlchemyRosterRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def team_seasons_for_season(self, season_id: int) -> list[TeamSeason]:
        stmt = (
            select(TeamSeason)
            .where(TeamSeason.season_id == season_id)
            .order_by(TeamSeason.id)
        )
        return list(self._session.scalars(stmt))

    def players_for_team_season(self, team_season_id: int) -> list[Player]:
        stmt = (
            select(Player)
            .join(PlayerSeasonProfile, PlayerSeasonProfile.player_id == Player.id)
            .where(PlayerSeasonProfile.team_season_id == team_season_id)
            .order_by(Player.id)
        )
        return list(self._session.scalars(stmt))
