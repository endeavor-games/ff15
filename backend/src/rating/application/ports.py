"""Portas do bounded context 'rating' — sem import de SQLAlchemy."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol, runtime_checkable

from src.rating.domain.entities import TeamSeasonOverall
from src.rating.domain.value_objects import AccoladeType
from src.shared_kernel.value_objects import Role


@dataclass(frozen=True)
class TeamSeasonRef:
    season_id: int
    region_id: int
    region_code: str = "DEFAULT"


@runtime_checkable
class TeamSeasonDirectory(Protocol):
    def resolve(self, team_season_id: int) -> TeamSeasonRef | None: ...
    def team_season_ids(self, season_id: int | None) -> list[int]: ...
    def source_watermark(self, season_id: int) -> datetime | None: ...


@runtime_checkable
class OverallCacheRepo(Protocol):
    def get(self, team_season_id: int) -> TeamSeasonOverall | None: ...
    def upsert(
        self,
        team_season_id: int,
        geral: float,
        role_overalls: dict[str, float],
        source_watermark: datetime,
        computed_at: datetime,
    ) -> None: ...


@dataclass(frozen=True)
class CardRef:
    role: Role
    season_id: int
    region_id: int
    region_code: str = "DEFAULT"


@runtime_checkable
class CardDirectory(Protocol):
    def resolve(self, player_season_id: int) -> CardRef | None: ...
    def card_refs(self, season_id: int | None) -> list[tuple[int, CardRef]]: ...
    def source_watermark(self, season_id: int) -> datetime | None: ...
    def accolades_for_cards(
        self, player_season_ids: list[int]
    ) -> dict[int, list[AccoladeType]]: ...


@runtime_checkable
class CardOverallCacheRepo(Protocol):
    def get(self, player_season_id: int): ...  # -> PlayerSeasonOverall | None
    def upsert(
        self,
        player_season_id: int,
        overall: float,
        cohort_size: int,
        source_watermark: datetime,
        computed_at: datetime,
    ) -> None: ...
