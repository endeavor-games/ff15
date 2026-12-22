"""python -m scripts.build_real_db — monta o banco do site só com dados reais.

Usa o banco de `DATABASE_URL`, que precisa estar migrado (`alembic upgrade head`)
e sem jogadores. Ordem: estatísticas, bio, prêmios, overall das cartas e dos times,
com commit depois de cada passo.

Fonte CC BY-SA 3.0: dados do Leaguepedia (lol.fandom.com) — atribuição obrigatória.
"""
from __future__ import annotations

from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from scripts.etl_leaguepedia_awards import __main__ as awards
from scripts.etl_leaguepedia_bio import __main__ as bio
from scripts.etl_leaguepedia_stats import __main__ as stats
from scripts.recompute_card_overalls import __main__ as cards
from scripts.recompute_ratings import __main__ as teams
from src.performance.infrastructure.etl.leaguepedia.cargo_client import CargoClient
from src.roster.domain.entities import Player
from src.shared_kernel.database import SessionLocal


class DatabaseNotEmpty(Exception):
    def __init__(self) -> None:
        super().__init__(
            "o banco já tem jogadores; aponte DATABASE_URL para um banco vazio "
            "(se uma montagem parou no meio, recrie o banco e rode de novo)"
        )


def build(session: Session, client: CargoClient, cache_dir: Path) -> None:
    if session.scalar(select(Player.id).limit(1)) is not None:
        raise DatabaseNotEmpty()

    report = stats.run(session, client, cache_dir, list(stats.LEAGUES), list(stats.YEARS))
    session.commit()
    stats._print_report(report)

    targets = [(row.id, row.handle) for row in session.execute(select(Player.id, Player.handle))]
    bio_report = bio.run(session, client, targets)
    session.commit()
    bio._print_report(bio_report, len(targets))

    awards_report = awards.run(session, client, awards._parse_args(["--all"]))
    session.commit()
    awards._print_report(awards_report)

    card_report = cards.run(session, None, version=2)
    session.commit()
    print(f"Overall das cartas: {card_report.recomputed}")
    for ps_id, reason in card_report.skipped:
        print(f"  skipped player_season {ps_id}: {reason}")

    team_report = teams.run(session, None, version=2)
    session.commit()
    print(f"Overall dos times: {team_report.recomputed}")
    for s in team_report.skipped:
        print(f"  skipped team_season {s.team_season_id}: {s.reason}")


def main() -> None:
    session = SessionLocal()
    client = CargoClient()
    try:
        build(session, client, stats.CACHE_DIR)
    except (DatabaseNotEmpty, stats.TooManyDropped) as e:
        raise SystemExit(f"erro: {e}")
    finally:
        client.close()
        session.close()


if __name__ == "__main__":
    main()
