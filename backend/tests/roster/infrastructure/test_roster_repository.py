import datetime as dt

import pytest

from src.roster.application.ports import RosterRepository
from src.roster.domain.entities import League, Player, Region, Season, Team, TeamSeason
from src.roster.infrastructure.sqlalchemy.roster_repository import (
    SqlAlchemyRosterRepository,
)

pytestmark = pytest.mark.db


@pytest.fixture
def scenario(db_session):
    kr = Region(name="Korea", code="KR")
    db_session.add(kr)
    db_session.flush()
    league = League(region_id=kr.id, name="LCK", tier=1)
    db_session.add(league)
    db_session.flush()
    season = Season(
        league_id=league.id, year=2024, split_name="Spring",
        patch_start="14.1", patch_end="14.8", start_date=dt.date(2024, 1, 15),
    )
    team = Team(name="T1", short_code="T1", region_id=kr.id)
    db_session.add_all([season, team])
    db_session.flush()
    ts = TeamSeason(team_id=team.id, season_id=season.id)
    db_session.add(ts)
    db_session.flush()
    players = [Player(handle=f"p{i}", country="KR", home_region_id=kr.id) for i in range(5)]
    db_session.add_all(players)
    db_session.flush()
    # liga jogadores ao team_season via player_seasons
    from src.performance.domain.entities import PlayerSeasonProfile

    for i, p in enumerate(players):
        db_session.add(PlayerSeasonProfile(
            player_id=p.id, team_season_id=ts.id, role="MID", games_played=18,
            kda=3.0, cs_per_min=8.0, gold_share=0.2, kill_participation=0.6,
            damage_share=0.2, vision_score_per_min=1.0, consistency_score=70.0,
        ))
    db_session.flush()
    return {"season_id": season.id, "team_season_id": ts.id, "player_ids": [p.id for p in players]}


def test_satisfies_protocol(db_session):
    assert isinstance(SqlAlchemyRosterRepository(db_session), RosterRepository)


def test_team_seasons_for_season(db_session, scenario):
    repo = SqlAlchemyRosterRepository(db_session)
    result = repo.team_seasons_for_season(scenario["season_id"])
    assert [ts.id for ts in result] == [scenario["team_season_id"]]


def test_players_for_team_season(db_session, scenario):
    repo = SqlAlchemyRosterRepository(db_session)
    players = repo.players_for_team_season(scenario["team_season_id"])
    assert sorted(p.id for p in players) == sorted(scenario["player_ids"])
