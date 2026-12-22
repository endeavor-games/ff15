"""python -m scripts.etl_leaguepedia_bio — preenche a bio dos players
(country, home_region_id, birth_year, real_name) a partir da tabela Cargo
Players do Leaguepedia. Só faz UPDATE nos players que o E1 já criou.

    python -m scripts.etl_leaguepedia_bio --all
    python -m scripts.etl_leaguepedia_bio --player-id 7 --player-id 12
    python -m scripts.etl_leaguepedia_bio --handle Faker --handle Chovy

unmatched / sem-região no relatório não são erro (exit 0) — completar
overrides.json / COUNTRY_TO_REGION e re-rodar (idempotente).

Dados do Leaguepedia sob CC BY-SA 3.0 — atribuição obrigatória. Fonte
não-comercial; projeto não endossado pela Riot Games nem pelo Leaguepedia."""
from __future__ import annotations

import argparse

from sqlalchemy import select

from src.performance.infrastructure.etl.leaguepedia.cargo_client import CargoClient
from src.performance.infrastructure.etl.leaguepedia.loader import LeaguepediaBioLoader
from src.performance.infrastructure.etl.leaguepedia.overrides import load_overrides
from src.performance.infrastructure.etl.leaguepedia.redirects import fetch_redirect_map
from src.performance.infrastructure.etl.leaguepedia.service import LeaguepediaBioService
from src.roster.domain.entities import Player
from src.shared_kernel.database import SessionLocal
from src.shared_kernel.identity import ExternalIdentity
from src.shared_kernel.value_objects import DataSource


def _load_targets(session, args) -> list[tuple[int, str]]:
    stmt = select(Player.id, Player.handle)
    if args.player_id:
        stmt = stmt.where(Player.id.in_(args.player_id))
    elif args.handle:
        stmt = stmt.where(Player.handle.in_(args.handle))
    return [(row.id, row.handle) for row in session.execute(stmt)]


def _load_pages(session) -> dict[int, str]:
    rows = session.execute(
        select(ExternalIdentity.entity_id, ExternalIdentity.external_id).where(
            ExternalIdentity.source == DataSource.LEAGUEPEDIA,
            ExternalIdentity.entity_type == "player",
        )
    )
    return {row.entity_id: row.external_id for row in rows}


def run(session, client, targets):
    """Grava na sessão sem commitar."""
    pages = _load_pages(session)
    # só quem não tem página gravada: a tabela inteira estoura o limite do cliente
    redirect_map = fetch_redirect_map(
        client, [handle for pid, handle in targets if pid not in pages]
    )
    service = LeaguepediaBioService(
        client, redirect_map, load_overrides(), LeaguepediaBioLoader(session), pages
    )
    return service.sync(targets)


def _print_report(report, total: int) -> None:
    print("Leaguepedia bio ETL")
    print(f"  matched: {report.matched}/{total}")
    if report.unmatched:
        print(f"  unmatched: {len(report.unmatched)}")
        for pid, note in report.unmatched:
            print(f"    player {pid}: {note}")
    if report.no_region:
        print(f"  sem região (completar COUNTRY_TO_REGION): {len(report.no_region)}")
        for pid, country in report.no_region:
            print(f"    player {pid}: {country}")
    if report.merged_pages:
        print(f"  páginas com >1 player: {len(report.merged_pages)}")
        for page, pids in report.merged_pages:
            print(f"    {page}: {pids}")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="scripts.etl_leaguepedia_bio")
    parser.add_argument("--player-id", type=int, action="append", help="repetível")
    parser.add_argument("--handle", action="append", help="repetível")
    parser.add_argument("--all", action="store_true", help="todo player do banco")
    args = parser.parse_args(argv)

    if not args.all and not args.player_id and not args.handle:
        raise SystemExit("informe --all, --player-id (repetível) ou --handle (repetível)")

    session = SessionLocal()
    try:
        targets = _load_targets(session, args)
        if not targets:
            raise SystemExit("nenhum player casou com os filtros")

        client = CargoClient()
        try:
            report = run(session, client, targets)
        finally:
            client.close()
        session.commit()
    finally:
        session.close()

    _print_report(report, len(targets))


if __name__ == "__main__":
    main()
