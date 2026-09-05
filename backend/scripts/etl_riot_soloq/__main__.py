"""python -m scripts.etl_riot_soloq — sincroniza rank/LP + pool de
campeões de solo queue via Riot API, pros jogadores que a fonte de
identidade (fixture_identity.py) sabe resolver.

    python -m scripts.etl_riot_soloq --all
    python -m scripts.etl_riot_soloq --player-id 7 --player-id 12
    python -m scripts.etl_riot_soloq --all --refresh-champion-map

Requer RIOT_API_KEY no .env (dev key expira em 24h — gere uma nova em
developer.riotgames.com quando for usar de novo). Fonte não-comercial,
sujeita a rate limit da Riot Games; projeto não endossado pela Riot.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from src.performance.infrastructure.etl.riot.champion_map import ensure_champion_map
from src.performance.infrastructure.etl.riot.client import RiotApiClient
from src.performance.infrastructure.etl.riot.fixture_identity import FixtureIdentityRepo
from src.performance.infrastructure.etl.riot.loader import RiotSoloQLoader
from src.performance.infrastructure.etl.riot.puuid_cache import PuuidCache
from src.performance.infrastructure.etl.riot.service import RiotSoloQService
from src.shared_kernel.config import get_settings
from src.shared_kernel.database import SessionLocal

_DATA_DIR = Path("data/riot")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="scripts.etl_riot_soloq")
    parser.add_argument("--player-id", type=int, action="append", help="repetível")
    parser.add_argument(
        "--all", action="store_true",
        help="todo player_id que a fonte de identidade resolve",
    )
    parser.add_argument("--refresh-champion-map", action="store_true")
    args = parser.parse_args(argv)

    if not args.all and not args.player_id:
        raise SystemExit("informe --player-id (repetível) ou --all")

    settings = get_settings()
    if not settings.riot_api_key:
        raise SystemExit("RIOT_API_KEY não configurada — defina no .env")

    champion_map = ensure_champion_map(_DATA_DIR, force_refresh=args.refresh_champion_map)
    identity = FixtureIdentityRepo()
    player_ids = identity.all_known_player_ids() if args.all else args.player_id

    client = RiotApiClient(settings.riot_api_key)
    session = SessionLocal()
    try:
        service = RiotSoloQService(
            identity, client, champion_map, PuuidCache(session), RiotSoloQLoader(session)
        )
        report = service.sync_many(player_ids)
        session.commit()
    finally:
        client.close()
        session.close()

    print("Riot solo queue ETL")
    for outcome in report.outcomes:
        suffix = f" ({outcome.detail})" if outcome.detail else ""
        print(f"  player {outcome.player_id}: {outcome.status.value}{suffix}")
    print(f"  sincronizados: {report.synced_count()}/{len(player_ids)}")
    if report.aborted_reason:
        raise SystemExit(f"abortado: {report.aborted_reason}")


if __name__ == "__main__":
    main()
