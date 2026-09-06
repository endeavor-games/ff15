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


def test_pool_for_role_excludes_synthetic_when_requested(db_session):
    _seed_and_rate(db_session)
    from src.rating.domain.entities import PlayerSeasonOverall
    from src.roster.domain.entities import Player
    from src.performance.domain.entities import PlayerSeasonProfile
    from src.roster.domain.entities import TeamSeason

    repo = SqlAlchemyCardPoolRepo(db_session)
    ts_id = db_session.scalar(select(TeamSeason.id).limit(1))

    players = []
    for i in range(5):
        players.append(Player(id=5000 + i, handle=f"Real_{i}", real_name=f"Pro Name {i}", country="KR"))
    synth1 = Player(id=5010, handle="CBLOL-TOP-5010", real_name=None, country="BR")
    synth2 = Player(id=5011, handle="", real_name=None, country="BR")
    players.extend([synth1, synth2])
    db_session.add_all(players)
    db_session.flush()

    # Profiles and overalls
    for i in range(5):
        ps = PlayerSeasonProfile(id=5000 + i, player_id=5000 + i, team_season_id=ts_id, role=Role.TOP, kda=3.0, cs_per_min=8.0, gold_share=0.2, kill_participation=0.6, damage_share=0.2, vision_score_per_min=1.0, consistency_score=0.8)
        pso = PlayerSeasonOverall(player_season_id=5000 + i, overall=82.0, cohort_size=10, source_watermark="2024-01-01T00:00:00Z")
        db_session.add_all([ps, pso])

    ps1 = PlayerSeasonProfile(id=5010, player_id=5010, team_season_id=ts_id, role=Role.TOP, kda=3.0, cs_per_min=8.0, gold_share=0.2, kill_participation=0.6, damage_share=0.2, vision_score_per_min=1.0, consistency_score=0.8)
    pso1 = PlayerSeasonOverall(player_season_id=5010, overall=75.0, cohort_size=10, source_watermark="2024-01-01T00:00:00Z")
    ps2 = PlayerSeasonProfile(id=5011, player_id=5011, team_season_id=ts_id, role=Role.TOP, kda=3.0, cs_per_min=8.0, gold_share=0.2, kill_participation=0.6, damage_share=0.2, vision_score_per_min=1.0, consistency_score=0.8)
    pso2 = PlayerSeasonOverall(player_season_id=5011, overall=70.0, cohort_size=10, source_watermark="2024-01-01T00:00:00Z")
    db_session.add_all([ps1, pso1, ps2, pso2])
    db_session.flush()

    filtered = repo.pool_for_role(Role.TOP, exclude_synthetic=True)
    filtered_ids = {c.player_season_id for c in filtered}

    assert 5010 not in filtered_ids
    assert 5011 not in filtered_ids
    for i in range(5):
        assert 5000 + i in filtered_ids


def test_get_rarity_config_from_db_with_fallback(db_session):
    repo = SqlAlchemyCardPoolRepo(db_session)
    norm = repo.get_rarity_config("normal")
    assert norm.weight_horrivel == 2.0
    assert norm.weight_bom == 65.0
    assert norm.weight_lendario == 25.0

    chal = repo.get_rarity_config("challenger")
    assert chal.weight_horrivel == 3.0
    assert chal.weight_bom == 60.0
    assert chal.weight_lendario == 14.0

    fallback = repo.get_rarity_config("unknown_custom")
    assert fallback.weight_bom == 65.0


