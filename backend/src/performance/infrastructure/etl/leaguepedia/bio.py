"""Mapeamento puro Cargo Players.row -> BioUpdate. Sem httpx, sem SQLAlchemy."""
from __future__ import annotations

import re
from dataclasses import dataclass

_YEAR_RE = re.compile(r"^(\d{4})")
_MIN_YEAR = 1980
_MAX_YEAR = 2015


@dataclass(frozen=True)
class BioUpdate:
    country: str | None
    home_region_id: int | None
    birth_year: int | None
    real_name: str | None


def parse_birth_year(birthdate: str | None) -> int | None:
    if not birthdate:
        return None
    match = _YEAR_RE.match(birthdate.strip())
    if match is None:
        return None
    year = int(match.group(1))
    return year if _MIN_YEAR <= year <= _MAX_YEAR else None


def _clean(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    stripped = value.strip()
    return stripped or None


def build_bio_update(cargo_row: dict, region_id: int | None) -> BioUpdate:
    return BioUpdate(
        country=_clean(cargo_row.get("Country")),
        home_region_id=region_id,
        birth_year=parse_birth_year(cargo_row.get("Birthdate")),
        real_name=_clean(cargo_row.get("Name")),
    )
