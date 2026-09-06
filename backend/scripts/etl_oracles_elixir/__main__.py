"""python -m scripts.etl_oracles_elixir — ingere CSV(s) da Oracle's Elixir.

    python -m scripts.etl_oracles_elixir --league LCK --years 2024,2025
    python -m scripts.etl_oracles_elixir --league LCK --league LEC --dry-run

Fontes CC: dados de Oracle's Elixir (oracleselixir.com) — atribuição obrigatória.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from src.performance.domain.etl import aggregate
from src.performance.infrastructure.etl.identity import ExternalIdentityResolver
from src.performance.infrastructure.etl.oracles_elixir.config import OEConfig
from src.performance.infrastructure.etl.oracles_elixir.league_map import (
    LEAGUE_ALIASES,
    REGION_BY_LEAGUE,
)
from src.performance.infrastructure.etl.oracles_elixir.loader import OracleElixirLoader
from src.performance.infrastructure.etl.oracles_elixir.reader import OESchemaError, read
from src.shared_kernel.database import SessionLocal


def build_config(args: argparse.Namespace) -> OEConfig:
    defaults = OEConfig()
    leagues = tuple(args.league) if args.league else defaults.leagues
    years = (
        tuple(int(y.strip()) for y in args.years.split(","))
        if args.years
        else defaults.years
    )
    data_dir = Path(args.data_dir) if args.data_dir else defaults.data_dir

    unknown = [lg for lg in leagues if lg not in REGION_BY_LEAGUE]
    if unknown:
        hints = {lg: LEAGUE_ALIASES[lg] for lg in unknown if lg in LEAGUE_ALIASES}
        raise SystemExit(
            f"liga(s) desconhecida(s): {unknown}. Use o nome canônico. "
            f"Canônicos: {sorted(REGION_BY_LEAGUE)}."
            + (f" Você quis dizer {hints}?" if hints else "")
        )

    return OEConfig(data_dir=data_dir, leagues=leagues, years=years)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="scripts.etl_oracles_elixir")
    parser.add_argument("--league", action="append", help="nome canônico; repetível")
    parser.add_argument("--years", help="csv de anos, ex: 2023,2024,2025")
    parser.add_argument("--data-dir", help="diretório dos CSVs")
    parser.add_argument("--dry-run", action="store_true", help="flush + rollback")
    parser.add_argument(
        "--download", action="store_true", help="baixa automaticamente os CSVs ausentes antes de ler"
    )
    args = parser.parse_args(argv)

    config = build_config(args)
    if args.download:
        from scripts.etl_oracles_elixir.download import download_csv
        for yr in config.years:
            download_csv(yr, config.data_dir)

    try:
        read_result = read(config)
    except (FileNotFoundError, OESchemaError) as e:
        raise SystemExit(f"erro: {e}")
    agg = aggregate(read_result.rows)

    session = SessionLocal()
    try:
        loader = OracleElixirLoader(session, ExternalIdentityResolver(session))
        report = loader.load(agg)
        if args.dry_run:
            session.flush()
            session.rollback()
        else:
            session.commit()
    finally:
        session.close()

    print("Oracle's Elixir ETL —", "DRY RUN" if args.dry_run else "commit")
    print(
        f"  ligas: {', '.join(config.leagues)}   "
        f"anos: {', '.join(map(str, config.years))}"
    )
    print(f"  linhas CSV: {read_result.rows_total}")
    print(
        f"  descartadas: completeness={read_result.dropped_completeness} "
        f"liga={read_result.dropped_league} "
        f"incompletas={read_result.dropped_incomplete}"
    )
    print(
        f"  GameRow agregadas: {len(read_result.rows)}  "
        f"player_seasons: {len(agg.player_seasons)}"
    )
    for table, n in sorted(report.inserted.items()):
        print(f"  + {table}: {n}")
    for table, n in sorted(report.updated.items()):
        print(f"  ~ {table}: {n}")
    if report.unmapped_champion_classes:
        names = sorted(report.unmapped_champion_classes)
        print(f"  campeões sem classe curada ({len(names)}): {names}")


if __name__ == "__main__":
    main()
