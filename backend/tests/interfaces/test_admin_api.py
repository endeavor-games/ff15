from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

import interfaces.api.routers.admin as admin_router
from interfaces.api.main import app
from src.shared_kernel.config import Settings

pytestmark = pytest.mark.db
client = TestClient(app)

_TOKEN = "test-admin-secret"
AUTH_HEADER = {"X-Admin-Token": _TOKEN}


@pytest.fixture(autouse=True)
def _configured_admin_token(monkeypatch):
    monkeypatch.setattr(
        admin_router, "get_settings", lambda: Settings(admin_token=_TOKEN, _env_file=None)
    )


def test_admin_fails_closed_when_token_unset(monkeypatch):
    monkeypatch.setattr(
        admin_router, "get_settings", lambda: Settings(admin_token=None, _env_file=None)
    )
    res = client.get("/admin/config/rarity", headers={"X-Admin-Token": "qualquer-coisa"})
    assert res.status_code == 503


def test_admin_endpoints_require_token():
    res = client.get("/admin/config/rarity")
    assert res.status_code == 401
    assert "inválida" in res.json()["detail"].lower()


def test_admin_endpoints_reject_wrong_token():
    res = client.get("/admin/config/rarity", headers={"X-Admin-Token": "errado"})
    assert res.status_code == 401


def test_admin_rarity_get_and_put():
    res = client.get("/admin/config/rarity", headers=AUTH_HEADER)
    assert res.status_code == 200
    data = res.json()
    assert "normal" in data
    assert "challenger" in data
    assert data["normal"]["weight_bom"] == 65.0

    put_res = client.put(
        "/admin/config/rarity/normal",
        json={
            "weight_horrivel": 1.0,
            "weight_ruim": 10.0,
            "weight_mediano": 30.0,
            "weight_bom": 60.0,
            "weight_muito_bom": 40.0,
            "weight_lendario": 20.0,
        },
        headers=AUTH_HEADER,
    )
    assert put_res.status_code == 200
    updated = put_res.json()
    assert updated["weight_bom"] == 60.0


def test_admin_rating_get_and_put():
    res = client.get("/admin/config/rating", headers=AUTH_HEADER)
    assert res.status_code == 200
    data = res.json()
    assert data["anchor_ovr"] == 70.0
    assert data["lck_multiplier"] == 1.05

    put_res = client.put(
        "/admin/config/rating",
        json={
            "anchor_ovr": 72.5,
            "spread_scale": 60.0,
            "lck_multiplier": 1.10,
            "lpl_multiplier": 0.98,
            "lec_multiplier": 0.80,
            "lcs_multiplier": 0.68,
            "cblol_multiplier": 0.58,
            "max_accolade_bonus": 2.0,
        },
        headers=AUTH_HEADER,
    )
    assert put_res.status_code == 200
    assert put_res.json()["anchor_ovr"] == 72.5


def test_admin_reset_config():
    res = client.post("/admin/config/reset", headers=AUTH_HEADER)
    assert res.status_code == 200
    rating = client.get("/admin/config/rating", headers=AUTH_HEADER).json()
    assert rating["anchor_ovr"] == 70.0


def test_admin_recompute_triggers():
    res_cards = client.post("/admin/recompute/cards", headers=AUTH_HEADER)
    assert res_cards.status_code == 200
    assert res_cards.json()["status"] == "success"
    assert "recomputed" in res_cards.json()

    res_ratings = client.post("/admin/recompute/ratings", headers=AUTH_HEADER)
    assert res_ratings.status_code == 200
    assert res_ratings.json()["status"] == "success"
    assert "recomputed" in res_ratings.json()
