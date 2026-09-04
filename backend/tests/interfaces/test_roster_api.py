import datetime as dt

import pytest
from fastapi.testclient import TestClient

from interfaces.api.deps import get_session
from interfaces.api.main import app
from src.roster.domain.entities import League, Region, Season, Team, TeamSeason


def test_health_still_ok():
    """/health não toca o banco — roda sob `pytest -m "not db"`."""
    assert TestClient(app).get("/health").json() == {"status": "ok"}


@pytest.fixture
def client(db_session):
    app.dependency_overrides[get_session] = lambda: db_session
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.mark.db
def test_seasons_endpoint_returns_seed_rows(client, db_session):
    region = Region(name="Korea", code="KR")
    db_session.add(region)
    db_session.flush()
    league = League(region_id=region.id, name="LCK", tier=1)
    db_session.add(league)
    db_session.flush()
    season = Season(
        league_id=league.id, year=2024, split_name="Spring",
        patch_start="14.1", patch_end="14.8", start_date=dt.date(2024, 1, 15),
    )
    db_session.add(season)
    db_session.flush()

    resp = client.get("/roster/seasons")
    assert resp.status_code == 200
    body = resp.json()

    # Robusto a linhas de seed já commitadas: localiza a season criada por id.
    row = next((r for r in body if r["id"] == season.id), None)
    assert row is not None
    assert row["year"] == 2024
    assert row["split_name"] == "Spring"
    assert row["league"] == "LCK"
    assert row["region"] == "KR"


@pytest.mark.db
def test_team_seasons_endpoint_returns_rows(client, db_session):
    region = Region(name="Brazil", code="BR")
    db_session.add(region)
    db_session.flush()
    league = League(region_id=region.id, name="CBLOL", tier=1)
    db_session.add(league)
    db_session.flush()
    season = Season(
        league_id=league.id, year=2024, split_name="Split 1",
        patch_start="14.1", patch_end="14.8", start_date=dt.date(2024, 1, 15),
    )
    team = Team(name="LOUD", short_code="LLL", region_id=region.id)
    db_session.add_all([season, team])
    db_session.flush()
    ts = TeamSeason(team_id=team.id, season_id=season.id)
    db_session.add(ts)
    db_session.flush()

    resp = client.get("/roster/team-seasons")
    assert resp.status_code == 200
    body = resp.json()

    row = next((r for r in body if r["id"] == ts.id), None)
    assert row is not None
    assert row["team_id"] == team.id
    assert row["team_name"] == "LOUD"
    assert row["team_acronym"] == "LLL"
    assert row["season_id"] == season.id
    assert "CBLOL 2024 Split 1" in row["season_name"]

