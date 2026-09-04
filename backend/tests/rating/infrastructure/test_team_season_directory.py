import datetime as dt

import pytest

from src.performance.domain.entities import PlayerSeasonProfile
from src.rating.application.ports import TeamSeasonDirectory
from src.rating.infrastructure.sqlalchemy.team_season_directory import (
    SqlAlchemyTeamSeasonDirectory,
)
from src.roster.domain.entities import League, Player, Region, Season, Team, TeamSeason
from src.shared_kernel.value_objects import Role

pytestmark = pytest.mark.db

_UTC = dt.timezone.utc


@pytest.fixture
def scenario(db_session):
    kr = Region(name="Korea", code="KR")
    db_session.add(kr)
    db_session.flush()
    league = League(region_id=kr.id, name="LCK", tier=1)
    db_session.add(league)
    db_session.flush()
    s1 = Season(league_id=league.id, year=2024, split_name="Spring",
                patch_start="14.1", patch_end="14.8", start_date=dt.date(2024, 1, 15))
    s2 = Season(league_id=league.id, year=2024, split_name="Summer",
                patch_start="14.9", patch_end="14.19", start_date=dt.date(2024, 6, 1))
    team = Team(name="T1", short_code="T1", region_id=kr.id)
    db_session.add_all([s1, s2, team])
    db_session.flush()
    ts1 = TeamSeason(team_id=team.id, season_id=s1.id)
    ts2 = TeamSeason(team_id=team.id, season_id=s2.id)
    db_session.add_all([ts1, ts2])
    db_session.flush()
    p1, p2 = Player(handle="faker", home_region_id=kr.id), Player(handle="gumayusi", home_region_id=kr.id)
    db_session.add_all([p1, p2])
    db_session.flush()
    # 2 player_seasons na season s1 com created_at distintos
    db_session.add(PlayerSeasonProfile(
        player_id=p1.id, team_season_id=ts1.id, role=Role.MID, games_played=18,
        kda=3.0, cs_per_min=8.0, gold_share=0.2, kill_participation=0.6,
        damage_share=0.2, vision_score_per_min=1.0, consistency_score=70.0,
        created_at=dt.datetime(2024, 1, 20, tzinfo=_UTC)))
    db_session.add(PlayerSeasonProfile(
        player_id=p2.id, team_season_id=ts1.id, role=Role.ADC, games_played=18,
        kda=3.5, cs_per_min=9.0, gold_share=0.24, kill_participation=0.55,
        damage_share=0.28, vision_score_per_min=0.8, consistency_score=72.0,
        created_at=dt.datetime(2024, 3, 5, tzinfo=_UTC)))
    db_session.flush()
    return {"s1": s1.id, "s2": s2.id, "ts1": ts1.id, "ts2": ts2.id, "region": kr.id}


def test_satisfies_protocol(db_session):
    assert isinstance(SqlAlchemyTeamSeasonDirectory(db_session), TeamSeasonDirectory)


def test_resolve_returns_season_and_region(db_session, scenario):
    ref = SqlAlchemyTeamSeasonDirectory(db_session).resolve(scenario["ts1"])
    assert ref.season_id == scenario["s1"]
    assert ref.region_id == scenario["region"]


def test_resolve_missing_returns_none(db_session):
    assert SqlAlchemyTeamSeasonDirectory(db_session).resolve(999999) is None


def test_team_season_ids_all_vs_by_season(db_session, scenario):
    d = SqlAlchemyTeamSeasonDirectory(db_session)
    assert set(d.team_season_ids(None)) >= {scenario["ts1"], scenario["ts2"]}
    assert d.team_season_ids(scenario["s2"]) == [scenario["ts2"]]


def test_source_watermark_is_max_created_at(db_session, scenario):
    wm = SqlAlchemyTeamSeasonDirectory(db_session).source_watermark(scenario["s1"])
    assert wm == dt.datetime(2024, 3, 5, tzinfo=_UTC)


def test_source_watermark_none_for_season_without_player_seasons(db_session, scenario):
    assert SqlAlchemyTeamSeasonDirectory(db_session).source_watermark(scenario["s2"]) is None


def test_resolve_region_comes_from_team_not_league(db_session):
    """região da liga != região do time -> resolve deve devolver a do time"""
    r_league = Region(name="EMEA", code="EU")
    r_team = Region(name="Korea", code="KR")
    db_session.add_all([r_league, r_team])
    db_session.flush()

    league = League(region_id=r_league.id, name="LEC", tier=1)
    db_session.add(league)
    db_session.flush()
    season = Season(
        league_id=league.id, year=2024, split_name="Spring",
        patch_start="14.01", patch_end="14.06",
        start_date=dt.date(2024, 1, 15),
        end_date=dt.date(2024, 4, 15),
    )
    team = Team(name="Import Org", short_code="IMP", region_id=r_team.id)
    db_session.add_all([season, team])
    db_session.flush()
    ts = TeamSeason(team_id=team.id, season_id=season.id)
    db_session.add(ts)
    db_session.flush()

    ref = SqlAlchemyTeamSeasonDirectory(db_session).resolve(ts.id)
    assert ref is not None
    assert ref.season_id == season.id
    assert ref.region_id == r_team.id  # Team, não League
