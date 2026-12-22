"""Portas do bounded context 'manager'."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable

from src.manager.domain.draft import DraftRarityConfig, PoolCard
from src.manager.domain.entities import ManagerRun, ManagerRunTournament
from src.shared_kernel.value_objects import Role

ROLES: tuple[Role, ...] = (Role.TOP, Role.JUNGLE, Role.MID, Role.ADC, Role.SUPPORT)


@dataclass(frozen=True)
class Card:
    player_season_id: int
    handle: str
    role: Role
    overall: float
    cohort_size: int
    team_name: str
    season_year: int
    season_split: str
    region_code: str
    country: str | None = None
    league: str = ""


@runtime_checkable
class CardPoolRepo(Protocol):
    def pool_for_role(self, role: Role, exclude_synthetic: bool = False) -> list[PoolCard]: ...
    def cards_by_ids(self, player_season_ids: list[int]) -> dict[int, Card]: ...
    def get_rarity_config(self, difficulty: str = "normal") -> DraftRarityConfig: ...


@runtime_checkable
class RunRepo(Protocol):
    def active_drafting(self) -> ManagerRun | None: ...
    def create(self, seed: int, difficulty: str = "normal") -> ManagerRun: ...
    def get(self, run_id: int, for_update: bool = False) -> ManagerRun | None: ...
    def list_all(self) -> list[ManagerRun]: ...
    def save(self, run: ManagerRun) -> None: ...


@runtime_checkable
class TournamentRepo(Protocol):
    def get_by_run_id(self, run_id: int) -> ManagerRunTournament | None: ...
    def create(
        self, run_id: int, current_phase: str, current_round: int, state_data: dict
    ) -> ManagerRunTournament: ...
    def save(self, tournament: ManagerRunTournament) -> None: ...
    def sample_opponent_team_seasons(self, count: int = 7, seed: int | None = None) -> list[int]: ...
    def get_player_roster_data(self, player_season_ids: list[int]) -> list[dict]: ...
