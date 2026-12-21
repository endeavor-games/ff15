from __future__ import annotations

from uuid import uuid4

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
    yield TestClient(app, headers={"X-Player-Id": str(uuid4())})
    app.dependency_overrides.clear()


def test_full_draft_flow(client):
    r = client.post("/runs", json={"seed": 15})
    assert r.status_code == 200
    run = r.json()
    assert run["status"] == "DRAFTING"
    assert run["rerolls_remaining"] == 3
    assert run["round"] == 1
    assert run["hand"] is not None and len(run["hand"]) == 5
    assert "country" in run["hand"][0]
    assert len(run["slots"]) == 5
    assert all(s["picked"] is None for s in run["slots"])
    rid = run["id"]

    # Global reroll
    hand_before = [c["player_season_id"] for c in run["hand"]]
    r = client.post(f"/runs/{rid}/reroll")
    assert r.status_code == 200
    run = r.json()
    assert run["rerolls_remaining"] == 2
    assert run["hand"] is not None and len(run["hand"]) == 5
    hand_after = [c["player_season_id"] for c in run["hand"]]
    assert hand_after != hand_before

    # Draft 5 rounds
    for _ in range(5):
        assert run["hand"] is not None and len(run["hand"]) > 0
        pick_id = run["hand"][0]["player_season_id"]
        r = client.post(f"/runs/{rid}/pick", json={"player_season_id": pick_id})
        assert r.status_code == 200
        run = r.json()

    assert run["status"] == "ROSTER_LOCKED"
    assert run["hand"] is None
    assert all(s["picked"] is not None for s in run["slots"])


def test_errors(client):
    assert client.get("/runs/999999").status_code == 404
    assert client.post("/runs/999999/pick", json={"player_season_id": 1}).status_code == 404
    assert client.post("/runs/999999/reroll").status_code == 404

    rid = client.post("/runs", json={}).json()["id"]

    # 422 picking card not in hand
    assert client.post(f"/runs/{rid}/pick", json={"player_season_id": 999999}).status_code == 422

    # 422 invalid seed
    assert client.post("/runs", json={"seed": -1}).status_code == 422

    # Exhaust rerolls then 409
    assert client.post(f"/runs/{rid}/reroll").status_code == 200
    assert client.post(f"/runs/{rid}/reroll").status_code == 200
    assert client.post(f"/runs/{rid}/reroll").status_code == 200
    assert client.post(f"/runs/{rid}/reroll").status_code == 409

    # Complete draft to lock roster
    run = client.get(f"/runs/{rid}").json()
    for _ in range(5):
        assert run["hand"] is not None
        pick_id = run["hand"][0]["player_season_id"]
        run = client.post(f"/runs/{rid}/pick", json={"player_season_id": pick_id}).json()

    assert run["status"] == "ROSTER_LOCKED"

    # 409 picking on locked run
    assert client.post(f"/runs/{rid}/pick", json={"player_season_id": 1}).status_code == 409

    # 409 rerolling on locked run
    assert client.post(f"/runs/{rid}/reroll").status_code == 409


def test_cors_headers(client):
    r = client.options(
        "/runs",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert r.status_code == 200
    assert r.headers.get("access-control-allow-origin") == "http://localhost:3000"

    r = client.get("/health", headers={"Origin": "http://localhost:3000"})
    assert r.status_code == 200
    assert r.headers.get("access-control-allow-origin") == "http://localhost:3000"


def test_new_run_abandons_previous(client):
    a = client.post("/runs", json={"seed": 1}).json()["id"]
    client.post("/runs", json={"seed": 2})
    assert client.get(f"/runs/{a}").json()["status"] == "ABANDONED"


def test_list_runs(client):
    client.post("/runs", json={"seed": 1})
    client.post("/runs", json={"seed": 2})
    runs = client.get("/runs").json()
    assert len(runs) >= 2 and "created_at" in runs[0]


def test_deprecated_slot_endpoints(client):
    r = client.post("/runs", json={"seed": 15})
    rid = r.json()["id"]
    r = client.post(f"/runs/{rid}/slots/TOP/reroll")
    assert r.status_code == 200
    assert r.json()["rerolls_remaining"] == 2

    run = r.json()
    top_card = next(c for c in run["hand"] if c["role"] == "TOP")
    r = client.post(f"/runs/{rid}/slots/TOP/pick", json={"player_season_id": top_card["player_season_id"]})
    assert r.status_code == 200
    run = r.json()
    top_slot = next(s for s in run["slots"] if s["role"] == "TOP")
    assert top_slot["picked"]["player_season_id"] == top_card["player_season_id"]


def test_challenger_draft_hides_overall_until_roster_locked(client):
    r = client.post("/runs", json={"seed": 42, "difficulty": "challenger"})
    assert r.status_code == 200
    run = r.json()
    assert run["difficulty"] == "challenger"
    assert run["status"] == "DRAFTING"
    assert len(run["hand"]) == 5
    # Overall and cohort must be strictly None / 0 during drafting
    for card in run["hand"]:
        assert card["overall"] is None
        assert card["cohort_size"] == 0
        assert card["handle"]
        assert card["role"]

    rid = run["id"]
    # Pick 5 cards to reach ROSTER_LOCKED
    for _ in range(5):
        pick_id = run["hand"][0]["player_season_id"]
        r = client.post(f"/runs/{rid}/pick", json={"player_season_id": pick_id})
        assert r.status_code == 200
        run = r.json()

    assert run["status"] == "ROSTER_LOCKED"
    # Overalls are now revealed!
    for slot in run["slots"]:
        assert slot["picked"] is not None
        assert isinstance(slot["picked"]["overall"], (int, float))
        assert slot["picked"]["overall"] > 0



def _draft_five(client, **body):
    run = client.post("/runs", json={"seed": 15, **body}).json()
    for _ in range(5):
        assert run["team"] is None
        pick = run["hand"][0]["player_season_id"]
        run = client.post(f"/runs/{run['id']}/pick", json={"player_season_id": pick}).json()
    return run


def test_card_has_league(client):
    card = client.post("/runs", json={"seed": 15}).json()["hand"][0]
    names = {s["league"] for s in client.get("/roster/seasons").json()}
    assert card["league"] in names


@pytest.mark.parametrize("difficulty", ["normal", "challenger"])
def test_team_rating_and_chemistry_appear_when_roster_is_locked(client, difficulty):
    run = _draft_five(client, difficulty=difficulty)
    overalls = sorted((s["picked"]["overall"] for s in run["slots"]), reverse=True)
    # os dois melhores valem metade da nota do time
    expected = sum(overalls[:2]) * 0.25 + sum(overalls[2:]) * 0.5 / 3
    assert run["team"]["overall"] == pytest.approx(expected, abs=0.06)
    assert 25 <= run["team"]["chemistry"] <= 100
    assert client.get(f"/runs/{run['id']}").json()["team"] == run["team"]
