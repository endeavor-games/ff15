"""Gera `frontend/tests/lib/live-games.mjs`: um jogo comum, o menor e o maior (em lances) de 400.

Uso (de `backend/`): `python -m scripts.live_fixtures`
"""
import json
from dataclasses import asdict
from pathlib import Path

import numpy as np

from src.shared_kernel.value_objects import Role
from src.simulation.domain.services import CarryOverEngine
from src.simulation.domain.timeline import build_timeline

OUT = Path("../frontend/tests/lib/live-games.mjs")


def main() -> None:
    a, b = 75.0, 70.0
    k = CarryOverEngine().k
    probs = [1 / (1 + 10 ** (-x / k)) for x in (a - b, (a - b) * 1.5, (a - b) * 1.8)]
    games = []
    for seed in range(400):
        winner_is_a = bool(np.random.default_rng(seed).random() < probs[2])
        events = build_timeline(probs, winner_is_a, dict.fromkeys(Role, a), dict.fromkeys(Role, b),
                                np.random.default_rng([seed, 1, 1]))
        games.append([asdict(e) for e in events])
    games.sort(key=len)
    picks = {"common": games[len(games) // 2], "smallest": games[0], "largest": games[-1]}
    lines = ["// Gerado por `python -m scripts.live_fixtures` (de backend/): um jogo comum, o menor e o maior de 400."]
    lines += [f"export const {name} = {json.dumps(g, ensure_ascii=False)};" for name, g in picks.items()]
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
