"""Portas do bounded context 'performance'."""
from __future__ import annotations

from typing import Protocol, runtime_checkable

from src.performance.domain.entities import PlayerSeasonProfile
from src.shared_kernel.value_objects import Role


@runtime_checkable
class PlayerSeasonRepository(Protocol):
    def list_for_cohort(
        self, role: Role, season_id: int, region_id: int
    ) -> list[PlayerSeasonProfile]: ...

    def list_for_team_season(
        self, team_season_id: int
    ) -> list[PlayerSeasonProfile]: ...
