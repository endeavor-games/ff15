"""CLI para ingestão de prêmios e standings via Leaguepedia Cargo API."""
from __future__ import annotations

import argparse

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.performance.infrastructure.etl.leaguepedia.awards_loader import (
    LeaguepediaAwardsLoader,
)
from src.performance.infrastructure.etl.leaguepedia.awards_service import (
    AwardsSyncReport,
    LeaguepediaAwardsService,
)
from src.performance.infrastructure.etl.leaguepedia.cargo_client import CargoClient
from src.performance.infrastructure.etl.leaguepedia.overrides import load_overrides
from src.performance.infrastructure.etl.leaguepedia.redirects import fetch_redirect_map
from src.roster.domain.entities import Player, Season, Team
from src.shared_kernel.database import SessionLocal
from src.shared_kernel.identity import ExternalIdentity
from src.shared_kernel.value_objects import DataSource


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="scripts.etl_leaguepedia_awards")
    parser.add_argument("--all", action="store_true", help="Processar todas as temporadas")
    parser.add_argument("--season-id", type=int, help="ID da season")
    parser.add_argument("--league", type=str, help="Código ou nome da liga")
    parser.add_argument("--year", type=int, help="Ano da temporada")
    args = parser.parse_args(argv)
    if not args.all and not args.season_id and not (args.league and args.year):
        parser.error("Informe --all, --season-id ou --league + --year")
    return args


def _load_lookups(session: Session, args: argparse.Namespace) -> tuple[dict, dict, dict, dict]:
    stmt = select(Season)
    if args.season_id:
        stmt = stmt.where(Season.id == args.season_id)
    seasons = session.scalars(stmt).all()

    seasons_lookup: dict[tuple[str, int, str], int] = {
        (s.league.name, s.year, s.split_name): s.id for s in seasons
    }

    players = session.scalars(select(Player)).all()
    # Fallback pra quem o E3a (bio) ainda não casou com uma OverviewPage.
    players_by_handle = {p.handle: p.id for p in players}

    # Join primário: página Leaguepedia -> player_id, via a external_identity
    # que o E3a já populou (source LEAGUEPEDIA). Sobrevive a nome
    # desambiguado/trocado; o handle cru não (TD-E3a-2, E3b review Major 2).
    identity_rows = session.scalars(
        select(ExternalIdentity).where(
            ExternalIdentity.source == DataSource.LEAGUEPEDIA,
            ExternalIdentity.entity_type == "player",
        )
    ).all()
    page_to_player_id = {row.external_id: row.entity_id for row in identity_rows}

    teams = session.scalars(select(Team)).all()
    teams_by_name = {t.name: t.id for t in teams}
    teams_by_name.update({t.short_code: t.id for t in teams})

    return seasons_lookup, page_to_player_id, players_by_handle, teams_by_name


def _print_report(report: AwardsSyncReport) -> None:
    print("Leaguepedia Awards & Standings ETL")
    print(f"  Prêmios inseridos: {report.awards_inserted}")
    print(f"  Standings de times atualizados: {report.standings_updated}")
    if report.unmatched_players:
        print(f"  Jogadores não casados ({len(report.unmatched_players)}):")
        for p, d in report.unmatched_players[:5]:
            print(f"    {p}: {d}")
    if report.unmatched_teams:
        print(f"  Times não casados ({len(report.unmatched_teams)}):")
        for t, e in report.unmatched_teams[:5]:
            print(f"    {t} em {e}")


def main(argv: list[str] | None = None) -> None:
    args = _parse_args(argv)
    session = SessionLocal()
    try:
        seasons_lookup, page_to_player_id, players_by_handle, teams_by_name = _load_lookups(
            session, args
        )
        if not seasons_lookup:
            raise SystemExit("Nenhuma temporada encontrada para os filtros fornecidos.")

        client = CargoClient()
        try:
            # só os nossos nicks: a tabela inteira estoura o limite do cliente
            redirect_map = fetch_redirect_map(client, list(players_by_handle))
            overrides = load_overrides()
            loader = LeaguepediaAwardsLoader(session)
            service = LeaguepediaAwardsService(
                client=client,
                loader=loader,
                redirect_map=redirect_map,
                overrides=overrides,
            )
            report = service.sync(
                seasons_lookup, page_to_player_id, players_by_handle, teams_by_name
            )
        finally:
            client.close()

        session.commit()
    finally:
        session.close()

    _print_report(report)


if __name__ == "__main__":
    main()
