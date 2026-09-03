import datetime as dt

import pytest
from sqlalchemy import func, select

from src.rating.application.ports import OverallCacheRepo
from src.rating.domain.entities import TeamSeasonOverall
from src.rating.infrastructure.sqlalchemy.overall_cache_repo import SqlAlchemyOverallCacheRepo
from src.roster.domain.entities import League, Region, Season, Team, TeamSeason

pytestmark = pytest.mark.db

_UTC = dt.timezone.utc
_WM = dt.datetime(2024, 1, 1, tzinfo=_UTC)
_NOW = dt.datetime(2024, 5, 1, tzinfo=_UTC)
_ROLES = {"TOP": 78.2, "JUNGLE": 71.0, "MID": 80.1, "ADC": 66.5, "SUPPORT": 60.0}


@pytest.fixture
def team_season_id(db_session):
    kr = Region(name="Korea", code="KR")
    db_session.add(kr)
    db_session.flush()
    league = League(region_id=kr.id, name="LCK", tier=1)
    db_session.add(league)
    db_session.flush()
    season = Season(league_id=league.id, year=2024, split_name="Spring",
                    patch_start="14.1", patch_end="14.8", start_date=dt.date(2024, 1, 15))
    team = Team(name="T1", short_code="T1", region_id=kr.id)
    db_session.add_all([season, team])
    db_session.flush()
    ts = TeamSeason(team_id=team.id, season_id=season.id)
    db_session.add(ts)
    db_session.flush()
    return ts.id


def test_satisfies_protocol(db_session):
    assert isinstance(SqlAlchemyOverallCacheRepo(db_session), OverallCacheRepo)


def test_upsert_inserts_then_get_returns_it(db_session, team_season_id):
    repo = SqlAlchemyOverallCacheRepo(db_session)
    repo.upsert(team_season_id, 71.2, _ROLES, _WM, _NOW)
    db_session.flush()
    row = repo.get(team_season_id)
    assert row is not None
    assert float(row.geral) == 71.2
    assert row.role_overalls["MID"] == 80.1
    assert row.source_watermark == _WM


def test_second_upsert_updates_not_duplicates(db_session, team_season_id):
    repo = SqlAlchemyOverallCacheRepo(db_session)
    repo.upsert(team_season_id, 71.2, _ROLES, _WM, _NOW)
    repo.upsert(team_season_id, 88.8, {"TOP": 90.0}, _WM, _NOW)
    db_session.flush()
    assert db_session.scalar(select(func.count()).select_from(TeamSeasonOverall)) == 1
    assert float(repo.get(team_season_id).geral) == 88.8


def test_get_missing_returns_none(db_session):
    assert SqlAlchemyOverallCacheRepo(db_session).get(999999) is None
