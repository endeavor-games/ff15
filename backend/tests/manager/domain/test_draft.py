from __future__ import annotations

from src.manager.domain.draft import (
    DEFAULT_DRAFT_RARITY,
    DraftRarityConfig,
    PoolCard,
    card_rarity_weight,
    draft_pack,
    draft_round_hand,
)
from src.shared_kernel.value_objects import Role


def _pool(n: int, start: int = 1, role: Role = Role.MID) -> list[PoolCard]:
    # n cartas, 1 player_season por player (player_id == player_season_id)
    return [PoolCard(player_season_id=i, player_id=i, overall=50.0 + i, role=role)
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
        PoolCard(player_season_id=2 * p + s, player_id=p, overall=50.0 + p, role=Role.MID)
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
    assert len(draft_pack(15, Role.TOP, 0, _pool(2, role=Role.TOP))) == 2
    assert draft_pack(15, Role.TOP, 0, []) == []


def test_reroll_exhausts_small_pool_gracefully():
    pool = _pool(4, role=Role.TOP)             # 4 players
    p0 = draft_pack(15, Role.TOP, 0, pool)      # 3 vistos
    p1 = draft_pack(15, Role.TOP, 1, pool)      # 1 sobra
    assert len(p0) == 3 and len(p1) == 1
    p2 = draft_pack(15, Role.TOP, 2, pool)      # 0 sobra
    assert p2 == []


def _make_pool_by_role() -> dict[Role, list[PoolCard]]:
    pools: dict[Role, list[PoolCard]] = {}
    card_id = 1
    for role in (Role.TOP, Role.JUNGLE, Role.MID, Role.ADC, Role.SUPPORT):
        # 10 jogadores distintos por role
        pools[role] = [
            PoolCard(player_season_id=card_id + i, player_id=card_id + i, overall=70.0 + i, role=role)
            for i in range(10)
        ]
        card_id += 20
    return pools


def test_draft_round_hand_returns_five_cards_for_open_roles():
    pools = _make_pool_by_role()
    open_roles = [Role.TOP, Role.JUNGLE, Role.MID, Role.ADC, Role.SUPPORT]
    hand = draft_round_hand(
        seed=42,
        round_number=1,
        rerolls_used=0,
        open_roles=open_roles,
        pools_by_role=pools,
        already_picked_player_ids=set(),
    )
    assert len(hand) == 5
    # All 5 cards must have their role in open_roles
    assert all(c.role in open_roles for c in hand)
    # No player_id is duplicated in the same hand
    player_ids = [c.player_id for c in hand]
    assert len(player_ids) == len(set(player_ids))


def test_draft_round_hand_deterministic():
    pools = _make_pool_by_role()
    open_roles = [Role.TOP, Role.MID, Role.ADC]
    h1 = draft_round_hand(99, 2, 0, open_roles, pools, {10})
    h2 = draft_round_hand(99, 2, 0, open_roles, pools, {10})
    assert [c.player_season_id for c in h1] == [c.player_season_id for c in h2]


def test_draft_round_hand_reroll_changes_cards():
    pools = _make_pool_by_role()
    open_roles = [Role.TOP, Role.MID, Role.ADC]
    h0 = draft_round_hand(99, 2, 0, open_roles, pools, set())
    h1 = draft_round_hand(99, 2, 1, open_roles, pools, set())
    assert [c.player_season_id for c in h0] != [c.player_season_id for c in h1]


def test_draft_round_hand_reroll_never_repeats_a_player_shown_earlier_this_round():
    # pool pequeno de propósito — sem o dedup entre re-rolls, a mesma carta
    # recusada tinha chance real de voltar no re-roll seguinte.
    pools: dict[Role, list[PoolCard]] = {
        Role.MID: [
            PoolCard(player_season_id=i, player_id=i, overall=70.0 + i, role=Role.MID)
            for i in range(1, 7)
        ],
    }
    for seed in range(30):
        seen: set[int] = set()
        for reroll_idx in range(3):
            hand = draft_round_hand(seed, 1, reroll_idx, [Role.MID], pools, set())
            hand_players = {c.player_id for c in hand}
            assert hand_players.isdisjoint(seen), (
                f"seed={seed} reroll={reroll_idx} repetiu jogador já mostrado nesta rodada"
            )
            seen |= hand_players


def test_draft_round_hand_respects_already_picked_players():
    pools = _make_pool_by_role()
    open_roles = [Role.TOP, Role.JUNGLE]
    hand = draft_round_hand(42, 2, 0, open_roles, pools, already_picked_player_ids={1})
    assert all(c.player_id != 1 for c in hand)


def test_draft_round_hand_exhausts_small_pool_gracefully():
    pools: dict[Role, list[PoolCard]] = {
        Role.TOP: [PoolCard(player_season_id=1, player_id=1, overall=70.0, role=Role.TOP)],
        Role.MID: [PoolCard(player_season_id=2, player_id=2, overall=75.0, role=Role.MID)],
    }
    hand = draft_round_hand(
        seed=15,
        round_number=1,
        rerolls_used=0,
        open_roles=[Role.TOP, Role.MID],
        pools_by_role=pools,
        already_picked_player_ids=set(),
    )
    assert len(hand) == 2
    assert {c.player_id for c in hand} == {1, 2}

    empty_hand = draft_round_hand(
        seed=15,
        round_number=1,
        rerolls_used=0,
        open_roles=[Role.TOP, Role.MID],
        pools_by_role=pools,
        already_picked_player_ids={1, 2},
    )
    assert empty_hand == []


def test_draft_round_hand_never_repeats_a_player_with_multiple_seasons():
    # Pool onde jogadores têm múltiplas cartas (ex: Faker 2023 e 2024 no MID)
    pools: dict[Role, list[PoolCard]] = {
        Role.MID: [
            PoolCard(player_season_id=1, player_id=10, overall=85.0, role=Role.MID),
            PoolCard(player_season_id=2, player_id=10, overall=88.0, role=Role.MID),
            PoolCard(player_season_id=3, player_id=20, overall=80.0, role=Role.MID),
            PoolCard(player_season_id=4, player_id=20, overall=82.0, role=Role.MID),
        ],
        Role.TOP: [
            PoolCard(player_season_id=5, player_id=30, overall=78.0, role=Role.TOP),
            PoolCard(player_season_id=6, player_id=30, overall=81.0, role=Role.TOP),
        ]
    }
    for seed in range(20):
        hand = draft_round_hand(
            seed=seed,
            round_number=1,
            rerolls_used=0,
            open_roles=[Role.MID, Role.TOP],
            pools_by_role=pools,
            already_picked_player_ids=set(),
        )
        player_ids = [c.player_id for c in hand]
        assert len(player_ids) == len(set(player_ids))


def test_card_rarity_weights_scale_by_tier():
    cfg = DEFAULT_DRAFT_RARITY
    assert card_rarity_weight(25.0, cfg) == cfg.weight_horrivel
    assert card_rarity_weight(50.0, cfg) == cfg.weight_ruim
    assert card_rarity_weight(65.0, cfg) == cfg.weight_mediano
    assert card_rarity_weight(75.0, cfg) == cfg.weight_bom
    assert card_rarity_weight(85.0, cfg) == cfg.weight_muito_bom
    assert card_rarity_weight(95.0, cfg) == cfg.weight_lendario

    assert cfg.weight_horrivel < cfg.weight_ruim < cfg.weight_mediano < cfg.weight_bom
    assert cfg.weight_bom > cfg.weight_muito_bom > cfg.weight_lendario


def test_draft_rarity_reduces_frequency_of_79_plus_and_90_plus():
    """Simula 500 rodadas de draft e confirma que cartas 79+ e 90+ aparecem com raridade adequada."""
    pools: dict[Role, list[PoolCard]] = {}
    card_id = 1
    # Cria pool representativa com muitas cartas medianas e poucas de topo
    for role in (Role.TOP, Role.JUNGLE, Role.MID, Role.ADC, Role.SUPPORT):
        role_cards = []
        for i in range(40):
            # 20 cartas < 70, 10 cartas 70-78, 8 cartas 79-89, 2 cartas >= 90
            if i < 20:
                ovr = 55.0 + i * 0.5
            elif i < 30:
                ovr = 71.0 + (i - 20) * 0.7
            elif i < 38:
                ovr = 80.0 + (i - 30) * 1.0
            else:
                ovr = 92.0 + (i - 38) * 2.0
            role_cards.append(
                PoolCard(player_season_id=card_id, player_id=card_id, overall=ovr, role=role)
            )
            card_id += 1
        pools[role] = role_cards

    rounds_with_gm = 0  # rodadas com pelo menos uma carta 79-89
    rounds_with_challenger = 0  # rodadas com pelo menos uma carta 90+
    total_rounds = 500

    for s in range(total_rounds):
        hand = draft_round_hand(
            seed=1000 + s,
            round_number=1,
            rerolls_used=0,
            open_roles=[Role.TOP, Role.JUNGLE, Role.MID, Role.ADC, Role.SUPPORT],
            pools_by_role=pools,
            already_picked_player_ids=set(),
        )
        if any(80.0 <= c.overall < 90.0 for c in hand):
            rounds_with_gm += 1
        if any(c.overall >= 90.0 for c in hand):
            rounds_with_challenger += 1

    gm_rate = rounds_with_gm / total_rounds
    challenger_rate = rounds_with_challenger / total_rounds

    # Com a disponibilidade aumentada para competir contra os times mundiais de topo:
    assert gm_rate >= 0.15, f"Taxa de GM observada: {gm_rate:.2%}"
    assert challenger_rate >= 0.05, f"Taxa de Challenger observada: {challenger_rate:.2%}"


def test_custom_rarity_config_is_respected():
    # Configuração onde cartas 90+ têm peso 0 (nunca aparecem)
    zero_challenger_cfg = DraftRarityConfig(weight_lendario=0.0)
    pools = {
        Role.MID: [
            PoolCard(player_season_id=1, player_id=1, overall=60.0, role=Role.MID),
            PoolCard(player_season_id=2, player_id=2, overall=98.0, role=Role.MID),
        ]
    }
    for s in range(20):
        hand = draft_round_hand(
            seed=s,
            round_number=1,
            rerolls_used=0,
            open_roles=[Role.MID],
            pools_by_role=pools,
            already_picked_player_ids=set(),
            rarity_config=zero_challenger_cfg,
        )
        assert hand[0].overall == 60.0


def test_draft_rarity_config_6_tiers_defaults():
    cfg = DEFAULT_DRAFT_RARITY
    assert cfg.weight_horrivel == 2.0
    assert cfg.weight_ruim == 8.0
    assert cfg.weight_mediano == 35.0
    assert cfg.weight_bom == 65.0
    assert cfg.weight_muito_bom == 45.0
    assert cfg.weight_lendario == 25.0


def test_card_rarity_weight_matches_exact_brackets():
    cfg = DEFAULT_DRAFT_RARITY
    # Horrível (0 a 39.9)
    assert card_rarity_weight(0.0, cfg) == 2.0
    assert card_rarity_weight(39.9, cfg) == 2.0

    # Ruim (40.0 a 59.9)
    assert card_rarity_weight(40.0, cfg) == 8.0
    assert card_rarity_weight(59.9, cfg) == 8.0

    # Mediano (60.0 a 69.9)
    assert card_rarity_weight(60.0, cfg) == 35.0
    assert card_rarity_weight(69.9, cfg) == 35.0

    # Bom (70.0 a 79.9)
    assert card_rarity_weight(70.0, cfg) == 65.0
    assert card_rarity_weight(79.9, cfg) == 65.0

    # Muito Bom (80.0 a 89.9)
    assert card_rarity_weight(80.0, cfg) == 45.0
    assert card_rarity_weight(89.9, cfg) == 45.0

    # Lendário (90.0 a 100.0)
    assert card_rarity_weight(90.0, cfg) == 25.0
    assert card_rarity_weight(100.0, cfg) == 25.0


def test_challenger_rarity_reduces_high_tier_frequency():
    from src.manager.domain.draft import CHALLENGER_DRAFT_RARITY

    pool = [
        PoolCard(player_season_id=i, player_id=i, overall=92.0, role=Role.MID)
        for i in range(1, 10)
    ] + [
        PoolCard(player_season_id=i, player_id=i, overall=65.0, role=Role.MID)
        for i in range(10, 60)
    ]
    pools = {r: pool for r in [Role.TOP, Role.JUNGLE, Role.MID, Role.ADC, Role.SUPPORT]}

    high_normal = 0
    high_challenger = 0
    for s in range(50):
        h_norm = draft_round_hand(
            seed=s,
            round_number=1,
            rerolls_used=0,
            open_roles=[Role.MID],
            pools_by_role=pools,
            already_picked_player_ids=set(),
            rarity_config=DEFAULT_DRAFT_RARITY,
        )
        h_chal = draft_round_hand(
            seed=s,
            round_number=1,
            rerolls_used=0,
            open_roles=[Role.MID],
            pools_by_role=pools,
            already_picked_player_ids=set(),
            rarity_config=CHALLENGER_DRAFT_RARITY,
        )
        if any(c.overall >= 90.0 for c in h_norm):
            high_normal += 1
        if any(c.overall >= 90.0 for c in h_chal):
            high_challenger += 1

    assert high_challenger < high_normal

