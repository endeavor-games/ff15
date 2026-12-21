import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

import interfaces.api.routers.admin as admin_router
from interfaces.api.deps import get_session
from interfaces.api.main import app
from scripts.seed.config import SeedConfig
from scripts.seed.generate import generate
from scripts.seed.load import load
from src.roster.domain.entities import TeamSeason
from src.shared_kernel.config import Settings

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
    load(db_session, generate(SeedConfig(regions=("KR",), seasons_per_league=1,
                                         teams_per_season=10, import_rate=0.0)))
    db_session.flush()
    return db_session.scalar(select(TeamSeason.season_id).limit(1))


@pytest.fixture
def small_season_id(db_session):
    load(db_session, generate(SeedConfig(regions=("KR",), seasons_per_league=1,
                                         teams_per_season=5, import_rate=0.0)))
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

    # finding 3: a letra do grupo bate entre POST e GET (mesma regra de rótulo).
    def _ids(rows):
        return {s["team_season_id"] for s in rows}
    for g in ("A", "B"):
        assert _ids(body["groups"][g]) == _ids(r2.json()["groups"][g])

    r3 = client.get(f"/leagues/{season_id}/bracket")
    assert r3.status_code == 200
    assert r3.json()["champion_team_season_id"] == champ
    assert len(r3.json()["ties"]) == 5


def test_simulate_conflict_without_force(client, season_id):
    client.post(f"/leagues/{season_id}/simulate", json={"seed": 1})
    r = client.post(f"/leagues/{season_id}/simulate", json={"seed": 1})
    assert r.status_code == 409


def test_force_requires_admin_token(client, season_id, monkeypatch):
    monkeypatch.setattr(
        admin_router, "get_settings", lambda: Settings(admin_token="segredo", _env_file=None)
    )
    url = f"/leagues/{season_id}/simulate?force=true"
    client.post(f"/leagues/{season_id}/simulate", json={"seed": 1})
    assert client.post(url, json={"seed": 1}).status_code == 401
    assert client.post(url, json={"seed": 1}, headers={"X-Admin-Token": "errado"}).status_code == 401
    r = client.post(url, json={"seed": 1}, headers={"X-Admin-Token": "segredo"})
    assert r.status_code == 200


def test_standings_404_before_run(client, season_id):
    assert client.get(f"/leagues/{season_id}/standings").status_code == 404


def test_simulate_unknown_season_404(client):
    assert client.post("/leagues/999999/simulate", json={"seed": 1}).status_code == 404


def test_simulate_negative_seed_422(client, season_id):
    # spec §9: seed inválida → 422 (Pydantic), não 500 de np.random.default_rng.
    r = client.post(f"/leagues/{season_id}/simulate", json={"seed": -1})
    assert r.status_code == 422
    r2 = client.post(f"/leagues/{season_id}/simulate", json={"seed": 2**63})
    assert r2.status_code == 422


def test_simulate_invalid_league_size_422(client, small_season_id):
    # 5 team_seasons → InvalidLeagueSize → 422 com body {n_teams, reason}.
    r = client.post(f"/leagues/{small_season_id}/simulate", json={"seed": 1})
    assert r.status_code == 422, r.text
    detail = r.json()["detail"]
    assert detail["n_teams"] == 5
    assert isinstance(detail["reason"], str) and detail["reason"]
