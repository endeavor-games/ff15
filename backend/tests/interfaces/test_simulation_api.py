import datetime as dt

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from interfaces.api.deps import get_session
from interfaces.api.main import app
from src.competition.domain.entities import Match
from src.performance.domain.entities import PlayerSeasonProfile
from src.roster.domain.entities import League, Player, Region, Season, Team, TeamSeason
from src.shared_kernel.value_objects import Role

pytestmark = pytest.mark.db

_ROLES = (Role.TOP, Role.JUNGLE, Role.MID, Role.ADC, Role.SUPPORT)
_UTC = dt.UTC


@pytest.fixture
def client(db_session):
    app.dependency_overrides[get_session] = lambda: db_session
    yield TestClient(app)
    app.dependency_overrides.clear()


def _m(i):
    return dict(kda=3.0 + i * 0.2, cs_per_min=8.0, gold_share=0.2, kill_participation=0.6,
               damage_share=0.2, vision_score_per_min=1.0, consistency_score=70.0)


@pytest.fixture
def two_full_teams(db_session):
    kr = Region(name="Korea", code="KR")
    db_session.add(kr)
    db_session.flush()
    league = League(region_id=kr.id, name="LCK", tier=1)
    db_session.add(league)
    db_session.flush()
    season = Season(league_id=league.id, year=2024, split_name="Spring",
                    patch_start="14.1", patch_end="14.8", start_date=dt.date(2024, 1, 15))
    db_session.add(season)
    db_session.flush()
    ids = {}
    for code, bump in (("T1", 3), ("GEN", 0)):
        t = Team(name=code, short_code=code, region_id=kr.id)
        db_session.add(t)
        db_session.flush()
        ts = TeamSeason(team_id=t.id, season_id=season.id)
        db_session.add(ts)
        db_session.flush()
        for i, role in enumerate(_ROLES):
            p = Player(handle=f"{code}-{role.value}", country="KR", home_region_id=kr.id)
            db_session.add(p)
            db_session.flush()
            db_session.add(PlayerSeasonProfile(
                player_id=p.id, team_season_id=ts.id, role=role, games_played=18,
                created_at=dt.datetime(2024, 1, 20, tzinfo=_UTC), **_m(i + bump)))
        ids[code] = ts.id
    db_session.flush()
    return ids


def test_simulate_persists_and_returns_narrative(client, db_session, two_full_teams):
    r = client.post("/simulation/matches", json={
        "team_season_a_id": two_full_teams["T1"],
        "team_season_b_id": two_full_teams["GEN"],
        "match_format": "BO5", "seed": 7,
    })
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["match_id"] > 0
    assert body["seed"] == 7
    assert body["winner_team_season_id"] in (two_full_teams["T1"], two_full_teams["GEN"])
    assert len(body["narrative_log"]) == len(body["games"]) + 1
    assert [g["game_number"] for g in body["games_narrative"]] == [
        g["game_number"] for g in body["games"]
    ]
    assert [a["phase"] for a in body["games_narrative"][0]["acts"]] == ["early", "mid", "late"]
    assert len(body["rosters"]["a"]) == len(body["rosters"]["b"]) == 5
    assert set(body["rosters"]["a"][0]) == {"role", "handle", "team", "year"}
    assert body["games_narrative"][0]["timeline"][-1]["kind"] == "nexus"
    assert body["narrative_log"][-1].startswith("Série:")
    assert db_session.scalar(select(func.count()).select_from(Match)) == 1


def test_same_seed_is_deterministic(client, two_full_teams):
    payload = {
        "team_season_a_id": two_full_teams["T1"],
        "team_season_b_id": two_full_teams["GEN"],
        "match_format": "BO5", "seed": 99,
    }
    w1 = client.post("/simulation/matches", json=payload).json()["winner_team_season_id"]
    w2 = client.post("/simulation/matches", json=payload).json()["winner_team_season_id"]
    assert w1 == w2


def test_unknown_team_season_404(client, two_full_teams):
    r = client.post("/simulation/matches", json={
        "team_season_a_id": two_full_teams["T1"], "team_season_b_id": 999999,
        "match_format": "BO1",
    })
    assert r.status_code == 404


def test_same_team_422(client, two_full_teams):
    r = client.post("/simulation/matches", json={
        "team_season_a_id": two_full_teams["T1"], "team_season_b_id": two_full_teams["T1"],
        "match_format": "BO1",
    })
    assert r.status_code == 422


def test_incomplete_roster_422(client, db_session, two_full_teams):
    from sqlalchemy import delete
    db_session.execute(
        delete(PlayerSeasonProfile).where(
            PlayerSeasonProfile.team_season_id == two_full_teams["GEN"],
            PlayerSeasonProfile.role == Role.SUPPORT,
        )
    )
    db_session.flush()
    r = client.post("/simulation/matches", json={
        "team_season_a_id": two_full_teams["T1"], "team_season_b_id": two_full_teams["GEN"],
        "match_format": "BO1", "seed": 1,
    })
    assert r.status_code == 422
    assert r.json()["detail"] == {"missing_roles": ["SUPPORT"]}


@pytest.mark.parametrize("seed", [-1, 2**63])
def test_seed_out_of_range_422(client, two_full_teams, seed):
    r = client.post("/simulation/matches", json={
        "team_season_a_id": two_full_teams["T1"], "team_season_b_id": two_full_teams["GEN"],
        "match_format": "BO1", "seed": seed,
    })
    assert r.status_code == 422
