"""Entidades do bounded context 'roster' — estrutura competitiva: quem joga
onde e quando. Espelha regions/leagues/seasons/teams/team_seasons/players do
schema PostgreSQL, mas como entidades de domínio puras (sem ORM)."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from src.shared_kernel.value_objects import Role


@dataclass(frozen=True)
class Region:
    id: int
    name: str
    code: str


@dataclass(frozen=True)
class League:
    id: int
    region_id: int
    name: str
    tier: int = 1


@dataclass(frozen=True)
class Season:
    id: int
    league_id: int
    year: int
    split_name: str
    patch_start: str
    patch_end: str
    start_date: date
    end_date: date | None = None


@dataclass(frozen=True)
class Team:
    id: int
    name: str
    short_code: str
    region_id: int
    founded_year: int | None = None


@dataclass(frozen=True)
class TeamSeason:
    """Âncora do roster — participação de um time numa season específica.
    Resolve transferências: o jogador se liga ao TeamSeason, não ao Team."""
    id: int
    team_id: int
    season_id: int
    final_standing: int | None = None


@dataclass(frozen=True)
class Player:
    id: int
    handle: str
    country: str | None
    home_region_id: int | None  # região de origem/treino — distinta de onde compete
    primary_role: Role | None = None
    real_name: str | None = None
    birth_year: int | None = None
    debut_year: int | None = None
