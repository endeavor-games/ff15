from __future__ import annotations

import pytest

from src.manager.domain.draft import DraftRarityConfig
from src.manager.infrastructure.sqlalchemy.card_pool_repo import SqlAlchemyCardPoolRepo
from src.rating.domain.calculator_v2 import RatingV2Config
from src.rating.infrastructure.sqlalchemy.rating_repo import SqlAlchemyRatingConfigRepo

pytestmark = pytest.mark.db


def test_rating_config_repo_get_and_save(db_session):
    repo = SqlAlchemyRatingConfigRepo(db_session)
    cfg = repo.get_config()
    assert cfg.anchor_ovr == 70.0
    assert cfg.lck_multiplier == 1.05

    new_cfg = RatingV2Config(
        anchor_ovr=72.0,
        spread_scale=65.0,
        lck_multiplier=1.08,
        lpl_multiplier=0.99,
        lec_multiplier=1.00,
        lcs_multiplier=1.00,
        cblol_multiplier=1.00,
        max_accolade_bonus=3.0,
    )
    repo.save_config(new_cfg)

    loaded = repo.get_config()
    assert loaded.anchor_ovr == 72.0
    assert loaded.lck_multiplier == 1.08
    assert loaded.max_accolade_bonus == 3.0


def test_card_pool_repo_save_rarity_config(db_session):
    repo = SqlAlchemyCardPoolRepo(db_session)
    custom_cfg = DraftRarityConfig(
        weight_horrivel=1.0,
        weight_ruim=5.0,
        weight_mediano=20.0,
        weight_bom=50.0,
        weight_muito_bom=30.0,
        weight_lendario=15.0,
    )
    repo.save_rarity_config("normal", custom_cfg)

    loaded = repo.get_rarity_config("normal")
    assert loaded.weight_horrivel == 1.0
    assert loaded.weight_bom == 50.0
    assert loaded.weight_lendario == 15.0
