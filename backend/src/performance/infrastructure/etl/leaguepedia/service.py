"""Orquestra o backfill de bio: pra cada (player_id, handle) resolve a
página Leaguepedia (override > redirect), batch-fetch da tabela Players em
chunks, deriva região da nacionalidade, chama o loader. Devolve um
BioSyncReport — unmatched/no_region/merged_pages são informativos, não erro."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from src.performance.infrastructure.etl.leaguepedia.bio import BioUpdate, build_bio_update
from src.performance.infrastructure.etl.leaguepedia.region_map import derive_region

_CHUNK = 50
_PLAYERS_FIELDS = (
    "Players.OverviewPage, Players.Name, Players.Country, "
    "Players.Birthdate, Players.Residency"
)


@dataclass(frozen=True)
class BioSyncReport:
    matched: int
    unmatched: list[tuple[int, str]]
    no_region: list[tuple[int, str]]
    merged_pages: list[tuple[str, list[int]]]


class _Client(Protocol):
    def query(
        self, tables: str, fields: str, *, where: str | None = None, order_by: str | None = None
    ) -> list[dict]: ...


class _Loader(Protocol):
    def region_id_for(self, code: str) -> int: ...
    def apply(self, player_id: int, bio: BioUpdate, overview_page: str) -> None: ...


class LeaguepediaBioService:
    def __init__(
        self,
        client: _Client,
        redirect_map: dict[str, str],
        overrides: dict[str, str],
        loader: _Loader,
        pages: dict[int, str] | None = None,
    ) -> None:
        self._client = client
        self._redirect_map = redirect_map
        self._overrides = overrides
        self._loader = loader
        # player_id -> página gravada pela importação de estatísticas (o Link exato)
        self._pages = pages or {}

    def _resolve_page(self, player_id: int, handle: str) -> str | None:
        key = handle.strip().lower()
        return (
            self._overrides.get(str(player_id))
            or self._pages.get(player_id)
            or self._overrides.get(key)
            or self._redirect_map.get(key)
        )

    def _fetch_players(self, pages: list[str]) -> dict[str, dict]:
        by_page: dict[str, dict] = {}
        for i in range(0, len(pages), _CHUNK):
            chunk = pages[i : i + _CHUNK]
            quoted = ", ".join(f'"{p}"' for p in chunk)
            rows = self._client.query(
                "Players", _PLAYERS_FIELDS,
                where=f"Players.OverviewPage IN ({quoted})",
            )
            for row in rows:
                page = (row.get("OverviewPage") or "").strip()
                if page:
                    by_page[page] = row
        return by_page

    def sync(self, targets: list[tuple[int, str]]) -> BioSyncReport:
        resolved: dict[str, list[int]] = {}
        handle_by_pid: dict[int, str] = {}
        unmatched: list[tuple[int, str]] = []

        for player_id, handle in targets:
            handle_by_pid[player_id] = handle
            page = self._resolve_page(player_id, handle)
            if page is None:
                unmatched.append((player_id, handle))
                continue
            resolved.setdefault(page, []).append(player_id)

        by_page = self._fetch_players(list(resolved))

        matched = 0
        no_region: list[tuple[int, str]] = []
        merged_pages: list[tuple[str, list[int]]] = []

        for page, player_ids in resolved.items():
            row = by_page.get(page)
            if row is None:
                for pid in player_ids:
                    unmatched.append((pid, f"{handle_by_pid[pid]} <{page}: sem linha em Players>"))
                continue

            if len(player_ids) > 1:
                merged_pages.append((page, player_ids))

            country = (row.get("Country") or "").strip() or None
            region_code = derive_region(country)
            region_id = None
            if region_code:
                try:
                    region_id = self._loader.region_id_for(region_code)
                except ValueError:
                    pass
            bio = build_bio_update(row, region_id)

            for pid in player_ids:
                if country and region_id is None:
                    no_region.append((pid, country))
                self._loader.apply(pid, bio, page)
                matched += 1

        return BioSyncReport(matched, unmatched, no_region, merged_pages)
