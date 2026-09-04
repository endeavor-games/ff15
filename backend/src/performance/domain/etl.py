"""Núcleo puro do ETL: agregação de linhas de game em perfis de player-season.

Sem I/O, sem SQLAlchemy, sem pandas. Toda a matemática das 7 métricas e do
consistency_score vive aqui e é testável sem banco.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import date
from statistics import mean, pstdev

from src.shared_kernel.value_objects import Role

_ROLE_ORDER = {Role.TOP: 0, Role.JUNGLE: 1, Role.MID: 2, Role.ADC: 3, Role.SUPPORT: 4}


@dataclass(frozen=True)
class GameRow:
    gameid: str
    league: str          # nome canônico já resolvido
    year: int
    split: str
    date: date
    patch: str           # normalizado "NN.MM" (minor zero-pad)
    playerid: str        # oe:player:...
    playername: str
    teamid: str          # oe:team:...
    teamname: str
    role: Role
    champion: str
    result: int          # 0 | 1
    kills: int
    deaths: int
    assists: int
    teamkills: int
    gamelength: int      # segundos
    minionkills: int
    monsterkills: int
    visionscore: int
    earnedgoldshare: float   # 0..1
    damageshare: float       # 0..1


@dataclass(frozen=True)
class ChampPoolAgg:
    champion: str
    games: int
    wins: int
    patch_min: str
    patch_max: str


@dataclass(frozen=True)
class PlayerSeasonAgg:
    playerid: str
    playername: str
    teamid: str
    teamname: str
    league: str
    year: int
    split: str
    role: Role
    games_played: int
    kda: float
    cs_per_min: float
    gold_share: float
    damage_share: float
    kill_participation: float
    vision_score_per_min: float
    consistency_score: float
    champ_pool: tuple[ChampPoolAgg, ...]


@dataclass(frozen=True)
class SeasonBounds:
    league: str
    year: int
    split: str
    patch_start: str
    patch_end: str
    start_date: date
    end_date: date


@dataclass(frozen=True)
class AggregateResult:
    player_seasons: tuple[PlayerSeasonAgg, ...]
    seasons: tuple[SeasonBounds, ...]


def consistency_score(kdas: list[float]) -> float:
    """Inverso do coeficiente de variação do KDA por game, escala 0-100.

    N<2 -> 50.0 (neutro). mean==0 -> 0.0. Senão clamp(100*(1 - pstdev/mean)).
    """
    if len(kdas) < 2:
        return 50.0
    m = mean(kdas)
    if m == 0:
        return 0.0
    cv = pstdev(kdas) / m
    return max(0.0, min(100.0, 100.0 * (1.0 - cv)))
