from __future__ import annotations

import pytest
from sqlalchemy import func, select

from scripts.recompute_card_overalls.__main__ import run as recompute_cards
from scripts.seed.config import SeedConfig
from scripts.seed.generate import generate
from scripts.seed.load import load
from src.manager.application.ports import Card
from src.manager.infrastructure.sqlalchemy.card_pool_repo import SqlAlchemyCardPoolRepo
from src.performance.domain.entities import PlayerSeasonProfile
from src.rating.domain.entities import PlayerSeasonOverall
from src.roster.domain.entities import Player
from src.shared_kernel.value_objects import Role

pytestmark = pytest.mark.db

SMALL = SeedConfig(regions=("KR", "EU"), seasons_per_league=2, teams_per_season=3,
                   champions=6, pro_pool_size=3, rng_seed=7)


def _seed_and_rate(db_session):
    load(db_session, generate(SMALL))
    db_session.flush()
    recompute_cards(db_session, None)
    db_session.flush()


def test_pool_for_role_only_rated_cards(db_session):
    _seed_and_rate(db_session)
    repo = SqlAlchemyCardPoolRepo(db_session)
    mids = repo.pool_for_role(Role.MID)

    rated_mid = db_session.scalar(
        select(func.count()).select_from(PlayerSeasonProfile)
        .join(PlayerSeasonOverall,
              PlayerSeasonOverall.player_season_id == PlayerSeasonProfile.id)
        .where(PlayerSeasonProfile.role == Role.MID)
    )
    assert len(mids) == rated_mid
    assert all(c.player_season_id > 0 and c.player_id > 0 for c in mids)


def test_pool_excludes_unrated(db_session):
    load(db_session, generate(SMALL))
    db_session.flush()
    # sem recompute -> nenhuma carta avaliada -> pool vazio
    assert SqlAlchemyCardPoolRepo(db_session).pool_for_role(Role.TOP) == []


def test_cards_by_ids_hydrates(db_session):
    _seed_and_rate(db_session)
    repo = SqlAlchemyCardPoolRepo(db_session)
    pool = repo.pool_for_role(Role.ADC)
    ids = [pool[0].player_season_id, pool[1].player_season_id]

    cards = repo.cards_by_ids(ids)
    assert set(cards) == set(ids)
    c = cards[ids[0]]
    assert isinstance(c, Card)
    assert c.role == Role.ADC
    assert c.handle and c.team_name and c.region_code
    assert 0.0 <= c.overall <= 100.0
    assert c.season_year > 0

    profile = db_session.get(PlayerSeasonProfile, ids[0])
    player = db_session.get(Player, profile.player_id)
    assert c.country == player.country

    player.country = "Brazil"
    db_session.flush()
    assert repo.cards_by_ids([ids[0]])[ids[0]].country == "Brazil"

    player.country = None
    db_session.flush()
    assert repo.cards_by_ids([ids[0]])[ids[0]].country is None

    assert repo.cards_by_ids([]) == {}

