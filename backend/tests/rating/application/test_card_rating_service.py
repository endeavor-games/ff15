from __future__ import annotations

import pytest
from sqlalchemy import func, select

from scripts.seed.config import SeedConfig
from scripts.seed.generate import generate
from scripts.seed.load import load
from src.performance.domain.entities import PlayerSeasonProfile
from src.performance.infrastructure.sqlalchemy.player_season_repository import (
    SqlAlchemyPlayerSeasonRepository,
)
from src.rating.application.card_rating_service import (
    CardNotRated,
    CardRatingService,
    PlayerSeasonNotFound,
)
from src.rating.domain.entities import PlayerSeasonOverall
from src.rating.domain.services import METRICS, OverallCalculator
from src.rating.infrastructure.sqlalchemy.card_directory import SqlAlchemyCardDirectory
from src.rating.infrastructure.sqlalchemy.card_overall_cache_repo import (
    SqlAlchemyCardOverallCacheRepo,
)
from src.roster.domain.entities import Season, TeamSeason

pytestmark = pytest.mark.db

SMALL = SeedConfig(regions=("KR", "EU"), seasons_per_league=2, teams_per_season=3,
                   champions=6, pro_pool_size=3, rng_seed=7)


def _service(db_session) -> CardRatingService:
    return CardRatingService(
        SqlAlchemyPlayerSeasonRepository(db_session),
        SqlAlchemyCardDirectory(db_session),
        SqlAlchemyCardOverallCacheRepo(db_session),
    )


def test_recompute_all_rates_every_card(db_session):
    load(db_session, generate(SMALL))
    db_session.flush()
    total = db_session.scalar(select(func.count()).select_from(PlayerSeasonProfile))

    report = _service(db_session).recompute(None)

    assert report.recomputed == total
    assert report.skipped == []
    assert db_session.scalar(select(func.count()).select_from(PlayerSeasonOverall)) == total


def test_recompute_memoizes_cohorts(db_session):
    load(db_session, generate(SMALL))
    db_session.flush()
    # SMALL: 2 regiões x 2 seasons x 5 roles = 20 cohorts (role x season x região) distintos
    report = _service(db_session).recompute(None)
    assert report.cohorts_queried == 20
    assert report.recomputed > report.cohorts_queried   # muitas cartas, poucos cohorts


def test_recompute_value_matches_direct_calculator(db_session):
    load(db_session, generate(SMALL))
    db_session.flush()
    _service(db_session).recompute(None)

    ps = db_session.scalars(select(PlayerSeasonProfile).order_by(PlayerSeasonProfile.id)).first()
    ref = SqlAlchemyCardDirectory(db_session).resolve(ps.id)
    cohort = SqlAlchemyPlayerSeasonRepository(db_session).list_for_cohort(
        ref.role, ref.season_id, ref.region_id
    )
    cohort_metrics = {m: [c.as_metrics_dict()[m] for c in cohort] for m in METRICS}
    expected = OverallCalculator().compute(ref.role, ps.as_metrics_dict(), cohort_metrics).value

    cached = db_session.get(PlayerSeasonOverall, ps.id)
    assert float(cached.overall) == pytest.approx(expected)
    assert cached.cohort_size == len(cohort)


def test_recompute_by_season_only_that_season(db_session):
    load(db_session, generate(SMALL))
    db_session.flush()
    season_id = db_session.scalar(select(Season.id).order_by(Season.id))
    season_count = db_session.scalar(
        select(func.count()).select_from(PlayerSeasonProfile)
        .join(TeamSeason, TeamSeason.id == PlayerSeasonProfile.team_season_id)
        .where(TeamSeason.season_id == season_id)
    )
    report = _service(db_session).recompute(season_id)
    assert report.recomputed == season_count
    assert db_session.scalar(select(func.count()).select_from(PlayerSeasonOverall)) == season_count


def test_get_rated_and_unrated_and_missing(db_session):
    load(db_session, generate(SMALL))
    db_session.flush()
    ps = db_session.scalars(select(PlayerSeasonProfile).order_by(PlayerSeasonProfile.id)).first()
    svc = _service(db_session)

    with pytest.raises(CardNotRated):
        svc.get(ps.id)

    with pytest.raises(PlayerSeasonNotFound):
        svc.get(999_999)

    svc.recompute(None)
    card = svc.get(ps.id)
    assert card.player_season_id == ps.id
    assert 0.0 <= card.overall <= 100.0
    assert card.role == ps.role


def test_recompute_v2_applies_league_factors_and_awards(db_session):
    from src.roster.domain.entities import Region, Team

    load(db_session, generate(SMALL))
    db_session.flush()

    _service(db_session).recompute(None, version=2)
    best = dict(db_session.execute(
        select(Region.code, func.max(PlayerSeasonOverall.overall))
        .join(Team, Team.region_id == Region.id)
        .join(TeamSeason, TeamSeason.team_id == Team.id)
        .join(PlayerSeasonProfile, PlayerSeasonProfile.team_season_id == TeamSeason.id)
        .join(PlayerSeasonOverall, PlayerSeasonOverall.player_season_id == PlayerSeasonProfile.id)
        .group_by(Region.code)
    ).all())

    # acima do teto default (75) = os códigos foram reconhecidos; EU respeita o teto 89
    assert 75.0 < best["EU"] <= 89.0
    assert best["KR"] > best["EU"]

