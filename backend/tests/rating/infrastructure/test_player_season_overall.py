from __future__ import annotations

import pytest
from sqlalchemy import delete, func, select

from scripts.seed.config import SeedConfig
from scripts.seed.generate import generate
from scripts.seed.load import load
from src.performance.domain.entities import PlayerChampionPoolPro, PlayerSeasonProfile
from src.performance.infrastructure.sqlalchemy.player_season_repository import (
    SqlAlchemyPlayerSeasonRepository,
)
from src.rating.application.card_rating_service import CardRatingService
from src.rating.domain.entities import PlayerSeasonOverall
from src.rating.infrastructure.sqlalchemy.card_directory import SqlAlchemyCardDirectory
from src.rating.infrastructure.sqlalchemy.card_overall_cache_repo import (
    SqlAlchemyCardOverallCacheRepo,
)

pytestmark = pytest.mark.db

SMALL = SeedConfig(regions=("KR", "EU"), seasons_per_league=2, teams_per_season=3,
                   champions=6, pro_pool_size=3, rng_seed=7)


def test_deleting_player_season_cascades_to_overall(db_session):
    """FK player_season_overall -> player_seasons é ON DELETE CASCADE.

    Cobre o caminho `rewrite` do OracleElixirLoader (re-ingest idempotente
    deleta player_seasons antigas); sem o cascade o DELETE aborta com
    ForeignKeyViolation em fk_player_season_overall_player_season_id_player_seasons.
    """
    load(db_session, generate(SMALL))
    db_session.flush()

    CardRatingService(
        SqlAlchemyPlayerSeasonRepository(db_session),
        SqlAlchemyCardDirectory(db_session),
        SqlAlchemyCardOverallCacheRepo(db_session),
    ).recompute(None)
    db_session.flush()

    ps_id = db_session.scalar(
        select(PlayerSeasonProfile.id).order_by(PlayerSeasonProfile.id)
    )
    assert db_session.get(PlayerSeasonOverall, ps_id) is not None

    # mesmo caminho do OracleElixirLoader._write_player_season (rewrite):
    # limpa os filhos de champion pool à mão, e então deleta player_seasons —
    # o player_season_overall (filho novo de M1) tem que cair via CASCADE.
    db_session.execute(
        delete(PlayerChampionPoolPro).where(
            PlayerChampionPoolPro.player_season_id == ps_id
        )
    )
    db_session.execute(
        delete(PlayerSeasonProfile).where(PlayerSeasonProfile.id == ps_id)
    )
    db_session.flush()
    db_session.expire_all()

    assert db_session.get(PlayerSeasonOverall, ps_id) is None
    remaining = db_session.scalar(
        select(func.count()).select_from(PlayerSeasonOverall)
    )
    total = db_session.scalar(select(func.count()).select_from(PlayerSeasonProfile))
    assert remaining == total
