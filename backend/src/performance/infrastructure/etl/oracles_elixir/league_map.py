"""Aliases de nome de liga da Oracle's Elixir (mudam por ano) e a região de
cada liga canônica. O nome canônico é o do ano mais recente (ex: "LTA N", não
"LCS"), pra que a linha da liga sobreviva às renomeações.
"""
from __future__ import annotations

# raw (como aparece no CSV) -> nome canônico
LEAGUE_ALIASES: dict[str, str] = {
    "LCK": "LCK",
    "LPL": "LPL",
    "LEC": "LEC",
    "LCS": "LTA N",
    "NA LCS": "LTA N",
    "LCS North": "LTA N",
    "LTA N": "LTA N",
    "LTA North": "LTA N",
    "CBLOL": "LTA S",
    "CBLOL Academy": "LTA S",
    "LLA": "LTA S",
    "LTA S": "LTA S",
    "LTA South": "LTA S",
    "PCS": "LCP",
    "LJL": "LCP",
    "LCP": "LCP",
    "VCS": "VCS",
}

# canônico -> (region_code, region_name)
REGION_BY_LEAGUE: dict[str, tuple[str, str]] = {
    "LCK": ("KR", "Korea"),
    "LPL": ("CN", "China"),
    "LEC": ("EU", "EMEA"),
    "LTA N": ("NA", "North America"),
    "LTA S": ("SA", "South America"),
    "LCP": ("AP", "Asia-Pacific"),
    "VCS": ("VN", "Vietnam"),
}


def canonical_league(raw: str) -> str:
    return LEAGUE_ALIASES.get(raw, raw)


def region_for(canonical: str) -> tuple[str, str]:
    return REGION_BY_LEAGUE[canonical]
