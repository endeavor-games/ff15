"""Funções puras de normalização de prêmios e torneios do Leaguepedia Cargo.

Sem I/O, sem dependência de banco de dados.
"""
from __future__ import annotations

import re

_AWARD_PATTERNS: list[tuple[re.Pattern, str]] = [
    (re.compile(r"\b(?:finals?|playoffs?)\s+mvp\b", re.IGNORECASE), "FINALS_MVP"),
    (re.compile(r"\b(?:regular\s+season\s+mvp|split\s+mvp|player\s+of\s+the\s+split|^mvp$)\b", re.IGNORECASE), "SPLIT_MVP"),
    (re.compile(r"\b(?:1st\s+all-pro|all-pro\s+1st)\b", re.IGNORECASE), "ALL_PRO_1ST"),
    (re.compile(r"\b(?:2nd\s+all-pro|all-pro\s+2nd)\b", re.IGNORECASE), "ALL_PRO_2ND"),
    (re.compile(r"\b(?:3rd\s+all-pro|all-pro\s+3rd)\b", re.IGNORECASE), "ALL_PRO_3RD"),
    (re.compile(r"\b(?:rookie\s+of\s+the\s+split|outstanding\s+rookie)\b", re.IGNORECASE), "ROOKIE_OF_SPLIT"),
]

_PLAYOFF_PATTERNS: list[re.Pattern] = [
    re.compile(r"\bplayoffs?\b", re.IGNORECASE),
    re.compile(r"\bchampionship\b", re.IGNORECASE),
    re.compile(r"\bseason\s+finals\b", re.IGNORECASE),
]


def parse_award_code(description: str | None) -> str | None:
    if not description:
        return None
    cleaned = description.strip()
    for pattern, code in _AWARD_PATTERNS:
        if pattern.search(cleaned):
            return code
    return None


def is_playoff_event(event_name: str | None) -> bool:
    if not event_name:
        return False
    return any(p.search(event_name) for p in _PLAYOFF_PATTERNS)


def match_tournament_to_season(
    event_or_page: str | None,
    seasons_lookup: dict[tuple[str, int, str], int],
) -> int | None:
    if not event_or_page:
        return None
    normalized = event_or_page.replace("/", " ").strip()

    for (league, year, split), season_id in seasons_lookup.items():
        if league.lower() in normalized.lower() and str(year) in normalized:
            # Checa correspondência do split
            split_cleaned = split.replace("Season", "").strip().lower()
            if split_cleaned in normalized.lower():
                return season_id
    return None
