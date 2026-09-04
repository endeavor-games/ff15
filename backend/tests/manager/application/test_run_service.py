from __future__ import annotations

import pytest

from scripts.recompute_card_overalls.__main__ import run as recompute_cards
from scripts.seed.config import SeedConfig
from scripts.seed.generate import generate
from scripts.seed.load import load
from src.manager.application.run_service import (
    CardNotInPack,
    NoRerollsLeft,
    RunNotDrafting,
    RunNotFound,
    RunService,
    SlotAlreadyPicked,
)
from src.manager.infrastructure.sqlalchemy.card_pool_repo import SqlAlchemyCardPoolRepo
from src.manager.infrastructure.sqlalchemy.run_repo import SqlAlchemyRunRepo
from src.shared_kernel.value_objects import Role

pytestmark = pytest.mark.db

SMALL = SeedConfig(regions=("KR", "EU"), seasons_per_league=2, teams_per_season=3,
                   champions=6, pro_pool_size=3, rng_seed=7)


@pytest.fixture
def svc(db_session):
    load(db_session, generate(SMALL))
    db_session.flush()
    recompute_cards(db_session, None)
    db_session.flush()
    return RunService(SqlAlchemyRunRepo(db_session), SqlAlchemyCardPoolRepo(db_session))


def _draft_all(svc, view):
    for slot in view.slots:
        if slot.picked is None:
            view = svc.pick(view.id, slot.role, slot.pack[0].player_season_id)
    return view


def test_start_run_creates_and_abandons_previous(svc, db_session):
    v1 = svc.start_run(seed=15)
    assert v1.status == "DRAFTING"
    assert v1.rerolls_remaining == 3
    assert len(v1.slots) == 5

    v2 = svc.start_run(seed=16)
    assert v2.id != v1.id
    assert svc.get_run(v1.id).status == "ABANDONED"


def test_get_run_hydrates_packs(svc):
    v = svc.start_run(seed=15)
    for slot in v.slots:
        assert slot.picked is None
        assert slot.pack is not None and 1 <= len(slot.pack) <= 3
        assert all(c.handle and c.role == slot.role for c in slot.pack)


def test_get_run_404(svc):
    with pytest.raises(RunNotFound):
        svc.get_run(999999)


def test_pick_sets_slot_and_locks_on_fifth(svc):
    v = svc.start_run(seed=15)
    mid_pack = next(s.pack for s in v.slots if s.role == Role.MID)
    v = svc.pick(v.id, Role.MID, mid_pack[0].player_season_id)
    mid_slot = next(s for s in v.slots if s.role == Role.MID)
    assert mid_slot.picked is not None
    assert mid_slot.picked.player_season_id == mid_pack[0].player_season_id
    assert mid_slot.pack is None

    v = _draft_all(svc, v)
    assert v.status == "ROSTER_LOCKED"


def test_pick_card_not_in_pack(svc):
    v = svc.start_run(seed=15)
    with pytest.raises(CardNotInPack):
        svc.pick(v.id, Role.TOP, 999999)


def test_pick_already_picked_slot(svc):
    v = svc.start_run(seed=15)
    top_pack = next(s.pack for s in v.slots if s.role == Role.TOP)
    svc.pick(v.id, Role.TOP, top_pack[0].player_season_id)
    with pytest.raises(SlotAlreadyPicked):
        svc.pick(v.id, Role.TOP, top_pack[0].player_season_id)


def test_pick_on_locked_run(svc):
    v = svc.start_run(seed=15)
    v = _draft_all(svc, v)
    with pytest.raises(RunNotDrafting):
        svc.pick(v.id, Role.TOP, 1)


def test_reroll_spends_budget_and_changes_pack(svc):
    v = svc.start_run(seed=15)
    top_before = next(s.pack for s in v.slots if s.role == Role.TOP)
    v = svc.reroll(v.id, Role.TOP)
    assert v.rerolls_remaining == 2
    top_after = next(s.pack for s in v.slots if s.role == Role.TOP)
    assert [c.player_season_id for c in top_after] != [c.player_season_id for c in top_before]


def test_reroll_exhausts_budget(svc):
    v = svc.start_run(seed=15)
    svc.reroll(v.id, Role.TOP)
    svc.reroll(v.id, Role.MID)
    svc.reroll(v.id, Role.ADC)
    with pytest.raises(NoRerollsLeft):
        svc.reroll(v.id, Role.SUPPORT)


def test_reroll_picked_slot(svc):
    v = svc.start_run(seed=15)
    top_pack = next(s.pack for s in v.slots if s.role == Role.TOP)
    svc.pick(v.id, Role.TOP, top_pack[0].player_season_id)
    with pytest.raises(SlotAlreadyPicked):
        svc.reroll(v.id, Role.TOP)


def test_list_runs(svc):
    svc.start_run(seed=1)
    svc.start_run(seed=2)
    runs = svc.list_runs()
    assert len(runs) >= 2
    assert runs[0].created_at >= runs[-1].created_at
