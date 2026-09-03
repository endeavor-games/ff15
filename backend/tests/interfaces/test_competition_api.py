import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from interfaces.api.deps import get_session
from interfaces.api.main import app
from scripts.seed.config import SeedConfig
from scripts.seed.generate import generate
from scripts.seed.load import load
from src.roster.domain.entities import TeamSeason

pytestmark = pytest.mark.db


@pytest.fixture
def client(db_session):
    app.dependency_overrides[get_session] = lambda: db_session
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def season_id(db_session):
    # import_rate=0.0: com uma única região o gerador não consegue sortear uma
    # região de origem distinta para imports (rng.choice sobre lista vazia).
    load(db_session, generate(SeedConfig(regions=("LCK",), seasons_per_league=1,
                                         teams_per_season=10, import_rate=0.0)))
    db_session.flush()
    return db_session.scalar(select(TeamSeason.season_id).limit(1))


def test_simulate_then_read(client, season_id):
    r = client.post(f"/leagues/{season_id}/simulate", json={"seed": 42})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["seed"] == 42
    assert body["final_standings"][0]["standing"] == 1
    champ = body["champion_team_season_id"]

    r2 = client.get(f"/leagues/{season_id}/standings")
    assert r2.status_code == 200
    assert len(r2.json()["groups"]["A"]) == 5

    r3 = client.get(f"/leagues/{season_id}/bracket")
    assert r3.status_code == 200
    assert r3.json()["champion_team_season_id"] == champ
    assert len(r3.json()["ties"]) == 5


def test_simulate_conflict_without_force(client, season_id):
    client.post(f"/leagues/{season_id}/simulate", json={"seed": 1})
    r = client.post(f"/leagues/{season_id}/simulate", json={"seed": 1})
    assert r.status_code == 409
    r2 = client.post(f"/leagues/{season_id}/simulate?force=true", json={"seed": 1})
    assert r2.status_code == 200


def test_standings_404_before_run(client, season_id):
    assert client.get(f"/leagues/{season_id}/standings").status_code == 404


def test_simulate_unknown_season_404(client):
    assert client.post("/leagues/999999/simulate", json={"seed": 1}).status_code == 404
