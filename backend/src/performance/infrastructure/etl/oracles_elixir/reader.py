"""Lê os CSVs anuais da Oracle's Elixir -> list[GameRow]. Único módulo do ETL
que importa pandas.
"""
from __future__ import annotations

import math
import sys
from dataclasses import dataclass
from datetime import date

import pandas as pd

from src.performance.domain.etl import GameRow
from src.performance.infrastructure.etl.oracles_elixir.config import OEConfig
from src.performance.infrastructure.etl.oracles_elixir.league_map import canonical_league
from src.shared_kernel.value_objects import Role

REQUIRED_COLUMNS: frozenset[str] = frozenset({
    "gameid", "datacompleteness", "league", "year", "split", "date", "patch",
    "position", "playerid", "playername", "teamid", "teamname", "champion",
    "result", "kills", "deaths", "assists", "teamkills", "gamelength",
    "minionkills", "monsterkills", "visionscore", "earnedgoldshare", "damageshare",
})

POSITION_TO_ROLE: dict[str, Role] = {
    "top": Role.TOP, "jng": Role.JUNGLE, "mid": Role.MID,
    "bot": Role.ADC, "sup": Role.SUPPORT,
}


class OESchemaError(Exception):
    def __init__(self, missing: list[str]) -> None:
        self.missing = missing
        super().__init__(f"colunas ausentes no CSV da Oracle's Elixir: {missing}")


@dataclass(frozen=True)
class ReadResult:
    rows: list[GameRow]
    rows_total: int
    dropped_incomplete: int      # linha 'complete' mas com numérico vazio/NaN/inválido
    dropped_completeness: int    # datacompleteness != config.min_data_completeness
    dropped_league: int          # liga canônica fora do allowlist


def _norm_patch(raw: object) -> str:
    s = str(raw).strip()
    parts = s.split(".")
    if len(parts) < 2:
        return s
    try:
        return f"{parts[0]}.{int(parts[1]):02d}"
    except ValueError:
        return s


def _to_gamerow(rec: dict) -> GameRow:
    """Raise ValueError/TypeError/KeyError se algum campo consumido estiver ausente/NaN."""
    def _int(key: str) -> int:
        v = rec[key]
        if v is None or (isinstance(v, float) and math.isnan(v)) or str(v).strip() == "":
            raise ValueError(key)
        return int(float(v))

    def _float(key: str) -> float:
        v = rec[key]
        if v is None or (isinstance(v, float) and math.isnan(v)) or str(v).strip() == "":
            raise ValueError(key)
        return float(v)

    role = POSITION_TO_ROLE[str(rec["position"]).strip().lower()]
    return GameRow(
        gameid=str(rec["gameid"]),
        league=canonical_league(str(rec["league"]).strip()),
        year=_int("year"),
        split=str(rec["split"]).strip() or "Unknown",
        date=date.fromisoformat(str(rec["date"])[:10]),
        patch=_norm_patch(rec["patch"]),
        playerid=str(rec["playerid"]),
        playername=str(rec["playername"]).strip(),
        teamid=str(rec["teamid"]),
        teamname=str(rec["teamname"]).strip(),
        role=role,
        champion=str(rec["champion"]).strip(),
        result=_int("result"),
        kills=_int("kills"),
        deaths=_int("deaths"),
        assists=_int("assists"),
        teamkills=_int("teamkills"),
        gamelength=_int("gamelength"),
        minionkills=_int("minionkills"),
        monsterkills=_int("monsterkills"),
        visionscore=_int("visionscore"),
        earnedgoldshare=_float("earnedgoldshare"),
        damageshare=_float("damageshare"),
    )


def read(config: OEConfig) -> ReadResult:
    frames: list[pd.DataFrame] = []
    for year in config.years:
        path = config.data_dir / config.csv_pattern.format(year=year)
        if not path.exists():
            raise FileNotFoundError(str(path))
        df = pd.read_csv(path, dtype=str, keep_default_na=True)
        missing = REQUIRED_COLUMNS - set(df.columns)
        if missing:
            raise OESchemaError(sorted(missing))
        frames.append(df[sorted(REQUIRED_COLUMNS)])

    df = pd.concat(frames, ignore_index=True)
    rows_total = len(df)

    completeness_ok = df["datacompleteness"] == config.min_data_completeness
    dropped_completeness = int((~completeness_ok).sum())
    df = df[completeness_ok]

    df = df[df["position"].str.lower() != "team"]

    df = df.assign(_canonical=df["league"].map(lambda x: canonical_league(str(x).strip())))
    league_ok = df["_canonical"].isin(config.leagues)
    dropped_league = int((~league_ok).sum())
    df = df[league_ok]

    rows_after_league_filter = len(df)
    surviving_leagues = set(df["_canonical"])
    for lg in config.leagues:
        if lg not in surviving_leagues:
            print(
                f"aviso: liga {lg} sem nenhuma linha nos anos "
                f"{list(config.years)}",
                file=sys.stderr,
            )

    rows: list[GameRow] = []
    dropped_incomplete = 0
    for rec in df.to_dict("records"):
        try:
            rows.append(_to_gamerow(rec))
        except (ValueError, TypeError, KeyError):
            dropped_incomplete += 1

    if dropped_incomplete / max(rows_after_league_filter, 1) > 0.05:
        print(
            f"aviso: {dropped_incomplete}/{rows_after_league_filter} linhas "
            f"'complete' descartadas por numérico vazio/inválido (>5%)",
            file=sys.stderr,
        )

    return ReadResult(
        rows=rows,
        rows_total=rows_total,
        dropped_incomplete=dropped_incomplete,
        dropped_completeness=dropped_completeness,
        dropped_league=dropped_league,
    )
