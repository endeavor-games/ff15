import pytest
from sqlalchemy import func, select

from scripts.recompute_card_overalls.__main__ import run
from scripts.seed.config import SeedConfig
from scripts.seed.generate import generate
from scripts.seed.load import load
from src.performance.domain.entities import PlayerSeasonProfile
from src.rating.domain.entities import PlayerSeasonOverall
from src.roster.domain.entities import Season, TeamSeason

pytestmark = pytest.mark.db

SMALL = SeedConfig(regions=("KR", "EU"), seasons_per_league=2, teams_per_season=3,
                   champions=6, pro_pool_size=3, rng_seed=7)


def _count(session, model) -> int:
    return session.scalar(select(func.count()).select_from(model))


def test_run_all(db_session):
    load(db_session, generate(SMALL))
    db_session.flush()
    total = _count(db_session, PlayerSeasonProfile)

    report = run(db_session, None)

    assert report.recomputed == total
    assert _count(db_session, PlayerSeasonOverall) == total
    assert report.cohorts_queried == 20


def test_run_by_season(db_session):
    load(db_session, generate(SMALL))
    db_session.flush()
    season_id = db_session.scalar(select(Season.id).order_by(Season.id))
    season_count = db_session.scalar(
        select(func.count()).select_from(PlayerSeasonProfile)
        .join(TeamSeason, TeamSeason.id == PlayerSeasonProfile.team_season_id)
        .where(TeamSeason.season_id == season_id)
    )

    report = run(db_session, season_id)

    assert report.recomputed == season_count
    assert _count(db_session, PlayerSeasonOverall) == season_count
