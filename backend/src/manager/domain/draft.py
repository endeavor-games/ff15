"""DraftMachine — geração determinística dos pacotes e mãos de draft.

Puro: sem I/O, sem SQLAlchemy. A mão de cada rodada é função pura de
(seed, round_number, rerolls_used, open_roles, already_picked_player_ids).
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass

import numpy as np

from src.shared_kernel.value_objects import Role

_PACK_SIZE = 3
_ROUND_HAND_SIZE = 5


@dataclass(frozen=True)
class PoolCard:
    player_season_id: int
    player_id: int
    overall: float
    role: Role = Role.TOP


@dataclass(frozen=True)
class DraftRarityConfig:
    """Pesos de probabilidade para amostragem no draft por faixa de Overall."""
    weight_horrivel: float = 2.0    # 0 a 39.9 (Ferro / Bronze / Prata)
    weight_ruim: float = 8.0        # 40.0 a 59.9 (Ouro / Platina)
    weight_mediano: float = 35.0    # 60.0 a 69.9 (Esmeralda)
    weight_bom: float = 65.0        # 70.0 a 79.9 (Mestre)
    weight_muito_bom: float = 45.0  # 80.0 a 89.9 (Grão-Mestre)
    weight_lendario: float = 25.0   # 90.0 a 100.0 (Desafiante)


DEFAULT_DRAFT_RARITY = DraftRarityConfig()

CHALLENGER_DRAFT_RARITY = DraftRarityConfig(
    weight_horrivel=3.0,
    weight_ruim=12.0,
    weight_mediano=45.0,
    weight_bom=60.0,
    weight_muito_bom=28.0,
    weight_lendario=14.0,
)


def get_rarity_config_for_difficulty(difficulty: str) -> DraftRarityConfig:
    if difficulty == "challenger":
        return CHALLENGER_DRAFT_RARITY
    return DEFAULT_DRAFT_RARITY


def card_rarity_weight(
    ovr: float, config: DraftRarityConfig = DEFAULT_DRAFT_RARITY
) -> float:
    """Retorna o peso de probabilidade de uma carta baseado no seu Overall."""
    if ovr >= 90.0:
        return config.weight_lendario
    if ovr >= 80.0:
        return config.weight_muito_bom
    if ovr >= 70.0:
        return config.weight_bom
    if ovr >= 60.0:
        return config.weight_mediano
    if ovr >= 40.0:
        return config.weight_ruim
    return config.weight_horrivel


def _weighted_choice_index(
    rng: np.random.Generator,
    cards: list[PoolCard],
    config: DraftRarityConfig = DEFAULT_DRAFT_RARITY,
) -> int:
    """Escolhe o índice de uma carta usando o vetor de probabilidades normalizado."""
    if not cards:
        raise ValueError("cards não pode ser vazio")
    if len(cards) == 1:
        return 0
    weights = np.array(
        [card_rarity_weight(c.overall, config) for c in cards], dtype=np.float64
    )
    total = weights.sum()
    if total <= 0 or np.isnan(total):
        probs = None
    else:
        probs = weights / total
    return int(rng.choice(len(cards), p=probs))


def _seed_for(seed: int, role: Role) -> int:
    h = hashlib.sha256(f"{seed}:{role.value}".encode()).digest()
    return int.from_bytes(h[:8], "big")


def _seed_for_round(seed: int, round_number: int, rerolls_used: int) -> int:
    h = hashlib.sha256(f"{seed}:round:{round_number}:reroll:{rerolls_used}".encode()).digest()
    return int.from_bytes(h[:8], "big")


def draft_pack(
    seed: int,
    role: Role,
    reroll_count: int,
    pool: list[PoolCard],
    rarity_config: DraftRarityConfig = DEFAULT_DRAFT_RARITY,
) -> list[int]:
    rng = np.random.default_rng(_seed_for(seed, role))
    ordered = sorted(pool, key=lambda c: c.player_season_id)
    seen_players: set[int] = set()
    pack: list[PoolCard] = []
    for _ in range(reroll_count + 1):
        available = [c for c in ordered if c.player_id not in seen_players]
        pack = []
        picked_players: set[int] = set()
        while available and len(pack) < _PACK_SIZE:
            idx = _weighted_choice_index(rng, available, rarity_config)
            chosen = available[idx]
            pack.append(chosen)
            picked_players.add(chosen.player_id)
            available = [c for c in available if c.player_id not in picked_players]
        seen_players.update(picked_players)
    return [c.player_season_id for c in pack]


def _one_hand(
    seed: int,
    round_number: int,
    reroll_index: int,
    open_roles: list[Role],
    pools_by_role: dict[Role, list[PoolCard]],
    excluded_player_ids: set[int],
    rarity_config: DraftRarityConfig = DEFAULT_DRAFT_RARITY,
) -> list[PoolCard]:
    """Uma única mão de 5 cartas pra (round_number, reroll_index), excluindo
    `excluded_player_ids`. Helper puro de `draft_round_hand` — sem dedup entre
    re-rolls (isso é responsabilidade da chamadora)."""
    rng = np.random.default_rng(_seed_for_round(seed, round_number, reroll_index))

    available_by_role: dict[Role, list[PoolCard]] = {}
    for r in open_roles:
        role_cards = sorted(pools_by_role.get(r, []), key=lambda c: c.player_season_id)
        available_by_role[r] = [c for c in role_cards if c.player_id not in excluded_player_ids]

    hand: list[PoolCard] = []
    seen_in_hand: set[int] = set()

    # Garantir pelo menos 1 carta de cada role aberta, se possível (ordem canônica antes do shuffle)
    roles_order = sorted(open_roles, key=lambda r: r.value)
    rng.shuffle(roles_order)

    for r in roles_order:
        candidates = [c for c in available_by_role[r] if c.player_id not in seen_in_hand]
        if candidates and len(hand) < _ROUND_HAND_SIZE:
            idx = _weighted_choice_index(rng, candidates, rarity_config)
            picked = candidates[idx]
            hand.append(picked)
            seen_in_hand.add(picked.player_id)

    # Preencher as vagas restantes até 5 cartas sorteando entre todas as roles abertas
    all_candidates: list[PoolCard] = []
    for r in open_roles:
        all_candidates.extend(available_by_role[r])
    all_candidates.sort(key=lambda c: c.player_season_id)

    while len(hand) < _ROUND_HAND_SIZE:
        remaining = [c for c in all_candidates if c.player_id not in seen_in_hand]
        if not remaining:
            break
        idx = _weighted_choice_index(rng, remaining, rarity_config)
        picked = remaining[idx]
        hand.append(picked)
        seen_in_hand.add(picked.player_id)

    return hand


def draft_round_hand(
    seed: int,
    round_number: int,
    rerolls_used: int,
    open_roles: list[Role],
    pools_by_role: dict[Role, list[PoolCard]],
    already_picked_player_ids: set[int],
    rarity_config: DraftRarityConfig = DEFAULT_DRAFT_RARITY,
) -> list[PoolCard]:
    """Retorna as 5 cartas (ou menos se esgotado) oferecidas na rodada atual.

    Determinístico sobre (seed, round_number, rerolls_used). Garante
    representação para as roles vagas e deduplicação por player_id — tanto
    contra jogadores já pickados quanto entre re-rolls sucessivos DA MESMA
    rodada: regenera as mãos 0..rerolls_used em sequência, acumulando quem já
    foi mostrado nesta rodada, pra um re-roll nunca devolver a carta que
    acabou de ser recusada.
    """
    if not open_roles:
        return []

    hand: list[PoolCard] = []
    seen_this_round: set[int] = set()
    for reroll_index in range(rerolls_used + 1):
        hand = _one_hand(
            seed,
            round_number,
            reroll_index,
            open_roles,
            pools_by_role,
            already_picked_player_ids | seen_this_round,
            rarity_config=rarity_config,
        )
        seen_this_round.update(c.player_id for c in hand)

    return hand
