"""Portas do bounded context 'simulation' — sem import de SQLAlchemy."""
from __future__ import annotations

from typing import Protocol, runtime_checkable

from src.shared_kernel.value_objects import Role
from src.simulation.domain.entities import SimulatedMatch


@runtime_checkable
class TeamStrengthSource(Protocol):
    def role_overalls(self, team_season_id: int) -> dict[Role, float]: ...
    def label(self, team_season_id: int) -> str: ...
    def season_id(self, team_season_id: int) -> int | None: ...


@runtime_checkable
class ChemistryRosterSource(Protocol):
    def roster(self, team_season_id: int) -> list[dict]: ...
    # 5 dicts: {"team_id": int, "splits_together": int,
    #           "country": str | None, "home_region_id": int | None}


@runtime_checkable
class SimulatedMatchWriter(Protocol):
    def persist(
        self, sim: SimulatedMatch, *, stage: str | None = None, round: int | None = None
    ) -> int: ...   # -> match_id; não commita
