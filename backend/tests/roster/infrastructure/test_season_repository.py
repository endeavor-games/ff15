import pytest

from src.roster.application.ports import SeasonRepository
from src.roster.domain.entities import League, Region, Season
from src.roster.infrastructure.sqlalchemy.season_repository import (
    SqlAlchemySeasonRepository,
)

pytestmark = pytest.mark.db


@pytest.fixture
def season_id(db_session) -> int:
    region = Region(name="Korea", code="KR")
    db_session.add(region)
    db_session.flush()
    league = League(region_id=region.id, name="LCK", tier=1)
    db_session.add(league)
    db_session.flush()
    season = Season(
        league_id=league.id, year=2024, split_name="Spring",
        patch_start="14.1", patch_end="14.8", start_date=__import__("datetime").date(2024, 1, 15),
    )
    db_session.add(season)
    db_session.flush()
    return season.id


def test_repository_satisfies_protocol(db_session):
    assert isinstance(SqlAlchemySeasonRepository(db_session), SeasonRepository)


def test_list_all_returns_seasons(db_session, season_id):
    repo = SqlAlchemySeasonRepository(db_session)
    seasons = repo.list_all()
    assert [s.id for s in seasons] == [season_id]
    assert seasons[0].league.region.code == "KR"


def test_get_returns_none_for_missing(db_session):
    assert SqlAlchemySeasonRepository(db_session).get(999999) is None
