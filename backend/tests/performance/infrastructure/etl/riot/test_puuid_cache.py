from __future__ import annotations

import pytest

from src.performance.infrastructure.etl.riot.puuid_cache import PuuidCache
from src.roster.domain.entities import Player
from src.shared_kernel.identity import ExternalIdentity
from src.shared_kernel.value_objects import DataSource

pytestmark = pytest.mark.db


def _make_player(db_session, handle: str) -> int:
    p = Player(handle=handle, real_name=None, country=None, home_region_id=None,
               birth_year=None, primary_role=None, debut_year=None)
    db_session.add(p)
    db_session.flush()
    return p.id


def test_get_returns_none_when_not_cached(db_session):
    player_id = _make_player(db_session, "sem-cache")
    cache = PuuidCache(db_session)
    assert cache.get(player_id) is None


def test_put_then_get_round_trips(db_session):
    player_id = _make_player(db_session, "com-cache")
    cache = PuuidCache(db_session)

    cache.put(player_id, "puuid-xyz")

    assert cache.get(player_id) == "puuid-xyz"
    row = db_session.query(ExternalIdentity).filter_by(entity_id=player_id).one()
    assert row.source == DataSource.RIOT_API
    assert row.entity_type == "player"
    assert row.external_id == "puuid-xyz"
