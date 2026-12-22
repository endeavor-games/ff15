"""Súmulas do Leaguepedia (linhas do Cargo) -> GameRow, a entrada de `aggregate`."""
from __future__ import annotations

import re
from dataclasses import replace
from datetime import date

from src.performance.domain.etl import AggregateResult, GameRow
from src.performance.infrastructure.etl.oracles_elixir.reader import _norm_patch
from src.shared_kernel.value_objects import Role

# liga do site -> nomes dela no Leaguepedia
LEAGUES: dict[str, tuple[str, ...]] = {
    "LCK": ("LCK",),
    "LPL": ("LPL",),
    "LEC": ("LEC",),
    "LCS": ("LCS", "LTA North"),
    "CBLOL": ("CBLOL", "LTA South"),
}
ANNUAL_SPLIT = "Ano"
MIN_GAMES = 5
MAX_DROPPED = 0.02

_ROLES = {
    "Top": Role.TOP, "Jungle": Role.JUNGLE, "Mid": Role.MID,
    "Bot": Role.ADC, "Support": Role.SUPPORT,
}
_RESULTS = {"Yes": 1, "No": 0}


def display_handle(link: str) -> str:
    return re.sub(r" \([^()]*\)$", "", link)


def _text(rec: dict, key: str) -> str:
    """Campo obrigatório; o Cargo às vezes devolve o nome com espaço no lugar de "_"."""
    value = rec.get(key, rec.get(key.replace("_", " ")))
    text = "" if value is None else str(value).strip()
    if not text:
        raise ValueError(key)
    return text


def _number(rec: dict, key: str) -> int:
    return int(float(_text(rec, key)))


def _team_totals(raw: list[dict]) -> dict[tuple[str, str], tuple[int, int, int]]:
    """(jogo, time) -> (ouro, dano, abates); só times com os cinco completos nos três."""
    by_team: dict[tuple[str, str], list[dict]] = {}
    for rec in raw:
        by_team.setdefault((rec.get("GameId"), rec.get("Team")), []).append(rec)
    totals = {}
    for key, recs in by_team.items():
        if len(recs) != 5:
            continue
        try:
            gold, damage, kills = (
                sum(_number(r, k) for r in recs)
                for k in ("Gold", "DamageToChampions", "Kills")
            )
        except ValueError:
            continue
        if gold and damage:
            totals[key] = (gold, damage, kills)
    return totals


def scoreboard_to_rows(raw: list[dict], league: str, year: int) -> tuple[list[GameRow], int]:
    """Devolve as linhas boas e quantas linhas de jogador caíram."""
    totals = _team_totals(raw)
    rows: list[GameRow] = []
    for rec in raw:
        try:
            team_gold, team_damage, team_kills = totals[(rec.get("GameId"), rec.get("Team"))]
            link = _text(rec, "Link")
            team = _text(rec, "Team")
            rows.append(GameRow(
                gameid=_text(rec, "GameId"),
                league=league,
                year=year,
                split=ANNUAL_SPLIT,
                date=date.fromisoformat(_text(rec, "DateTime_UTC")[:10]),
                patch=_norm_patch(_text(rec, "Patch")),
                playerid=link,
                playername=display_handle(link),
                teamid=team,
                teamname=team,
                role=_ROLES[_text(rec, "Role")],
                champion=_text(rec, "Champion"),
                result=_RESULTS[_text(rec, "PlayerWin")],
                kills=_number(rec, "Kills"),
                deaths=_number(rec, "Deaths"),
                assists=_number(rec, "Assists"),
                teamkills=team_kills,
                gamelength=round(float(_text(rec, "Gamelength_Number")) * 60),
                minionkills=_number(rec, "CS"),  # o CS do Leaguepedia já inclui a selva
                monsterkills=0,
                visionscore=_number(rec, "VisionScore"),
                earnedgoldshare=_number(rec, "Gold") / team_gold,
                damageshare=_number(rec, "DamageToChampions") / team_damage,
            ))
        except (ValueError, KeyError):
            continue
    return rows, len(raw) - len(rows)


def keep_full_seasons(
    agg: AggregateResult, min_games: int = MIN_GAMES
) -> tuple[AggregateResult, int]:
    """Tira as temporadas de jogador com menos de `min_games` e devolve quantas tirou."""
    kept = tuple(p for p in agg.player_seasons if p.games_played >= min_games)
    return replace(agg, player_seasons=kept), len(agg.player_seasons) - len(kept)
