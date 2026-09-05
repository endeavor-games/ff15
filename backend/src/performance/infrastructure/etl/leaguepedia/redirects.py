"""Mapa alias -> página canônica do Leaguepedia, via a tabela Cargo
PlayerRedirects (todo nome/handle que já foi usado -> OverviewPage atual).
Aliases ambíguos (mesmo texto, 2 jogadores diferentes — ex: "Bao") são
omitidos; esses casos precisam de override manual."""
from __future__ import annotations

from typing import Protocol


class _Client(Protocol):
    def query(
        self, tables: str, fields: str, *, where: str | None = None, order_by: str | None = None
    ) -> list[dict]: ...


def fetch_redirect_map(client: _Client) -> dict[str, str]:
    rows = client.query(
        "PlayerRedirects",
        "PlayerRedirects.AllName, PlayerRedirects.OverviewPage",
    )
    resolved: dict[str, str] = {}
    ambiguous: set[str] = set()
    for row in rows:
        alias = (row.get("AllName") or "").strip().lower()
        page = (row.get("OverviewPage") or "").strip()
        if not alias or not page:
            continue
        if alias in resolved and resolved[alias] != page:
            ambiguous.add(alias)
        else:
            resolved[alias] = page
    for alias in ambiguous:
        resolved.pop(alias, None)
    return resolved
