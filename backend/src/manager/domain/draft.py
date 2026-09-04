"""DraftMachine — geração determinística dos pacotes de draft.

Puro: sem I/O, sem SQLAlchemy. O pacote de um role é função de
(run.seed, role, reroll_count) + o pool daquele role. Regenera os pacotes
0..reroll_count em sequência pra aplicar o dedup por role.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass

import numpy as np

from src.shared_kernel.value_objects import Role

_PACK_SIZE = 3


@dataclass(frozen=True)
class PoolCard:
    player_season_id: int
    player_id: int
    overall: float


def _seed_for(seed: int, role: Role) -> int:
    h = hashlib.sha256(f"{seed}:{role.value}".encode()).digest()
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
