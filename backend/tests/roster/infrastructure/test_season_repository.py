import datetime as dt

import pytest

from src.roster.application.ports import SeasonRepository
from src.roster.domain.entities import League, Region, Season
from src.roster.infrastructure.sqlalchemy.season_repository import (
    SqlAlchemySeasonRepository,
)

pytestmark = pytest.mark.db


@pytest.fixture
def season_ids(db_session) -> list[int]:
    region = Region(name="Korea", code="KR")
    db_session.add(region)
    db_session.flush()
    league = League(region_id=region.id, name="LCK", tier=1)
    db_session.add(league)
    db_session.flush()
    spring = Season(
        league_id=league.id, year=2024, split_name="Spring",
        patch_start="14.1", patch_end="14.8", start_date=dt.date(2024, 1, 15),
    )
    summer = Season(
        league_id=league.id, year=2024, split_name="Summer",
        patch_start="14.9", patch_end="14.17", start_date=dt.date(2024, 6, 1),
    )
    db_session.add_all([spring, summer])
    db_session.flush()
    return [spring.id, summer.id]


def test_repository_satisfies_protocol(db_session):
    assert isinstance(SqlAlchemySeasonRepository(db_session), SeasonRepository)


def test_list_all_returns_seasons(db_session, season_ids):
    repo = SqlAlchemySeasonRepository(db_session)
    seasons = repo.list_all()
    assert [s.id for s in seasons] == sorted(season_ids)
    assert seasons[0].league.region.code == "KR"


def test_get_returns_none_for_missing(db_session):
    assert SqlAlchemySeasonRepository(db_session).get(999999) is None
