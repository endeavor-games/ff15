import pytest
from sqlalchemy import inspect

pytestmark = pytest.mark.db

EXPECTED_TABLES = {
    "regions", "leagues", "seasons", "teams", "team_seasons", "players",
    "champions", "player_seasons", "player_soloq_snapshots",
    "player_champion_pool_pro", "player_champion_pool_soloq",
    "matches", "games", "game_player_stats",
    "game_player_timeline_snapshots", "game_objectives",
    "team_season_overall", "player_season_overall", "league_runs", "external_identity",
    "manager_runs", "manager_run_slots", "manager_run_tournaments",
    "awards", "player_awards", "draft_rarity_configs", "rating_v2_configs",
}


def test_upgrade_creates_every_table():
    from src.shared_kernel.database import engine

    tables = set(inspect(engine).get_table_names())
    assert EXPECTED_TABLES <= tables, EXPECTED_TABLES - tables


def test_expected_enums_exist():
    from sqlalchemy import text

    from src.shared_kernel.database import engine

    with engine.connect() as conn:
        rows = conn.execute(text("SELECT typname FROM pg_type WHERE typtype = 'e'"))
        names = {r[0] for r in rows}
    assert {
        "role_type", "data_source", "match_format",
        "side_type", "champion_class", "objective_type", "match_stage",
    } <= names


def test_team_seasons_overall_cache_columns_dropped():
    from src.shared_kernel.database import engine

    cols = {c["name"] for c in inspect(engine).get_columns("team_seasons")}
    assert "overall_cache" not in cols
    assert "overall_cache_updated_at" not in cols


def test_matches_supports_simulacao():
    from src.shared_kernel.database import engine

    cols = {c["name"]: c for c in inspect(engine).get_columns("matches")}
    assert "narrative_log" in cols
    assert cols["season_id"]["nullable"] is True


def test_matches_has_stage_round():
    from src.shared_kernel.database import engine

    cols = {c["name"]: c for c in inspect(engine).get_columns("matches")}
    assert "stage" in cols and cols["stage"]["nullable"] is True
    assert "round" in cols and cols["round"]["nullable"] is True


def test_soloq_snapshots_has_unique_player_date_constraint():
    from src.shared_kernel.database import engine

    constraints = inspect(engine).get_unique_constraints("player_soloq_snapshots")
    names = {c["name"] for c in constraints}
    assert "uq_soloq_snapshots_player_date" in names
