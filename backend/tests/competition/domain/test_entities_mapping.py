# `perf` / `roster` importados só pelo efeito colateral: registram os FK
# targets em Base.metadata antes de resolver as ForeignKey.
from src.competition.domain import entities as e
from src.performance.domain import entities as perf  # noqa: F401
from src.roster.domain import entities as roster  # noqa: F401
from src.shared_kernel.database import Base


def test_all_competition_tables_registered():
    assert {
        "matches", "games", "game_player_stats",
        "game_player_timeline_snapshots", "game_objectives",
    } <= set(Base.metadata.tables)


def test_match_has_distinct_team_check():
    checks = [c for c in e.Match.__table__.constraints
              if c.__class__.__name__ == "CheckConstraint"]
    assert any("team_season_home_id" in str(c.sqltext) for c in checks)


def test_game_unique_match_number():
    t = e.Game.__table__
    uniques = {tuple(sorted(c.name for c in con.columns))
               for con in t.constraints if con.__class__.__name__ == "UniqueConstraint"}
    assert ("game_number", "match_id") in uniques


def test_objective_type_enum_name():
    assert e.objective_type_enum.name == "objective_type"
    assert e.GameObjective.__table__.c.objective_type.type.name == "objective_type"


def test_game_player_stats_side_enum():
    assert e.GamePlayerStats.__table__.c.side.type.name == "side_type"


def test_match_format_enum_name():
    assert e.Match.__table__.c.format.type.name == "match_format"


def test_match_stage_enum_name_and_column():
    assert e.match_stage_enum.name == "match_stage"
    assert e.Match.__table__.c.stage.type.name == "match_stage"
    assert e.Match.__table__.c.stage.nullable is True
    assert e.Match.__table__.c.round.nullable is True


def test_match_stage_enum_values():
    assert {m.value for m in e.MatchStage} == {"GROUP", "PLAYOFF"}


def test_league_run_table_registered():
    assert "league_runs" in set(Base.metadata.tables)
    t = e.LeagueRun.__table__
    uniques = {tuple(sorted(c.name for c in con.columns))
               for con in t.constraints if con.__class__.__name__ == "UniqueConstraint"}
    assert ("season_id",) in uniques


def test_matches_league_index_is_partial():
    idx = {i.name: i for i in e.Match.__table__.indexes}
    assert "idx_matches_league" in idx
