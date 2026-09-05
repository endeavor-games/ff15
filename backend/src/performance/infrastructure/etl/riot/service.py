"""Funções puras de mapeamento (build_snapshot, build_pool) + orquestração
por jogador (RiotSoloQService): identidade -> PUUID (cacheado) -> League-v4
+ Mastery-v4 -> drafts -> loader. As funções puras não importam httpx nem
SQLAlchemy — só dicts e dataclasses."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from enum import Enum
from typing import Protocol

from src.performance.infrastructure.etl.riot.client import RiotApiAuthError
from src.performance.infrastructure.etl.riot.identity import PlayerRiotIdentityRepo

_RANKED_SOLO_QUEUE = "RANKED_SOLO_5x5"


@dataclass(frozen=True)
class SnapshotDraft:
    player_id: int
    snapshot_date: date
    server_region: str
    rank_tier: str | None
    lp: int | None


@dataclass(frozen=True)
class PoolEntryDraft:
    champion_name: str
    mastery_points: int


class SyncStatus(str, Enum):
    SYNCED = "SYNCED"
    SKIPPED_NO_IDENTITY = "SKIPPED_NO_IDENTITY"
    SKIPPED_NOT_FOUND = "SKIPPED_NOT_FOUND"
    SKIPPED_ERROR = "SKIPPED_ERROR"


@dataclass(frozen=True)
class SyncOutcome:
    player_id: int
    status: SyncStatus
    detail: str | None = None


@dataclass
class SyncReport:
    outcomes: list[SyncOutcome] = field(default_factory=list)
    aborted_reason: str | None = None

    def synced_count(self) -> int:
        return sum(1 for o in self.outcomes if o.status == SyncStatus.SYNCED)


class _SoloQLoader(Protocol):
    def upsert(self, snapshot: SnapshotDraft, pool: list[PoolEntryDraft]) -> None: ...


class _PuuidCache(Protocol):
    def get(self, player_id: int) -> str | None: ...
    def put(self, player_id: int, puuid: str) -> None: ...


class _Client(Protocol):
    def get_puuid(self, riot_id: str, platform: str) -> str | None: ...
    def get_league_entries(self, puuid: str, platform: str) -> list[dict]: ...
    def get_champion_mastery(self, puuid: str, platform: str) -> list[dict]: ...


def build_snapshot(
    player_id: int, platform: str, league_entries: list[dict], today: date
) -> SnapshotDraft:
    solo = next(
        (e for e in league_entries if e.get("queueType") == _RANKED_SOLO_QUEUE), None
    )
    if solo is None:
        return SnapshotDraft(player_id, today, platform, rank_tier=None, lp=None)
    return SnapshotDraft(
        player_id,
        today,
        platform,
        rank_tier=f"{solo['tier']} {solo['rank']}",
        lp=solo.get("leaguePoints"),
    )


def build_pool(mastery_entries: list[dict], champion_map: dict[int, str]) -> list[PoolEntryDraft]:
    """Campeões sem entrada no `champion_map` (lançados depois do cache) são
    ignorados — `champions` é tabela de referência compartilhada com o pool PRO,
    não pode receber placeholders."""
    drafts = []
    for entry in mastery_entries:
        name = champion_map.get(entry["championId"])
        if name is None:
            continue
        drafts.append(PoolEntryDraft(champion_name=name, mastery_points=entry["championPoints"]))
    return drafts


class RiotSoloQService:
    def __init__(
        self,
        identity: PlayerRiotIdentityRepo,
        client: _Client,
        champion_map: dict[int, str],
        puuid_cache: _PuuidCache,
        loader: _SoloQLoader,
        today_fn=date.today,
    ) -> None:
        self._identity = identity
        self._client = client
        self._champion_map = champion_map
        self._puuid_cache = puuid_cache
        self._loader = loader
        self._today_fn = today_fn

    def sync_player(self, player_id: int) -> SyncOutcome:
        ident = self._identity.resolve(player_id)
        if ident is None:
            return SyncOutcome(player_id, SyncStatus.SKIPPED_NO_IDENTITY)

        puuid = self._puuid_cache.get(player_id)
        if puuid is None:
            puuid = self._client.get_puuid(ident.riot_id, ident.platform)
            if puuid is None:
                return SyncOutcome(player_id, SyncStatus.SKIPPED_NOT_FOUND, ident.riot_id)
            self._puuid_cache.put(player_id, puuid)

        league_entries = self._client.get_league_entries(puuid, ident.platform)
        mastery_entries = self._client.get_champion_mastery(puuid, ident.platform)

        snapshot = build_snapshot(player_id, ident.platform, league_entries, self._today_fn())
        pool = build_pool(mastery_entries, self._champion_map)
        self._loader.upsert(snapshot, pool)
        skipped = len(mastery_entries) - len(pool)
        detail = f"{skipped} champ(s) fora do mapa" if skipped > 0 else None
        return SyncOutcome(player_id, SyncStatus.SYNCED, detail)

    def sync_many(self, player_ids: list[int]) -> SyncReport:
        outcomes: list[SyncOutcome] = []
        for player_id in player_ids:
            try:
                outcomes.append(self.sync_player(player_id))
            except RiotApiAuthError as e:
                # key morta — insistir nos próximos jogadores é inútil, aborta a rodada
                return SyncReport(outcomes, aborted_reason=str(e))
            except Exception as e:  # noqa: BLE001 — erro isolado não derruba a rodada
                outcomes.append(SyncOutcome(player_id, SyncStatus.SKIPPED_ERROR, str(e)))
        return SyncReport(outcomes)
