"""Jogos reais da Oracle's Elixir: cada jogo simulado copia o formato de um parecido.

A tabela vem de `python -m scripts.oe_game_shapes`. Tudo do ponto de vista do vencedor.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

#: Limites de diferença de ouro aos 15 min, em módulo, entre as quatro faixas de desequilíbrio.
BANDS: tuple[float, ...] = (1000, 3000, 6000)


@dataclass(frozen=True)
class GameShape:
    minutes: float
    kills_w: tuple[int, ...]   # acumulado aos 10, 15, 20, 25 e no fim
    kills_l: tuple[int, ...]
    towers_w: int
    towers_l: int
    inhibitors_w: int
    inhibitors_l: int
    dragons_w: int
    dragons_l: int
    elders_w: int
    elders_l: int
    heralds_w: int
    heralds_l: int
    barons_w: int
    barons_l: int
    first: dict[str, str | None]  # "blood" | "dragon" | "tower" | "baron" -> "w" | "l" | None
    gd15: int


def _load() -> tuple[GameShape, ...]:
    data = json.loads((Path(__file__).parent / "game_shapes.json").read_text(encoding="utf-8"))
    shapes = (dict(zip(data["fields"], row, strict=True)) for row in data["shapes"])
    return tuple(
        GameShape(**{**s, "kills_w": tuple(s["kills_w"]), "kills_l": tuple(s["kills_l"])}) for s in shapes
    )


SHAPES: tuple[GameShape, ...] = _load()


def band_of(gd15: int) -> int:
    return sum(abs(gd15) > b for b in BANDS)


def pick_shape(rng: np.random.Generator, band: int, winner_ahead_at_15: bool) -> GameShape:
    same_band = [s for s in SHAPES if band_of(s.gd15) == band]
    both = [s for s in same_band if (s.gd15 > 0) == winner_ahead_at_15]
    pool = both or same_band or list(SHAPES)
    return pool[int(rng.integers(0, len(pool)))]
