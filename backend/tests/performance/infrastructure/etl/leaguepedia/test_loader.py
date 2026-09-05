from __future__ import annotations

import pytest
from sqlalchemy import select

from src.performance.infrastructure.etl.leaguepedia.bio import BioUpdate
from src.performance.infrastructure.etl.leaguepedia.loader import LeaguepediaBioLoader
from src.roster.domain.entities import Player, Region
from src.shared_kernel.identity import ExternalIdentity
from src.shared_kernel.value_objects import DataSource

pytestmark = pytest.mark.db


def _player(db_session, handle: str) -> int:
    p = Player(handle=handle, real_name=None, country=None, home_region_id=None,
               birth_year=None, primary_role=None, debut_year=None)
    db_session.add(p)
    db_session.flush()
    return p.id


def _region(db_session, code: str) -> int:
    r = Region(name=code, code=code)
    db_session.add(r)
    db_session.flush()
    return r.id


def test_apply_updates_the_four_bio_fields(db_session):
    kr = _region(db_session, "KR")
    pid = _player(db_session, "Faker")
    loader = LeaguepediaBioLoader(db_session)

    loader.apply(pid, BioUpdate("South Korea", kr, 1996, "Lee Sang-hyeok"), "Faker")
    db_session.flush()

    p = db_session.get(Player, pid)
    assert p.country == "South Korea"
    assert p.home_region_id == kr
    assert p.birth_year == 1996
    assert p.real_name == "Lee Sang-hyeok"


def test_apply_writes_leaguepedia_external_identity(db_session):
    pid = _player(db_session, "Zeus")
    loader = LeaguepediaBioLoader(db_session)
    loader.apply(pid, BioUpdate(None, None, None, None), "Zeus (Choi Woo-je)")
    db_session.flush()

    row = db_session.scalar(
        select(ExternalIdentity).where(
            ExternalIdentity.source == DataSource.LEAGUEPEDIA,
            ExternalIdentity.entity_id == pid,
        )
    )
    assert row.entity_type == "player"
    assert row.external_id == "Zeus (Choi Woo-je)"


def test_apply_is_idempotent_and_updates_page_on_rerun(db_session):
    pid = _player(db_session, "Chovy")
    loader = LeaguepediaBioLoader(db_session)
    loader.apply(pid, BioUpdate("South Korea", None, 2001, "Jeong Ji-hoon"), "Chovy")
    db_session.flush()
    loader.apply(pid, BioUpdate("South Korea", None, 2001, "Jeong Ji-hoon"), "Chovy (Jeong Ji-hoon)")
    db_session.flush()

    rows = db_session.scalars(
        select(ExternalIdentity).where(
            ExternalIdentity.source == DataSource.LEAGUEPEDIA,
            ExternalIdentity.entity_id == pid,
        )
    ).all()
    assert len(rows) == 1
    assert rows[0].external_id == "Chovy (Jeong Ji-hoon)"


def test_apply_overwrites_existing_values(db_session):
    kr = _region(db_session, "KR")
    pid = _player(db_session, "Old")
    p = db_session.get(Player, pid)
    p.country = "Wrongland"
    p.home_region_id = kr
    db_session.flush()

    LeaguepediaBioLoader(db_session).apply(pid, BioUpdate(None, None, None, None), "Old")
    db_session.flush()

    p = db_session.get(Player, pid)
    assert p.country is None
    assert p.home_region_id is None


def test_region_id_for_caches_and_raises_on_unknown(db_session):
    _region(db_session, "EU")
    loader = LeaguepediaBioLoader(db_session)
    assert loader.region_id_for("EU") == loader.region_id_for("EU")
    with pytest.raises(ValueError, match="XX"):
        loader.region_id_for("XX")
