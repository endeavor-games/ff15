import datetime as dt

import pytest

from src.competition.application.ports import LeagueRepository
from src.competition.domain.entities import Game, Match, MatchStage
from src.competition.infrastructure.sqlalchemy.league_repository import (
    SqlAlchemyLeagueRepository,
)
from src.rating.domain.entities import TeamSeasonOverall
from src.roster.domain.entities import League, Region, Season, Team, TeamSeason

pytestmark = pytest.mark.db


@pytest.fixture
def season_with_two_teams(db_session):
    kr = Region(name="Korea", code="KR")
    db_session.add(kr)
    db_session.flush()
    lg = League(region_id=kr.id, name="LCK", tier=1)
    db_session.add(lg)
    db_session.flush()
    s = Season(league_id=lg.id, year=2024, split_name="Spring",
              patch_start="14.1", patch_end="14.8", start_date=dt.date(2024, 1, 15))
    db_session.add(s)
    db_session.flush()
    ids = []
    for code, geral in (("T1", 90.0), ("GEN", 80.0)):
        t = Team(name=code, short_code=code, region_id=kr.id)
        db_session.add(t)
        db_session.flush()
        ts = TeamSeason(team_id=t.id, season_id=s.id)
        db_session.add(ts)
        db_session.flush()
        db_session.add(TeamSeasonOverall(
            team_season_id=ts.id, geral=geral,
            role_overalls={"TOP": geral}, source_watermark=dt.datetime(2024, 1, 1)))
        ids.append(ts.id)
    db_session.flush()
    return {"season_id": s.id, "ts": ids}


def test_satisfies_protocol(db_session):
    assert isinstance(SqlAlchemyLeagueRepository(db_session), LeagueRepository)


def test_team_seasons_ranked_orders_by_geral_desc(db_session, season_with_two_teams):
    ctx = season_with_two_teams
    repo = SqlAlchemyLeagueRepository(db_session)
    assert repo.team_seasons_ranked(ctx["season_id"]) == ctx["ts"]  # T1(90) antes de GEN(80)


def test_run_exists_and_record_run(db_session, season_with_two_teams):
    ctx = season_with_two_teams
    repo = SqlAlchemyLeagueRepository(db_session)
    assert repo.run_exists(ctx["season_id"]) is False
    standings = {ctx["ts"][0]: 1, ctx["ts"][1]: 2}
    repo.record_run(ctx["season_id"], seed=42, champion_team_season_id=ctx["ts"][0],
                    final_standings=standings)
    assert repo.run_exists(ctx["season_id"]) is True
    view = repo.load_run(ctx["season_id"])
    assert view.seed == 42 and view.champion_team_season_id == ctx["ts"][0]
    assert view.final_standings == standings
    # a colocação simulada nunca toca a colocação REAL
    assert all(ts.final_standing is None
               for ts in db_session.query(TeamSeason).filter_by(season_id=ctx["season_id"]))


def test_load_league_series_and_wipe(db_session, season_with_two_teams):
    ctx = season_with_two_teams
    a, b = ctx["ts"]
    # exhibition (stage NULL) — não deve ser tocada pelo wipe nem lida
    exhib = Match(season_id=ctx["season_id"], team_season_home_id=a, team_season_away_id=b,
                  match_date=dt.date(2024, 2, 1), winner_team_season_id=a, is_simulated=True)
    grp = Match(season_id=ctx["season_id"], team_season_home_id=a, team_season_away_id=b,
                match_date=dt.date(2024, 2, 2), winner_team_season_id=a, is_simulated=True,
                stage=MatchStage.GROUP, round=0)
    db_session.add_all([exhib, grp])
    db_session.flush()
    db_session.add_all([
        Game(match_id=grp.id, game_number=1, patch="14.1", blue_side_team_season_id=a,
             winner_team_season_id=a),
        Game(match_id=grp.id, game_number=2, patch="14.1", blue_side_team_season_id=b,
             winner_team_season_id=a),
    ])
    db_session.flush()

    repo = SqlAlchemyLeagueRepository(db_session)
    series = repo.load_league_series(ctx["season_id"])
    assert len(series) == 1
    assert series[0].stage == "GROUP" and series[0].round == 0
    assert (series[0].games_a, series[0].games_b) == (2, 0)

    db_session.get(TeamSeason, a).final_standing = 3  # real: o wipe não pode anular
    repo.record_run(ctx["season_id"], seed=1, champion_team_season_id=a,
                    final_standings={a: 1, b: 2})
    db_session.flush()
    repo.wipe_league(ctx["season_id"])
    db_session.flush()
    assert repo.load_league_series(ctx["season_id"]) == []
    assert repo.run_exists(ctx["season_id"]) is False
    assert db_session.get(Match, exhib.id) is not None       # exhibition intacta
    assert db_session.get(Match, grp.id) is None
    db_session.refresh(db_session.get(TeamSeason, a))
    assert db_session.get(TeamSeason, a).final_standing == 3
