"""As regras que os lances de todo jogo obedecem, sobre centenas de sementes."""
from collections import Counter
from functools import cache

import numpy as np

from src.shared_kernel.value_objects import Role
from src.simulation.domain.timeline import build_timeline

_TEAMS = ((70, 70), (95, 60), (60, 95), (80, 78), (99, 40))


def _one(seed: int, a: float = 70, b: float = 70):
    d = a - b
    probs = [1 / (1 + 10 ** (-x / 12)) for x in (d, d * 1.5, d * 1.8)]
    winner_is_a = bool(np.random.default_rng(seed).random() < probs[2])
    events = build_timeline(
        probs, winner_is_a, dict.fromkeys(Role, float(a)), dict.fromkeys(Role, float(b)),
        np.random.default_rng([seed, 1, 1]),
    )
    return ("a" if winner_is_a else "b"), events


@cache
def _games():
    return [_one(seed, a, b) for a, b in _TEAMS for seed in range(300)]


def _behind(win: str, gold: int) -> int:
    return -gold if win == "a" else gold


def test_events_are_in_order_and_end_with_the_winner_at_the_nexus():
    for win, events in _games():
        minutes = [e.minute for e in events]
        assert minutes == sorted(set(minutes))
        assert (events[-1].kind, events[-1].side, events[-1].place) == ("nexus", win, "base")


def test_size_kills_and_duration_stay_in_range():
    for _, events in _games():
        assert 10 <= len(events) <= 16
        assert 8 <= sum(len(e.kills) for e in events) <= 26
        assert 24 <= events[-1].minute <= 40


def test_nobody_acts_while_dead():
    for _, events in _games():
        back: dict[tuple[str, str], float] = {}
        for e in events:
            for k in e.kills:
                other = "b" if k.side == "a" else "a"
                acting = [(k.side, k.killer), (other, k.victim), *((k.side, r) for r in k.assists)]
                assert all(back.get(p, 0) <= e.minute for p in acting)
                assert k.killer not in k.assists
                assert len(set(k.assists)) == len(k.assists)
                back[(other, k.victim)] = e.minute + 0.2 + 0.02 * e.minute


def test_towers_fall_up_to_three_per_lane_and_one_lane_is_open():
    for win, events in _games():
        fallen = Counter((e.side, e.place) for e in events if e.kind == "tower")
        assert max(fallen.values()) == 3
        assert any(side == win and n == 3 for (side, _), n in fallen.items())


def test_objectives_respect_their_minutes():
    for _, events in _games():
        assert all(e.minute >= 5 for e in events if e.kind == "dragon")
        assert all(e.minute >= 20 for e in events if e.kind == "baron")


def test_winner_finishes_ahead_in_gold():
    for win, events in _games():
        assert _behind(win, events[-1].gold) < 0


def test_same_seed_repeats_and_other_seed_differs():
    assert _one(seed=5) == _one(seed=5)
    assert _one(seed=5) != _one(seed=6)


def test_there_are_comebacks():
    comebacks = sum(max(_behind(win, e.gold) for e in events) > 1500 for win, events in _games())
    assert comebacks > 0.1 * len(_games())
