"""python -m scripts.recompute_ratings — recomputa e cacheia o overall dos times."""
from __future__ import annotations

import argparse

from sqlalchemy.orm import Session

from src.performance.infrastructure.sqlalchemy.player_season_repository import (
    SqlAlchemyPlayerSeasonRepository,
)
from src.rating.application.rating_service import RatingService, RecomputeReport
from src.rating.infrastructure.sqlalchemy.card_overall_cache_repo import (
    SqlAlchemyCardOverallCacheRepo,
)
from src.rating.infrastructure.sqlalchemy.overall_cache_repo import (
    SqlAlchemyOverallCacheRepo,
)
from src.rating.infrastructure.sqlalchemy.rating_repo import SqlAlchemyRatingConfigRepo
from src.rating.infrastructure.sqlalchemy.team_season_directory import (
    SqlAlchemyTeamSeasonDirectory,
)
from src.shared_kernel.database import SessionLocal


def run(
    session: Session, season_id: int | None, version: int = 2
) -> RecomputeReport:
    service = RatingService(
        SqlAlchemyPlayerSeasonRepository(session),
        SqlAlchemyTeamSeasonDirectory(session),
        SqlAlchemyOverallCacheRepo(session),
        card_cache=SqlAlchemyCardOverallCacheRepo(session),
        version=version,
        rating_config=SqlAlchemyRatingConfigRepo(session).get_config(),
    )
    return service.recompute(season_id)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="scripts.recompute_ratings")
    parser.add_argument("--season-id", type=int, default=None)
    parser.add_argument(
        "--version",
        type=int,
        choices=[1, 2],
        default=2,
        help="Versão do rating (1=intra-cohort legada, 2=v2 ponderação regional e honrarias)",
    )
    args = parser.parse_args(argv)

    session = SessionLocal()
    try:
        report = run(session, args.season_id, version=args.version)
        session.commit()
    finally:
        session.close()

    print(f"recomputed: {report.recomputed}")
    for s in report.skipped:
        print(f"  skipped team_season {s.team_season_id}: {s.reason}")


if __name__ == "__main__":
    main()
