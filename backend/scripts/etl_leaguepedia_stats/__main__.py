"""python -m scripts.etl_leaguepedia_stats — importa as estatísticas reais do Leaguepedia.

    python -m scripts.etl_leaguepedia_stats --all
    python -m scripts.etl_leaguepedia_stats --league LPL --years 2024

Fonte CC BY-SA 3.0: dados do Leaguepedia (lol.fandom.com) — atribuição obrigatória.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy.orm import Session

from src.performance.domain.etl import aggregate
from src.performance.infrastructure.etl.identity import ExternalIdentityResolver
from src.performance.infrastructure.etl.leaguepedia.cargo_client import CargoClient
from src.performance.infrastructure.etl.leaguepedia.redirects import fetch_redirect_map
from src.performance.infrastructure.etl.leaguepedia.stats import (
    LEAGUES,
    MAX_DROPPED,
    fetch_scoreboards,
    keep_full_seasons,
    page_title,
    scoreboard_to_rows,
)
from src.performance.infrastructure.etl.oracles_elixir.loader import (
    LoadReport,
    OracleElixirLoader,
)
from src.shared_kernel.database import SessionLocal
from src.shared_kernel.value_objects import DataSource

CACHE_DIR = Path(__file__).resolve().parents[2] / "data" / "leaguepedia_cache"
YEARS = (2023, 2024, 2025)


class TooManyDropped(Exception):
    def __init__(self, league: str, year: int, share: float) -> None:
        super().__init__(
            f"{league} {year}: {share:.1%} das linhas descartadas "
            f"(máximo {MAX_DROPPED:.0%}). Nada foi gravado."
        )
        self.league, self.year, self.share = league, year, share


@dataclass
class StatsReport:
    rows: dict[tuple[str, int], int]
    dropped: dict[tuple[str, int], int]
    short_seasons: int
    load: LoadReport


def run(
    session: Session, client: CargoClient, cache_dir: Path,
    leagues: list[str], years: list[int],
) -> StatsReport:
    """Grava na sessão sem commitar."""
    raws = {
        (league, year): fetch_scoreboards(client, cache_dir, league, year)
        for league in leagues for year in years
    }
    # a súmula guarda o nick como foi digitado (outra caixa, nome antigo): vale a página atual
    links = {page_title(r.get("Link") or "") for raw in raws.values() for r in raw} - {""}
    pages = fetch_redirect_map(client, sorted(links))
    converted = {}
    dropped = {}
    # confere todas as ligas e anos antes de gravar a primeira
    for (league, year), raw in raws.items():
        raw = [{**r, "Link": pages.get((r.get("Link") or "").lower(), r.get("Link"))} for r in raw]
        rows, lost = scoreboard_to_rows(raw, league, year)
        if raw and lost / len(raw) > MAX_DROPPED:
            raise TooManyDropped(league, year, lost / len(raw))
        converted[(league, year)] = rows
        dropped[(league, year)] = lost

    loader = OracleElixirLoader(
        session, ExternalIdentityResolver(session), source=DataSource.LEAGUEPEDIA
    )
    short_seasons = 0
    report = LoadReport()
    # uma liga e ano por vez: `aggregate` não separa por liga
    for rows in converted.values():
        agg, removed = keep_full_seasons(aggregate(rows))
        short_seasons += removed
        report = loader.load(agg)  # o loader acumula o relatório
    return StatsReport(
        rows={key: len(rows) for key, rows in converted.items()},
        dropped=dropped, short_seasons=short_seasons, load=report,
    )


def _parse_args(argv: list[str] | None = None) -> tuple[list[str], list[int]]:
    parser = argparse.ArgumentParser(prog="scripts.etl_leaguepedia_stats")
    parser.add_argument("--all", action="store_true", help="as cinco ligas, 2023 a 2025")
    parser.add_argument("--league", action="append", choices=list(LEAGUES), help="repetível")
    parser.add_argument("--years", help="csv de anos, ex: 2024,2025")
    args = parser.parse_args(argv)
    if args.all:
        return list(LEAGUES), list(YEARS)
    if not (args.league and args.years):
        parser.error("Informe --all ou --league + --years")
    return args.league, [int(y) for y in args.years.split(",")]


def _print_report(report: StatsReport) -> None:
    print("Leaguepedia Stats ETL")
    for (league, year), n in report.rows.items():
        print(f"  {league} {year}: {n} linhas, {report.dropped[(league, year)]} descartadas")
    print(f"  temporadas com poucos jogos (fora): {report.short_seasons}")
    for table, n in sorted(report.load.inserted.items()):
        print(f"  + {table}: {n}")
    for table, n in sorted(report.load.updated.items()):
        print(f"  ~ {table}: {n}")
    if report.load.unmapped_champion_classes:
        names = sorted(report.load.unmapped_champion_classes)
        print(f"  campeões sem classe curada ({len(names)}): {names}")


def main(argv: list[str] | None = None) -> None:
    leagues, years = _parse_args(argv)
    session = SessionLocal()
    client = CargoClient()
    try:
        report = run(session, client, CACHE_DIR, leagues, years)
        session.commit()
    except TooManyDropped as e:
        raise SystemExit(f"erro: {e}")
    finally:
        client.close()
        session.close()
    _print_report(report)


if __name__ == "__main__":
    main()
