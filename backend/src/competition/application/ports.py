"""Portas do bounded context 'competition' — sem import de SQLAlchemy."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol, runtime_checkable


@dataclass(frozen=True)
class LeagueRunView:
    season_id: int
    seed: int
    champion_team_season_id: int
    final_standings: dict[int, int]
    created_at: datetime


@dataclass(frozen=True)
class PersistedSeries:
    match_id: int
    stage: str
    round: int
    team_a_id: int
    team_b_id: int
    winner_id: int
    games_a: int
    games_b: int


@runtime_checkable
class LeagueRepository(Protocol):
    def run_exists(self, season_id: int) -> bool: ...
    def team_seasons_ranked(self, season_id: int) -> list[int]: ...
    def record_run(
        self,
        season_id: int,
        seed: int,
        champion_team_season_id: int,
        final_standings: dict[int, int],
    ) -> None: ...
    def wipe_league(self, season_id: int) -> None: ...
    def load_run(self, season_id: int) -> LeagueRunView | None: ...
    def load_league_series(self, season_id: int) -> list[PersistedSeries]: ...
