"""Portas do bounded context 'rating' — sem import de SQLAlchemy."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol, runtime_checkable

from src.rating.domain.entities import TeamSeasonOverall


@dataclass(frozen=True)
class TeamSeasonRef:
    season_id: int
    region_id: int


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
