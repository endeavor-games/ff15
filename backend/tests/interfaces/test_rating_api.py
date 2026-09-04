import datetime as dt

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from interfaces.api.deps import get_session
from interfaces.api.main import app
from scripts.recompute_card_overalls.__main__ import run
from scripts.seed.config import SeedConfig
from scripts.seed.generate import generate
from scripts.seed.load import load
from src.performance.domain.entities import PlayerSeasonProfile
from src.roster.domain.entities import League, Player, Region, Season, Team, TeamSeason
from src.shared_kernel.value_objects import Role

SMALL = SeedConfig(regions=("KR", "EU"), seasons_per_league=2, teams_per_season=3,
                   champions=6, pro_pool_size=3, rng_seed=7)

pytestmark = pytest.mark.db

_UTC = dt.timezone.utc
_ROLES = (Role.TOP, Role.JUNGLE, Role.MID, Role.ADC, Role.SUPPORT)


@pytest.fixture
def client(db_session):
    app.dependency_overrides[get_session] = lambda: db_session
    yield TestClient(app)
    app.dependency_overrides.clear()


def _metrics(i):
    return dict(
        kda=3.0 + i * 0.1, cs_per_min=8.0, gold_share=0.2, kill_participation=0.6,
        damage_share=0.2, vision_score_per_min=1.0, consistency_score=70.0,
    )


@pytest.fixture
def season_with_two_teams(db_session):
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
    made = {}
    for label in ("A", "B"):
        team = Team(name=f"Team {label}", short_code=label, region_id=kr.id)
        db_session.add(team)
        db_session.flush()
        ts = TeamSeason(team_id=team.id, season_id=season.id)
        db_session.add(ts)
        db_session.flush()
        for i, role in enumerate(_ROLES):
            p = Player(handle=f"{label}-{role.value}", home_region_id=kr.id)
            db_session.add(p)
            db_session.flush()
            db_session.add(PlayerSeasonProfile(
                player_id=p.id, team_season_id=ts.id, role=role, games_played=18,
                created_at=dt.datetime(2024, 1, 20, tzinfo=_UTC), **_metrics(i)))
        made[label] = ts.id
    db_session.flush()
    return {"season_id": season.id, "region_id": kr.id, "ts_a": made["A"], "ts_b": made["B"]}


def test_get_computes_then_serves_cache(client, db_session, season_with_two_teams):
    ts_a = season_with_two_teams["ts_a"]

    r1 = client.get(f"/rating/team-seasons/{ts_a}")
    assert r1.status_code == 200
    body = r1.json()
    assert body["from_cache"] is False
    assert set(body["role_overalls"]) == {r.value for r in _ROLES}
    assert 0.0 <= body["geral"] <= 100.0

    r2 = client.get(f"/rating/team-seasons/{ts_a}")
    assert r2.json()["from_cache"] is True


def test_get_recomputes_after_newer_player_season(client, db_session, season_with_two_teams):
    ts_a = season_with_two_teams["ts_a"]
    client.get(f"/rating/team-seasons/{ts_a}")  # popula cache

    # nova player_season na season, mais nova que o watermark cacheado
    extra = Player(handle="rookie", home_region_id=season_with_two_teams["region_id"])
    db_session.add(extra)
    db_session.flush()
    db_session.add(PlayerSeasonProfile(
        player_id=extra.id, team_season_id=season_with_two_teams["ts_b"], role=Role.TOP,
        games_played=1, created_at=dt.datetime(2024, 9, 9, tzinfo=_UTC), **_metrics(9)))
    db_session.flush()

    assert client.get(f"/rating/team-seasons/{ts_a}").json()["from_cache"] is False


def test_get_unknown_team_season_404(client, season_with_two_teams):
    assert client.get("/rating/team-seasons/999999").status_code == 404


def test_get_incomplete_roster_422(client, db_session, season_with_two_teams):
    # team_season só com 4 roles
    kr_id = season_with_two_teams["region_id"]
    team = Team(name="Team C", short_code="C", region_id=kr_id)
    db_session.add(team)
    db_session.flush()
    ts = TeamSeason(team_id=team.id, season_id=season_with_two_teams["season_id"])
    db_session.add(ts)
    db_session.flush()
    for i, role in enumerate(_ROLES[:4]):
        p = Player(handle=f"C-{role.value}", home_region_id=kr_id)
        db_session.add(p)
        db_session.flush()
        db_session.add(PlayerSeasonProfile(
            player_id=p.id, team_season_id=ts.id, role=role, games_played=18,
            created_at=dt.datetime(2024, 1, 20, tzinfo=_UTC), **_metrics(i)))
    db_session.flush()

    r = client.get(f"/rating/team-seasons/{ts.id}")
    assert r.status_code == 422
    assert r.json()["detail"] == {"missing_roles": ["SUPPORT"]}


def test_get_empty_cohort_422(client, db_session, season_with_two_teams, monkeypatch):
    # list_for_cohort retorna [] -> router mapeia EmptyCohort para 422 com detalhe empty_cohort_role
    from src.performance.infrastructure.sqlalchemy.player_season_repository import (
        SqlAlchemyPlayerSeasonRepository,
    )
    monkeypatch.setattr(
        SqlAlchemyPlayerSeasonRepository,
        "list_for_cohort",
        lambda self, *a, **k: [],
    )

    r = client.get(f"/rating/team-seasons/{season_with_two_teams['ts_a']}")
    assert r.status_code == 422
    assert r.json()["detail"] == {"empty_cohort_role": "TOP"}


def test_recompute_no_body_defaults_to_all(client, season_with_two_teams):
    r = client.post("/rating/recompute")
    assert r.status_code == 200
    assert r.json()["recomputed"] >= 2


def test_recompute_by_season(client, season_with_two_teams):
    r = client.post("/rating/recompute", json={"season_id": season_with_two_teams["season_id"]})
    assert r.status_code == 200
    assert r.json()["recomputed"] == 2
    assert r.json()["skipped"] == []


def test_recompute_all(client, season_with_two_teams):
    r = client.post("/rating/recompute", json={})
    assert r.status_code == 200
    assert r.json()["recomputed"] >= 2


def test_get_card_overall_200(client, db_session):
    load(db_session, generate(SMALL))
    db_session.flush()
    run(db_session, None)
    ps = db_session.scalars(
        select(PlayerSeasonProfile).order_by(PlayerSeasonProfile.id)
    ).first()

    r = client.get(f"/rating/cards/{ps.id}")
    assert r.status_code == 200
    body = r.json()
    assert body["player_season_id"] == ps.id
    assert 0.0 <= body["overall"] <= 100.0
    assert body["role"] == ps.role.value
    assert body["cohort_size"] > 0


def test_get_card_overall_404_unknown(client):
    assert client.get("/rating/cards/999999").status_code == 404


def test_get_card_overall_409_unrated(client, db_session):
    load(db_session, generate(SMALL))
    db_session.flush()
    ps = db_session.scalars(
        select(PlayerSeasonProfile).order_by(PlayerSeasonProfile.id)
    ).first()

    r = client.get(f"/rating/cards/{ps.id}")
    assert r.status_code == 409
