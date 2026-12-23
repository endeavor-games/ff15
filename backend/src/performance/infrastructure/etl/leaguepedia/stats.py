"""Súmulas do Leaguepedia (linhas do Cargo) -> GameRow, a entrada de `aggregate`."""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import replace
from datetime import date
from pathlib import Path

from src.performance.domain.etl import AggregateResult, GameRow
from src.performance.infrastructure.etl.leaguepedia.cargo_client import CargoClient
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

# trocou de nome no meio do ano: página antiga -> página com que terminou o ano
_RENAMED = {
    "BRION": "OKSavingsBank BRION",
    "FearX": "BNK FEARX",
    "Los Grandes": "LØS",
    "Isurus Estral": "Isurus",
}

_ROLES = {
    "Top": Role.TOP, "Jungle": Role.JUNGLE, "Mid": Role.MID,
    "Bot": Role.ADC, "Support": Role.SUPPORT,
}
_RESULTS = {"Yes": 1, "No": 0}

# o que `scoreboard_to_rows` lê
_FIELDS = ",".join(
    f"{table}.{name}={name}"
    for table, names in (
        ("ScoreboardPlayers", (
            "GameId", "Link", "Team", "Role", "Champion", "Kills", "Deaths", "Assists",
            "Gold", "CS", "DamageToChampions", "VisionScore", "PlayerWin",
        )),
        ("ScoreboardGames", ("Gamelength_Number", "DateTime_UTC", "Patch")),
    )
    for name in names
)


def display_handle(link: str) -> str:
    return re.sub(r" \([^()]*\)$", "", link)


def team_page(page: str) -> str:
    return _RENAMED.get(page, page)


def team_name(page: str) -> str:
    """Nome do time no site: sem o "(European Team)" nem o ".NA" que a wiki usa contra homônimos."""
    return re.sub(r" \([^()]*\)$|\.[A-Z]{2}$", "", team_page(page))


def page_title(link: str) -> str:
    """MediaWiki: o título começa sempre em maiúscula ("brTT" é a página "BrTT")."""
    return link[:1].upper() + link[1:]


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
            link = page_title(_text(rec, "Link"))
            team = team_page(_text(rec, "Team"))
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
                teamname=team_name(team),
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


def _cached_query(client: CargoClient, cache_dir: Path, tables: str, fields: str,
                  **params: str) -> list[dict]:
    key = json.dumps({"tables": tables, "fields": fields, **params}, sort_keys=True)
    path = cache_dir / f"{hashlib.sha1(key.encode()).hexdigest()}.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    rows = client.query(tables, fields, **params)
    # torneios ainda não publicados: guardar o vazio esconderia o ano para sempre
    if not rows and tables == "Tournaments":
        return rows
    cache_dir.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(".tmp")  # escrita interrompida não vira cache
    partial.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    partial.replace(path)
    return rows


def fetch_scoreboards(
    client: CargoClient, cache_dir: Path, league: str, year: int
) -> list[dict]:
    """Linhas de jogador de todos os torneios principais da liga no ano."""
    # a "/" depois do nome deixa "LCK CL/..." de fora
    pages = " OR ".join(
        f'Tournaments.OverviewPage LIKE "{name}/{year} Season/%"' for name in LEAGUES[league]
    )
    tournaments = _cached_query(
        client, cache_dir, "Tournaments", "Tournaments.OverviewPage=OverviewPage",
        where=f'({pages}) AND Tournaments.TournamentLevel="Primary"'
              ' AND Tournaments.IsQualifier="0"',
        order_by="Tournaments.OverviewPage",
    )
    rows: list[dict] = []
    # um torneio por consulta: a liga inteira num ano passa do teto de páginas do CargoClient
    for tournament in tournaments:
        rows += _cached_query(
            client, cache_dir, "ScoreboardPlayers,ScoreboardGames", _FIELDS,
            where=f'ScoreboardGames.OverviewPage="{tournament["OverviewPage"]}"',
            join_on="ScoreboardPlayers.GameId=ScoreboardGames.GameId",
            order_by="ScoreboardPlayers.GameId,ScoreboardPlayers.Link",
        )
    return rows
