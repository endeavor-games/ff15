"""Portas (interfaces) do bounded context 'roster'."""
from __future__ import annotations

from typing import Protocol, runtime_checkable

from src.roster.domain.entities import Player, Season, TeamSeason


@runtime_checkable
class SeasonRepository(Protocol):
    def list_all(self) -> list[Season]: ...
    def get(self, season_id: int) -> Season | None: ...


@runtime_checkable
class RosterRepository(Protocol):
    def team_seasons_for_season(self, season_id: int) -> list[TeamSeason]: ...
    def players_for_team_season(self, team_season_id: int) -> list[Player]: ...
