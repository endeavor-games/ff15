"""Testes de integração da API do Torneio da Run."""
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

# Configuração com times suficientes para sortear adversários
SMALL = SeedConfig(
    regions=("KR", "EU", "SA"),
    seasons_per_league=2,
    teams_per_season=4,
    champions=6,
    pro_pool_size=4,
    rng_seed=42,
)


@pytest.fixture
def client(db_session):
    load(db_session, generate(SMALL))
    db_session.flush()
    recompute_cards(db_session, None)
    db_session.flush()
    app.dependency_overrides[get_session] = lambda: db_session
    yield TestClient(app, headers={"X-Player-Id": str(uuid4())})
    app.dependency_overrides.clear()


def _complete_draft_to_locked(client: TestClient) -> int:
    r = client.post("/runs", json={"seed": 100})
    assert r.status_code == 200
    run = r.json()
    rid = run["id"]

    for _ in range(5):
        pick_id = run["hand"][0]["player_season_id"]
        r = client.post(f"/runs/{rid}/pick", json={"player_season_id": pick_id})
        assert r.status_code == 200
        run = r.json()

    assert run["status"] == "ROSTER_LOCKED"
    return rid


def test_tournament_full_lifecycle_api(client):
    rid = _complete_draft_to_locked(client)

    # 1. Iniciar o Torneio
    r = client.post(f"/runs/{rid}/tournament/start")
    assert r.status_code == 200
    t_data = r.json()
    assert t_data["run_id"] == rid
    assert t_data["current_phase"] == "GROUPS"
    assert t_data["current_round"] == 1

    state = t_data["state_data"]
    assert len(state["teams"]) == 8
    user_team = next(t for t in state["teams"] if t["is_user"])
    assert user_team["id"] == 0
    assert user_team["name"] == "Seu Time"
    team = client.get(f"/runs/{rid}").json()["team"]
    assert team == {"overall": user_team["overall"], "chemistry": user_team["chemistry"]}
    assert len(state["matches"]) == 12
    assert len(state["standings"]["A"]) == 4
    assert len(state["standings"]["B"]) == 4

    # 2. Consultar Torneio
    r = client.get(f"/runs/{rid}/tournament")
    assert r.status_code == 200
    assert r.json()["id"] == t_data["id"]

    # 3. Rodada 1 de Grupos
    r = client.post(f"/runs/{rid}/tournament/play-round")
    assert r.status_code == 200
    play_1 = r.json()
    assert play_1["tournament"]["current_round"] == 2
    assert play_1["last_user_match"] is not None
    assert play_1["last_user_match"]["round_num"] == 1
    assert play_1["last_user_match"]["played"] is True

    # 4. Rodada 2 de Grupos
    r = client.post(f"/runs/{rid}/tournament/play-round")
    assert r.status_code == 200
    play_2 = r.json()
    assert play_2["tournament"]["current_round"] == 3
    assert play_2["last_user_match"]["round_num"] == 2

    # 5. Rodada 3 de Grupos (ao fim, avança para Quartas de Final)
    r = client.post(f"/runs/{rid}/tournament/play-round")
    assert r.status_code == 200
    play_3 = r.json()
    assert play_3["tournament"]["current_phase"] == "QUARTERS"
    assert play_3["tournament"]["current_round"] == 1
    # Verifica que as 4 partidas de quartas foram geradas
    qf_matches = [
        m for m in play_3["tournament"]["state_data"]["matches"] if m["phase"] == "QUARTERS"
    ]
    assert len(qf_matches) == 4

    # Run status deve ser TOURNAMENT_PLAYOFFS
    run_status = client.get(f"/runs/{rid}").json()["status"]
    assert run_status == "TOURNAMENT_PLAYOFFS"

    # 6. Quartas de Final -> Semifinais
    r = client.post(f"/runs/{rid}/tournament/play-round")
    assert r.status_code == 200
    play_qf = r.json()
    assert play_qf["tournament"]["current_phase"] == "SEMIS"

    # 7. Semifinais -> Final
    r = client.post(f"/runs/{rid}/tournament/play-round")
    assert r.status_code == 200
    play_sf = r.json()
    assert play_sf["tournament"]["current_phase"] == "FINALS"

    # 8. Grande Final -> Conclusão do Torneio
    r = client.post(f"/runs/{rid}/tournament/play-round")
    assert r.status_code == 200
    play_final = r.json()
    assert play_final["tournament"]["current_phase"] == "COMPLETED"
    final_state = play_final["tournament"]["state_data"]
    assert final_state["champion_id"] is not None
    assert final_state["user_final_rank"] is not None

    # Run status agora é COMPLETED
    run_status_final = client.get(f"/runs/{rid}").json()["status"]
    assert run_status_final == "COMPLETED"

    # 9. Tentar jogar novamente após conclusão -> 409
    r = client.post(f"/runs/{rid}/tournament/play-round")
    assert r.status_code == 409


def test_tournament_api_errors(client):
    # 404 em run não existente
    assert client.post("/runs/999999/tournament/start").status_code == 404
    assert client.get("/runs/999999/tournament").status_code == 404
    assert client.post("/runs/999999/tournament/play-round").status_code == 404

    # Run em estado DRAFTING não pode iniciar torneio -> 409
    r = client.post("/runs", json={"seed": 1})
    rid = r.json()["id"]
    assert client.post(f"/runs/{rid}/tournament/start").status_code == 409

    # Completar o draft
    run = r.json()
    for _ in range(5):
        pick_id = run["hand"][0]["player_season_id"]
        run = client.post(f"/runs/{rid}/pick", json={"player_season_id": pick_id}).json()

    # Iniciar com sucesso
    assert client.post(f"/runs/{rid}/tournament/start").status_code == 200

    # Iniciar novamente quando já existe -> 409
    assert client.post(f"/runs/{rid}/tournament/start").status_code == 409


def test_run_and_tournament_are_invisible_to_other_players(client):
    run_id = _complete_draft_to_locked(client)
    assert client.post(f"/runs/{run_id}/tournament/start").status_code == 200

    other = TestClient(app, headers={"X-Player-Id": str(uuid4())})
    assert other.get("/runs").json() == []
    assert other.get(f"/runs/{run_id}").status_code == 404
    assert other.get(f"/runs/{run_id}/tournament").status_code == 404
    assert other.post(f"/runs/{run_id}/tournament/start").status_code == 404
    assert other.post(f"/runs/{run_id}/tournament/play-round").status_code == 404
    assert client.get(f"/runs/{run_id}/tournament").status_code == 200


def test_new_draft_does_not_abandon_another_players_draft(client):
    mine = client.post("/runs", json={"seed": 1}).json()
    other = TestClient(app, headers={"X-Player-Id": str(uuid4())})
    assert other.post("/runs", json={"seed": 2}).status_code == 200

    card = mine["hand"][0]["player_season_id"]
    assert other.post(f"/runs/{mine['id']}/pick", json={"player_season_id": card}).status_code == 404
    assert other.post(f"/runs/{mine['id']}/reroll").status_code == 404
    assert client.post(f"/runs/{mine['id']}/pick", json={"player_season_id": card}).status_code == 200


def test_runs_require_a_valid_player_id(client):
    anonymous = TestClient(app)
    assert anonymous.get("/runs").status_code == 422
    assert anonymous.get("/runs", headers={"X-Player-Id": "1"}).status_code == 422
