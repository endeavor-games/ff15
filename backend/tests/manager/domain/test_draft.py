from __future__ import annotations

from src.manager.domain.draft import PoolCard, draft_pack
from src.shared_kernel.value_objects import Role


def _pool(n: int, start: int = 1) -> list[PoolCard]:
    # n cartas, 1 player_season por player (player_id == player_season_id)
    return [PoolCard(player_season_id=i, player_id=i, overall=50.0 + i)
            for i in range(start, start + n)]


def test_pack_is_three_distinct():
    pool = _pool(20)
    pack = draft_pack(seed=15, role=Role.MID, reroll_count=0, pool=pool)
    assert len(pack) == 3
    assert len(set(pack)) == 3
    assert all(pid in {c.player_season_id for c in pool} for pid in pack)
    player_ids = [c.player_id for c in pool if c.player_season_id in pack]
    assert len(player_ids) == len(set(player_ids)) == 3


def test_pack_never_repeats_a_player():
    # pool onde cada player_id tem 2 player_seasons (2023 e 2024)
    pool = [
        PoolCard(player_season_id=2 * p + s, player_id=p, overall=50.0 + p)
        for p in range(10)
        for s in (0, 1)
    ]
    for seed in range(50):
        for reroll_count in (0, 1, 2):
            pack = draft_pack(seed, Role.MID, reroll_count, pool)
            picked = [c.player_id for c in pool if c.player_season_id in pack]
            assert len(picked) == len(set(picked))


def test_deterministic_across_calls():
    a = draft_pack(15, Role.MID, 0, _pool(20))
    b = draft_pack(15, Role.MID, 0, _pool(20))
    assert a == b


def test_reroll_changes_pack_and_dedups_by_player():
    pool = _pool(20)
    p0 = draft_pack(15, Role.MID, 0, pool)
    p1 = draft_pack(15, Role.MID, 1, pool)
    assert p0 != p1
    # dedup por role: nenhum player_id do pacote 0 aparece no pacote 1
    seen0 = {c.player_id for c in pool if c.player_season_id in p0}
    seen1 = {c.player_id for c in pool if c.player_season_id in p1}
    assert seen0.isdisjoint(seen1)


def test_roles_are_independent():
    mid = draft_pack(15, Role.MID, 0, _pool(20))
    adc = draft_pack(15, Role.ADC, 0, _pool(20))
    assert mid != adc  # seed de role diferente


def test_pool_smaller_than_three_returns_what_is_left():
    assert len(draft_pack(15, Role.TOP, 0, _pool(2))) == 2
    assert draft_pack(15, Role.TOP, 0, []) == []


def test_reroll_exhausts_small_pool_gracefully():
    pool = _pool(4)             # 4 players
    p0 = draft_pack(15, Role.TOP, 0, pool)      # 3 vistos
    p1 = draft_pack(15, Role.TOP, 1, pool)      # 1 sobra
    assert len(p0) == 3 and len(p1) == 1
    p2 = draft_pack(15, Role.TOP, 2, pool)      # 0 sobra
    assert p2 == []
