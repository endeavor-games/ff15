from __future__ import annotations

from datetime import date

import pytest
from sqlalchemy import select

from src.performance.domain.entities import PlayerChampionPoolSoloq, SoloQSnapshot, Champion
from src.performance.infrastructure.etl.riot.loader import RiotSoloQLoader
from src.performance.infrastructure.etl.riot.service import PoolEntryDraft, SnapshotDraft
from src.roster.domain.entities import Player
from src.shared_kernel.value_objects import ChampionClass

pytestmark = pytest.mark.db


def _make_player(db_session, handle: str) -> int:
    p = Player(handle=handle, real_name=None, country=None, home_region_id=None,
               birth_year=None, primary_role=None, debut_year=None)
    db_session.add(p)
    db_session.flush()
    return p.id


def test_upsert_inserts_snapshot_and_pool(db_session):
    player_id = _make_player(db_session, "loader-p1")
    loader = RiotSoloQLoader(db_session)
    snapshot = SnapshotDraft(player_id, date(2026, 9, 5), "kr", "CHALLENGER I", 900)
    pool = [PoolEntryDraft("Ahri", 500000), PoolEntryDraft("Zed", 12000)]

    loader.upsert(snapshot, pool)
    db_session.flush()

    row = db_session.scalars(
        select(SoloQSnapshot).where(SoloQSnapshot.player_id == player_id)
    ).one()
    assert row.rank_tier == "CHALLENGER I"
    assert row.lp == 900
    pool_rows = db_session.scalars(
        select(PlayerChampionPoolSoloq).where(
            PlayerChampionPoolSoloq.player_soloq_snapshot_id == row.id
        )
    ).all()
    assert {(p.mastery_points) for p in pool_rows} == {500000, 12000}
    assert all(p.games == 0 and p.wins == 0 for p in pool_rows)  # MVP: mastery-only


def test_upsert_same_day_twice_updates_instead_of_duplicating(db_session):
    player_id = _make_player(db_session, "loader-p2")
    loader = RiotSoloQLoader(db_session)
    day = date(2026, 9, 5)

    loader.upsert(SnapshotDraft(player_id, day, "kr", "GOLD I", 10), [PoolEntryDraft("Ahri", 100)])
    db_session.flush()
    loader.upsert(SnapshotDraft(player_id, day, "kr", "GOLD II", 90), [PoolEntryDraft("Zed", 200)])
    db_session.flush()

    rows = db_session.scalars(
        select(SoloQSnapshot).where(SoloQSnapshot.player_id == player_id)
    ).all()
    assert len(rows) == 1
    assert rows[0].rank_tier == "GOLD II"

    pool_rows = db_session.scalars(
        select(PlayerChampionPoolSoloq).where(
            PlayerChampionPoolSoloq.player_soloq_snapshot_id == rows[0].id
        )
    ).all()
    assert [p.champion_id for p in pool_rows]  # pool antigo (Ahri) foi trocado pelo novo (Zed)
    assert len(pool_rows) == 1  # só o Zed sobrou — o Ahri foi apagado no re-upsert


def test_upsert_reuses_existing_champion_by_name(db_session):
    existing = Champion(name="Ahri", primary_class=ChampionClass.MAGE)
    db_session.add(existing)
    db_session.flush()

    player_id = _make_player(db_session, "loader-p3")
    loader = RiotSoloQLoader(db_session)
    loader.upsert(
        SnapshotDraft(player_id, date(2026, 9, 5), "kr", "GOLD I", 10),
        [PoolEntryDraft("Ahri", 100)],
    )
    db_session.flush()

    all_ahri = db_session.scalars(select(Champion).where(Champion.name == "Ahri")).all()
    assert len(all_ahri) == 1
    assert all_ahri[0].id == existing.id
