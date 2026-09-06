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


def test_start_run_creates_and_abandons_previous(svc):
    v1 = svc.start_run(seed=15)
    assert v1.status == "DRAFTING"
    assert v1.rerolls_remaining == 3
    assert v1.round == 1
    assert len(v1.slots) == 5
    assert all(s.picked is None for s in v1.slots)
    assert v1.hand is not None and len(v1.hand) == 5

    v2 = svc.start_run(seed=16)
    assert v2.id != v1.id
    assert svc.get_run(v1.id).status == "ABANDONED"


def test_start_run_stores_difficulty(svc):
    v = svc.start_run(seed=42, difficulty="challenger")
    assert v.difficulty == "challenger"
    v_loaded = svc.get_run(v.id)
    assert v_loaded.difficulty == "challenger"



def test_get_run_hydrates_hand(svc):
    v = svc.start_run(seed=15)
    run_view = svc.get_run(v.id)
    assert run_view.round == 1
    assert run_view.hand is not None and len(run_view.hand) == 5
    for card in run_view.hand:
        assert card.handle
        assert card.role in Role


def test_get_run_404(svc):
    with pytest.raises(RunNotFound):
        svc.get_run(999999)


def test_pick_sets_slot_and_locks_on_fifth(svc):
    v = svc.start_run(seed=15)
    assert v.hand is not None
    first_card = v.hand[0]
    first_role = first_card.role

    v = svc.pick(v.id, first_card.player_season_id)
    slot = next(s for s in v.slots if s.role == first_role)
    assert slot.picked is not None
    assert slot.picked.player_season_id == first_card.player_season_id
    assert v.round == 2
    assert v.status == "DRAFTING"
    assert v.hand is not None and len(v.hand) == 5

    # Pick the remaining 4 cards across rounds
    for _ in range(4):
        assert v.hand is not None and len(v.hand) > 0
        card = v.hand[0]
        v = svc.pick(v.id, card.player_season_id)

    assert v.status == "ROSTER_LOCKED"
    assert v.hand is None
    assert all(s.picked is not None for s in v.slots)


def test_pick_with_role_compatibility(svc):
    v = svc.start_run(seed=15)
    assert v.hand is not None
    card = v.hand[0]
    # role é opcional e, quando informado, só serve de checagem extra —
    # a ordem do parâmetro é sempre (run_id, player_season_id, role).
    v2 = svc.pick(v.id, card.player_season_id, card.role)
    slot = next(s for s in v2.slots if s.role == card.role)
    assert slot.picked is not None
    assert slot.picked.player_season_id == card.player_season_id


def test_pick_already_picked_slot_raises_409_not_422(svc):
    v = svc.start_run(seed=15)
    assert v.hand is not None
    card = v.hand[0]
    v = svc.pick(v.id, card.player_season_id, card.role)
    # tentar pickar de novo pro MESMO role (a carta já nem está mais na mão
    # atual) tem que dar SlotAlreadyPicked (409), não CardNotInPack (422).
    with pytest.raises(SlotAlreadyPicked):
        svc.pick(v.id, card.player_season_id)


def test_pick_with_mismatched_role_raises(svc):
    v = svc.start_run(seed=15)
    assert v.hand is not None
    card = v.hand[0]
    wrong_role = next(r for r in Role if r != card.role)
    with pytest.raises(CardNotInPack):
        svc.pick(v.id, card.player_season_id, wrong_role)


def test_pick_card_not_in_hand(svc):
    v = svc.start_run(seed=15)
    with pytest.raises(CardNotInPack):
        svc.pick(v.id, 999999)


def test_pick_on_locked_run(svc):
    v = svc.start_run(seed=15)
    for _ in range(5):
        assert v.hand is not None
        v = svc.pick(v.id, v.hand[0].player_season_id)
    assert v.status == "ROSTER_LOCKED"
    with pytest.raises(RunNotDrafting):
        svc.pick(v.id, 1)


def test_reroll_spends_budget_and_changes_hand(svc):
    v = svc.start_run(seed=15)
    assert v.hand is not None
    hand_before = [c.player_season_id for c in v.hand]
    v = svc.reroll(v.id)
    assert v.rerolls_remaining == 2
    assert v.hand is not None
    hand_after = [c.player_season_id for c in v.hand]
    assert hand_after != hand_before

    # Determinismo: get_run retorna a mesma mão
    fetched = svc.get_run(v.id)
    assert fetched.hand is not None
    assert [c.player_season_id for c in fetched.hand] == hand_after


def test_reroll_exhausts_budget(svc):
    v = svc.start_run(seed=15)
    v = svc.reroll(v.id)
    assert v.rerolls_remaining == 2
    v = svc.reroll(v.id)
    assert v.rerolls_remaining == 1
    v = svc.reroll(v.id)
    assert v.rerolls_remaining == 0
    with pytest.raises(NoRerollsLeft):
        svc.reroll(v.id)


def test_reroll_with_role_compatibility(svc):
    v = svc.start_run(seed=15)
    # role é opcional; quando o slot daquele role ainda está aberto, o re-roll
    # regenera a mão da rodada inteira normalmente (mecânica é global).
    v = svc.reroll(v.id, Role.TOP)
    assert v.rerolls_remaining == 2


def test_reroll_on_already_picked_role_raises(svc):
    v = svc.start_run(seed=15)
    assert v.hand is not None
    card = v.hand[0]
    v = svc.pick(v.id, card.player_season_id, card.role)
    # re-rolar um role já pickado não faz sentido (não há mais pacote pra ele)
    with pytest.raises(SlotAlreadyPicked):
        svc.reroll(v.id, card.role)


def test_reroll_within_same_round_never_repeats_a_player(svc):
    v = svc.start_run(seed=15)
    assert v.hand is not None
    seen: set[int] = {c.player_season_id for c in v.hand}
    # 3 re-rolls seguidos NA MESMA rodada (nenhum pick entre eles) — cada mão
    # nova não pode reoferecer ninguém já mostrado nesta rodada.
    for _ in range(3):
        v = svc.reroll(v.id)
        assert v.hand is not None
        hand_ids = {c.player_season_id for c in v.hand}
        assert hand_ids.isdisjoint(seen)
        seen |= hand_ids


def test_reroll_on_locked_run(svc):
    v = svc.start_run(seed=15)
    for _ in range(5):
        assert v.hand is not None
        v = svc.pick(v.id, v.hand[0].player_season_id)
    assert v.status == "ROSTER_LOCKED"
    with pytest.raises(RunNotDrafting):
        svc.reroll(v.id)


def test_list_runs(svc):
    svc.start_run(seed=1)
    svc.start_run(seed=2)
    runs = svc.list_runs()
    assert len(runs) >= 2
    assert runs[0].created_at >= runs[-1].created_at

