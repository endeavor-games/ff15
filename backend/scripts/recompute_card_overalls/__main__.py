"""python -m scripts.recompute_card_overalls — (re)computa o overall de cada carta.

    python -m scripts.recompute_card_overalls
    python -m scripts.recompute_card_overalls --season-id 3
"""
from __future__ import annotations

import argparse

from sqlalchemy.orm import Session

from src.performance.infrastructure.sqlalchemy.player_season_repository import (
    SqlAlchemyPlayerSeasonRepository,
)
from src.rating.application.card_rating_service import (
    CardRatingService,
    CardRecomputeReport,
)
from src.rating.infrastructure.sqlalchemy.card_directory import SqlAlchemyCardDirectory
from src.rating.infrastructure.sqlalchemy.card_overall_cache_repo import (
    SqlAlchemyCardOverallCacheRepo,
)
from src.rating.infrastructure.sqlalchemy.rating_repo import SqlAlchemyRatingConfigRepo
from src.shared_kernel.database import SessionLocal


def run(
    session: Session, season_id: int | None, version: int = 2
) -> CardRecomputeReport:
    service = CardRatingService(
        SqlAlchemyPlayerSeasonRepository(session),
        SqlAlchemyCardDirectory(session),
        SqlAlchemyCardOverallCacheRepo(session),
        rating_config=SqlAlchemyRatingConfigRepo(session).get_config(),
    )
    return service.recompute(season_id, version=version)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="scripts.recompute_card_overalls")
    parser.add_argument("--season-id", type=int, default=None)
    parser.add_argument(
        "--version",
        type=int,
        choices=[1, 2],
        default=2,
        help="Versão do algoritmo de overall (1=v1 intra-cohort, 2=v2 ponderação regional e honrarias)",
    )
    args = parser.parse_args(argv)

    session = SessionLocal()
    try:
        report = run(session, args.season_id, version=args.version)
        session.commit()
    finally:
        session.close()

    print(f"recomputed (v{args.version}): {report.recomputed}")
    print(f"cohorts_queried: {report.cohorts_queried}")
    for ps_id, reason in report.skipped:
        print(f"  skipped player_season {ps_id}: {reason}")


if __name__ == "__main__":
    main()
