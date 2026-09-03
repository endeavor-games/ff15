import pytest
from sqlalchemy import func, select

from scripts.recompute_ratings.__main__ import run
from scripts.seed.config import SeedConfig
from scripts.seed.generate import generate
from scripts.seed.load import load
from src.rating.domain.entities import TeamSeasonOverall
from src.roster.domain.entities import Season, TeamSeason

pytestmark = pytest.mark.db

SMALL = SeedConfig(regions=("KR", "EU"), seasons_per_league=2, teams_per_season=3,
                   champions=6, pro_pool_size=3, rng_seed=7)
# 2 regiões x 2 seasons x 3 times = 12 team_seasons


def _count(session, model) -> int:
    return session.scalar(select(func.count()).select_from(model))


def test_run_all_populates_cache_for_every_team_season(db_session):
    load(db_session, generate(SMALL))
    db_session.flush()

    report = run(db_session, None)

    assert report.recomputed == 12
    assert report.skipped == []
    assert _count(db_session, TeamSeasonOverall) == 12


def test_run_by_season_only_touches_that_season(db_session):
    load(db_session, generate(SMALL))
    db_session.flush()
    season_id = db_session.scalar(select(Season.id).order_by(Season.id))
    n_teams = db_session.scalar(
        select(func.count()).select_from(TeamSeason).where(TeamSeason.season_id == season_id)
    )

    report = run(db_session, season_id)

    assert report.recomputed == n_teams
    assert _count(db_session, TeamSeasonOverall) == n_teams
