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
    # 5 dicts, um por posição: {"team_id": int, "splits_together": int,
    #   "country": str | None, "home_region_id": int | None,
    #   "role": str, "handle": str, "team": str, "year": int}


LINEUP_KEYS = ("role", "handle", "team", "year")


def lineup(roster: list[dict]) -> list[dict]:
    """O que a tela mostra de cada titular, na ordem Topo, Selva, Meio, Atirador, Suporte."""
    order = [r.value for r in Role]
    return sorted(
        ({k: p[k] for k in LINEUP_KEYS} for p in roster), key=lambda p: order.index(p["role"])
    )


@runtime_checkable
class SimulatedMatchWriter(Protocol):
    def persist(
        self, sim: SimulatedMatch, *, stage: str | None = None, round: int | None = None
    ) -> int: ...   # -> match_id; não commita
