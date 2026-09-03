import datetime as dt

import pytest
from sqlalchemy import func, select

from src.competition.domain.entities import Game, Match
from src.roster.domain.entities import League, Region, Season, Team, TeamSeason
from src.shared_kernel.value_objects import MatchFormat, Phase
from src.simulation.application.ports import SimulatedMatchWriter
from src.simulation.domain.entities import GameResult, PhaseResult, SimulatedMatch
from src.simulation.infrastructure.sqlalchemy.simulated_match_writer import (
    SqlAlchemySimulatedMatchWriter,
)

pytestmark = pytest.mark.db


class _FakeStrength:
    def __init__(self, seasons):
        self._s = seasons

    def role_overalls(self, ts_id):  # não usado pelo writer
        raise NotImplementedError

    def label(self, ts_id):
        raise NotImplementedError

    def season_id(self, ts_id):
        return self._s.get(ts_id)


def _pr(p):
    return PhaseResult(phase=Phase.TEAMFIGHT, raw_margin=0.0, state_entering=0.0,
                       effective_diff=0.0, win_probability_a=p)


def _sim(a, b, games_spec, winner_is_a, fmt=MatchFormat.BO3):
    games = [
        GameResult(game_number=i + 1, blue_side_is_a=(i % 2 == 0),
                   winner_is_a=w, phase_results=[_pr(0.5), _pr(0.5), _pr(0.5)])
        for i, w in enumerate(games_spec)
    ]
    return SimulatedMatch(
        team_season_a_id=a, team_season_b_id=b, match_format=fmt, seed=1,
        chemistry_modifier_a=0.0, chemistry_modifier_b=0.0, games=games,
        winner_is_a=winner_is_a, narrative_log=["Game 1: ...", "Série: X 2-1 Y."],
    )


@pytest.fixture
def two_team_seasons_same_season(db_session):
    kr = Region(name="Korea", code="KR")
    db_session.add(kr)
    db_session.flush()
    league = League(region_id=kr.id, name="LCK", tier=1)
    db_session.add(league)
    db_session.flush()
    season = Season(league_id=league.id, year=2024, split_name="Spring",
                    patch_start="14.1", patch_end="14.8", start_date=dt.date(2024, 1, 15))
    db_session.add(season)
    db_session.flush()
    out = []
    for code in ("T1", "GEN"):
        t = Team(name=code, short_code=code, region_id=kr.id)
        db_session.add(t)
        db_session.flush()
        ts = TeamSeason(team_id=t.id, season_id=season.id)
        db_session.add(ts)
        db_session.flush()
        out.append(ts.id)
    return {"a": out[0], "b": out[1], "season_id": season.id}


def test_satisfies_protocol(db_session):
    writer = SqlAlchemySimulatedMatchWriter(db_session, _FakeStrength({}))
    assert isinstance(writer, SimulatedMatchWriter)


def test_persists_match_and_games(db_session, two_team_seasons_same_season):
    ctx = two_team_seasons_same_season
    strength = _FakeStrength({ctx["a"]: ctx["season_id"], ctx["b"]: ctx["season_id"]})
    writer = SqlAlchemySimulatedMatchWriter(db_session, strength)

    sim = _sim(ctx["a"], ctx["b"], games_spec=[True, False, True], winner_is_a=True)
    match_id = writer.persist(sim)
    db_session.flush()

    match = db_session.get(Match, match_id)
    assert match.is_simulated is True
    assert match.season_id == ctx["season_id"]
    assert match.winner_team_season_id == ctx["a"]
    assert match.narrative_log == sim.narrative_log

    games = list(db_session.scalars(
        select(Game).where(Game.match_id == match_id).order_by(Game.game_number)
    ))
    assert [g.game_number for g in games] == [1, 2, 3]
    assert [g.blue_side_team_season_id for g in games] == [ctx["a"], ctx["b"], ctx["a"]]
    assert [g.winner_team_season_id for g in games] == [ctx["a"], ctx["b"], ctx["a"]]
    assert all(g.patch == "14.1" for g in games)


def test_cross_season_persists_null_season_id(db_session):
    # 2 seasons distintas na mesma liga
    kr = Region(name="Korea", code="KR")
    db_session.add(kr)
    db_session.flush()
    league = League(region_id=kr.id, name="LCK", tier=1)
    db_session.add(league)
    db_session.flush()
    ts_ids = []
    season_ids = []
    for year in (2023, 2024):
        s = Season(league_id=league.id, year=year, split_name="Spring",
                   patch_start=f"{year - 2010}.1", patch_end=f"{year - 2010}.8",
                   start_date=dt.date(year, 1, 15))
        t = Team(name=f"T{year}", short_code=f"T{year % 100}", region_id=kr.id)
        db_session.add_all([s, t])
        db_session.flush()
        ts = TeamSeason(team_id=t.id, season_id=s.id)
        db_session.add(ts)
        db_session.flush()
        ts_ids.append(ts.id)
        season_ids.append(s.id)

    strength = _FakeStrength({ts_ids[0]: season_ids[0], ts_ids[1]: season_ids[1]})
    writer = SqlAlchemySimulatedMatchWriter(db_session, strength)
    match_id = writer.persist(_sim(ts_ids[0], ts_ids[1], [True, True], winner_is_a=True))
    db_session.flush()
    assert db_session.get(Match, match_id).season_id is None


def test_persists_stage_and_round(db_session, two_team_seasons_same_season):
    ctx = two_team_seasons_same_season
    strength = _FakeStrength({ctx["a"]: ctx["season_id"], ctx["b"]: ctx["season_id"]})
    writer = SqlAlchemySimulatedMatchWriter(db_session, strength)
    match_id = writer.persist(
        _sim(ctx["a"], ctx["b"], [True, True], winner_is_a=True),
        stage="GROUP", round=0,
    )
    db_session.flush()
    match = db_session.get(Match, match_id)
    assert match.stage.value == "GROUP"
    assert match.round == 0


def test_stage_defaults_to_null(db_session, two_team_seasons_same_season):
    ctx = two_team_seasons_same_season
    strength = _FakeStrength({ctx["a"]: ctx["season_id"], ctx["b"]: ctx["season_id"]})
    writer = SqlAlchemySimulatedMatchWriter(db_session, strength)
    match_id = writer.persist(_sim(ctx["a"], ctx["b"], [True, True], winner_is_a=True))
    db_session.flush()
    assert db_session.get(Match, match_id).stage is None
