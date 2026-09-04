from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from interfaces.api.deps import get_session
from interfaces.api.main import app
from scripts.recompute_card_overalls.__main__ import run as recompute_cards
from scripts.seed.config import SeedConfig
from scripts.seed.generate import generate
from scripts.seed.load import load

pytestmark = pytest.mark.db

SMALL = SeedConfig(regions=("KR", "EU"), seasons_per_league=2, teams_per_season=3,
                   champions=6, pro_pool_size=3, rng_seed=7)


@pytest.fixture
def client(db_session):
    load(db_session, generate(SMALL))
    db_session.flush()
    recompute_cards(db_session, None)
    db_session.flush()
    app.dependency_overrides[get_session] = lambda: db_session
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_full_draft_flow(client):
    r = client.post("/runs", json={"seed": 15})
    assert r.status_code == 200
    run = r.json()
    assert run["status"] == "DRAFTING"
    assert run["rerolls_remaining"] == 3
    assert len(run["slots"]) == 5
    rid = run["id"]

    # re-roll TOP
    r = client.post(f"/runs/{rid}/slots/TOP/reroll")
    assert r.status_code == 200
    assert r.json()["rerolls_remaining"] == 2

    # draftar os 5
    run = client.get(f"/runs/{rid}").json()
    for slot in run["slots"]:
        pid = slot["pack"][0]["player_season_id"]
        r = client.post(f"/runs/{rid}/slots/{slot['role']}/pick",
                        json={"player_season_id": pid})
        assert r.status_code == 200
        run = r.json()
    assert run["status"] == "ROSTER_LOCKED"


def test_errors(client):
    assert client.get("/runs/999999").status_code == 404
    rid = client.post("/runs", json={}).json()["id"]
    assert client.post(f"/runs/{rid}/slots/TOP/pick",
                       json={"player_season_id": 999999}).status_code == 422
    assert client.post(f"/runs/{rid}/slots/NOTAROLE/reroll").status_code == 422
    assert client.post("/runs", json={"seed": -1}).status_code == 422

    # 409 — slot já escolhido não pode ser re-pick nem re-roll
    run = client.get(f"/runs/{rid}").json()
    top = next(s for s in run["slots"] if s["role"] == "TOP")
    pid = top["pack"][0]["player_season_id"]
    assert client.post(f"/runs/{rid}/slots/TOP/pick",
                       json={"player_season_id": pid}).status_code == 200
    assert client.post(f"/runs/{rid}/slots/TOP/pick",
                       json={"player_season_id": pid}).status_code == 409
    assert client.post(f"/runs/{rid}/slots/TOP/reroll").status_code == 409


def test_new_run_abandons_previous(client):
    a = client.post("/runs", json={"seed": 1}).json()["id"]
    client.post("/runs", json={"seed": 2})
    assert client.get(f"/runs/{a}").json()["status"] == "ABANDONED"


def test_list_runs(client):
    client.post("/runs", json={"seed": 1})
    client.post("/runs", json={"seed": 2})
    runs = client.get("/runs").json()
    assert len(runs) >= 2 and "created_at" in runs[0]
