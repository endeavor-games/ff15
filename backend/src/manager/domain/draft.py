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


def _seed_for(seed: int, role: Role) -> int:
    h = hashlib.sha256(f"{seed}:{role.value}".encode()).digest()
    return int.from_bytes(h[:8], "big")


def _seed_for_round(seed: int, round_number: int, rerolls_used: int) -> int:
    h = hashlib.sha256(f"{seed}:round:{round_number}:reroll:{rerolls_used}".encode()).digest()
    return int.from_bytes(h[:8], "big")


def draft_pack(
    seed: int, role: Role, reroll_count: int, pool: list[PoolCard]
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
            chosen = available[int(rng.choice(len(available)))]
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
            idx = int(rng.choice(len(candidates)))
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
        idx = int(rng.choice(len(remaining)))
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
            seed, round_number, reroll_index, open_roles, pools_by_role,
            already_picked_player_ids | seen_this_round,
        )
        seen_this_round.update(c.player_id for c in hand)

    return hand
