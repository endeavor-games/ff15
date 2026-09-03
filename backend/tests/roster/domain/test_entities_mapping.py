from sqlalchemy import inspect

from src.roster.domain import entities as e
from src.shared_kernel.database import Base


def test_all_roster_tables_registered():
    tables = set(Base.metadata.tables)
    assert {"regions", "leagues", "seasons", "teams", "team_seasons", "players"} <= tables


def test_season_columns_and_fk():
    t = e.Season.__table__
    assert t.name == "seasons"
    assert {c.name for c in t.columns} == {
        "id", "league_id", "year", "split_name", "patch_start",
        "patch_end", "start_date", "end_date", "created_at",
    }
    assert any(fk.column.table.name == "leagues" for fk in t.c.league_id.foreign_keys)
    assert t.c.end_date.nullable is True


def test_team_seasons_unique_and_optional_standing():
    t = e.TeamSeason.__table__
    assert t.c.final_standing.nullable is True
    uniques = {tuple(sorted(c.name for c in con.columns))
               for con in t.constraints if con.__class__.__name__ == "UniqueConstraint"}
    assert ("season_id", "team_id") in uniques


def test_player_primary_role_uses_shared_role_enum():
    col = e.Player.__table__.c.primary_role
    assert col.type.name == "role_type"
    assert col.nullable is True


def test_region_relationship_navigable_on_league():
    assert set(inspect(e.League).relationships.keys()) == {"region"}
