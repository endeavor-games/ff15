from __future__ import annotations

import pytest

from src.performance.infrastructure.etl.identity import ExternalIdentityResolver
from src.roster.domain.entities import Region
from src.shared_kernel.identity import ExternalIdentity
from src.shared_kernel.value_objects import DataSource

pytestmark = pytest.mark.db


def _make_region(db_session, code: str) -> int:
    r = Region(name=code, code=code)
    db_session.add(r)
    db_session.flush()
    return r.id


def test_resolve_creates_once_then_hits(db_session):
    resolver = ExternalIdentityResolver(db_session)
    calls = []

    def create_fn() -> int:
        calls.append(1)
        return _make_region(db_session, "KR")

    first = resolver.resolve(DataSource.ORACLES_ELIXIR, "oe:team:t1", "team", create_fn)
    second = resolver.resolve(DataSource.ORACLES_ELIXIR, "oe:team:t1", "team", create_fn)

    assert first == second
    assert len(calls) == 1  # create_fn chamado só no miss
    mapped = db_session.query(ExternalIdentity).filter_by(external_id="oe:team:t1").one()
    assert mapped.entity_id == first
    assert mapped.source == DataSource.ORACLES_ELIXIR
    assert mapped.entity_type == "team"


def test_resolve_hits_across_resolver_instances(db_session):
    r1 = ExternalIdentityResolver(db_session)
    rid = r1.resolve(DataSource.ORACLES_ELIXIR, "oe:team:t2", "team",
                     lambda: _make_region(db_session, "CN"))
    db_session.flush()

    r2 = ExternalIdentityResolver(db_session)  # cache em memória vazio
    again = r2.resolve(DataSource.ORACLES_ELIXIR, "oe:team:t2", "team",
                       lambda: pytest.fail("create_fn não deveria ser chamado"))
    assert again == rid
