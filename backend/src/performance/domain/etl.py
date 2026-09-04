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


def _modal_role(rows: list[GameRow]) -> Role:
    counts = Counter(r.role for r in rows)
    top = max(counts.values())
    tied = [role for role, c in counts.items() if c == top]
    return min(tied, key=lambda r: _ROLE_ORDER[r])


def _champ_pool(rows: list[GameRow]) -> tuple[ChampPoolAgg, ...]:
    by_champ: dict[str, list[GameRow]] = {}
    for r in rows:
        by_champ.setdefault(r.champion, []).append(r)
    pool = [
        ChampPoolAgg(
            champion=champ,
            games=len(grp),
            wins=sum(r.result for r in grp),
            patch_min=min(r.patch for r in grp),
            patch_max=max(r.patch for r in grp),
        )
        for champ, grp in by_champ.items()
    ]
    return tuple(sorted(pool, key=lambda c: c.champion))


def _player_season(key: tuple[str, str, int, str], rows: list[GameRow]) -> PlayerSeasonAgg:
    playerid, teamid, year, split = key
    latest = max(rows, key=lambda r: r.date)
    minutes = sum(r.gamelength for r in rows) / 60.0
    sum_ka = sum(r.kills + r.assists for r in rows)
    sum_deaths = sum(r.deaths for r in rows)
    sum_teamkills = sum(r.teamkills for r in rows)
    kdas = [(r.kills + r.assists) / max(r.deaths, 1) for r in rows]
    return PlayerSeasonAgg(
        playerid=playerid,
        playername=latest.playername,
        teamid=teamid,
        teamname=latest.teamname,
        league=latest.league,
        year=year,
        split=split,
        role=_modal_role(rows),
        games_played=len(rows),
        kda=sum_ka / max(sum_deaths, 1),
        cs_per_min=sum(r.minionkills + r.monsterkills for r in rows) / minutes,
        gold_share=mean(r.earnedgoldshare for r in rows),
        damage_share=mean(r.damageshare for r in rows),
        kill_participation=sum_ka / max(sum_teamkills, 1),
        vision_score_per_min=sum(r.visionscore for r in rows) / minutes,
        consistency_score=consistency_score(kdas),
        champ_pool=_champ_pool(rows),
    )


def _season_bounds(rows: list[GameRow]) -> tuple[SeasonBounds, ...]:
    by_season: dict[tuple[str, int, str], list[GameRow]] = {}
    for r in rows:
        by_season.setdefault((r.league, r.year, r.split), []).append(r)
    out = [
        SeasonBounds(
            league=league,
            year=year,
            split=split,
            patch_start=min(r.patch for r in grp),
            patch_end=max(r.patch for r in grp),
            start_date=min(r.date for r in grp),
            end_date=max(r.date for r in grp),
        )
        for (league, year, split), grp in by_season.items()
    ]
    return tuple(sorted(out, key=lambda s: (s.league, s.year, s.split)))


def aggregate(rows: list[GameRow]) -> AggregateResult:
    """Agrupa GameRow por (playerid, teamid, year, split) -> 1 PlayerSeasonAgg cada."""
    by_ps: dict[tuple[str, str, int, str], list[GameRow]] = {}
    for r in rows:
        by_ps.setdefault((r.playerid, r.teamid, r.year, r.split), []).append(r)
    player_seasons = tuple(
        _player_season(key, grp)
        for key, grp in sorted(by_ps.items())
    )
    return AggregateResult(
        player_seasons=player_seasons,
        seasons=_season_bounds(rows),
    )
