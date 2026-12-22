"""Adapter de ChemistryRosterSource — titulares + splits_together do banco."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.performance.domain.entities import PlayerSeasonProfile
from src.performance.infrastructure.sqlalchemy.player_season_repository import (
    SqlAlchemyPlayerSeasonRepository,
)
from src.rating.domain.services import select_starters
from src.roster.domain.entities import Player, Season, Team, TeamSeason

_SPLIT_RANK = {"Winter": 0, "Spring": 1, "Summer": 2}


def _rank(split_name: str) -> int:
    return _SPLIT_RANK.get(split_name, 1)


class SqlAlchemyChemistryRosterSource:
    def __init__(self, session: Session) -> None:
        self._session = session

    def roster(self, team_season_id: int) -> list[dict]:
        team_id, cur_season_id, team_name, year = self._session.execute(
            select(TeamSeason.team_id, TeamSeason.season_id, Team.name, Season.year)
            .join(Team, Team.id == TeamSeason.team_id)
            .join(Season, Season.id == TeamSeason.season_id)
            .where(TeamSeason.id == team_season_id)
        ).one()

        profiles = SqlAlchemyPlayerSeasonRepository(self._session).list_for_team_season(
            team_season_id
        )
        starters = select_starters(profiles)  # levanta IncompleteRoster
        calendar = self._team_calendar(team_id)

        out: list[dict] = []
        for role, starter in starters.items():
            player = self._session.get(Player, starter.player_id)
            out.append(
                {
                    "role": role.value,
                    "handle": player.handle,
                    "team": team_name,
                    "year": year,
                    "team_id": team_id,
                    "country": player.country,
                    "home_region_id": player.home_region_id,
                    "splits_together": self._splits_together(
                        starter.player_id, team_id, cur_season_id, calendar
                    ),
                }
            )
        return out

    def _team_calendar(self, team_id: int) -> list[int]:
        """season_ids em que o time teve team_season, ordenados cronologicamente."""
        rows = self._session.execute(
            select(Season.id, Season.year, Season.split_name)
            .join(TeamSeason, TeamSeason.season_id == Season.id)
            .where(TeamSeason.team_id == team_id)
        ).all()
        rows.sort(key=lambda r: (r[1], _rank(r[2])))
        return [r[0] for r in rows]

    def _splits_together(
        self, player_id: int, team_id: int, cur_season_id: int, calendar: list[int]
    ) -> int:
        """Comprimento do sufixo contíguo (no calendário do time, terminando na
        season atual) em que o jogador esteve no time — menos 1 (a season atual
        em si não é 'continuidade'), piso 0, cap 3."""
        player_season_ids = set(
            self._session.scalars(
                select(TeamSeason.season_id)
                .join(
                    PlayerSeasonProfile,
                    PlayerSeasonProfile.team_season_id == TeamSeason.id,
                )
                .where(
                    PlayerSeasonProfile.player_id == player_id,
                    TeamSeason.team_id == team_id,
                )
            )
        )
        try:
            idx = calendar.index(cur_season_id)
        except ValueError:
            return 0
        run = 0
        while idx >= 0 and calendar[idx] in player_season_ids:
            run += 1
            idx -= 1
        return min(max(run - 1, 0), 3)
