"""As regras que os lances de todo jogo obedecem, sobre centenas de sementes."""
from collections import Counter
from functools import cache

import numpy as np

from src.shared_kernel.value_objects import Role
from src.simulation.domain.services import CarryOverEngine
from src.simulation.domain.timeline import _build, build_timeline

_TEAMS = ((70, 70), (95, 60), (60, 95), (80, 78), (99, 40))


#: Diferenças de força espalhadas como as dos times de uma mesma temporada.
_LEAGUE = (1, 3, 5, 7, 9, 11, 13, 16, 19, 23, 27, 33)
LANES = ("top", "mid", "bot")


def _args(seed: int, a: float, b: float):
    d = a - b
    k = CarryOverEngine().k
    probs = [1 / (1 + 10 ** (-x / k)) for x in (d, d * 1.5, d * 1.8)]
    winner_is_a = bool(np.random.default_rng(seed).random() < probs[2])
    return (probs, winner_is_a, dict.fromkeys(Role, float(a)), dict.fromkeys(Role, float(b)),
            np.random.default_rng([seed, 1, 1]))


def _one(seed: int, a: float = 70, b: float = 70):
    args = _args(seed, a, b)
    return ("a" if args[1] else "b"), build_timeline(*args)


@cache
def _games():
    return [_one(seed, a, b) for a, b in _TEAMS for seed in range(400)]


@cache
def _league():
    """(vencedor, lances, jogo real copiado) em confrontos de uma temporada."""
    out = []
    for d in _LEAGUE:
        for seed in range(150):
            args = _args(seed, 60 + d, 60)
            out.append((("a" if args[1] else "b"), *_build(*args)))
    return out


def _other(side: str) -> str:
    return "b" if side == "a" else "a"


def _behind(win: str, gold: int) -> int:
    return -gold if win == "a" else gold


def test_events_are_in_order_and_end_with_the_winner_at_the_nexus():
    for win, events in _games():
        minutes = [e.minute for e in events]
        assert minutes == sorted(set(minutes))
        assert (events[-1].kind, events[-1].side, events[-1].place) == ("nexus", win, "base")


def test_size_kills_and_duration_stay_in_range():
    for _, events in _games():
        assert len(events) <= 70
        assert 20 <= events[-1].minute <= 50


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
        fallen = Counter((e.side, e.place) for e in events if e.kind == "tower" and e.place in LANES)
        assert max(fallen.values()) == 3
        assert any(side == win and n == 3 for (side, _), n in fallen.items())


def test_structures_fall_in_order():
    for win, events in _games():
        towers = {s: dict.fromkeys(LANES, 0) for s in "ab"}
        inhibitor: dict[tuple[str, str], float] = {}
        nexus_towers = dict.fromkeys("ab", 0)
        for e in events:
            owner = _other(e.side)
            if e.kind == "tower" and e.place in LANES:
                assert towers[owner][e.place] < 3
                towers[owner][e.place] += 1
            elif e.kind == "inhibitor":
                assert towers[owner][e.place] == 3
                assert e.minute >= inhibitor.get((owner, e.place), -99) + 5
                inhibitor[(owner, e.place)] = e.minute
            elif e.kind == "tower":
                assert e.place == "base"
                assert any(e.minute < inhibitor.get((owner, lane), -99) + 5 for lane in LANES)
                nexus_towers[owner] += 1
                assert nexus_towers[owner] <= 2
            elif e.kind == "nexus":
                assert nexus_towers[owner] == 2 and e is events[-1]


def test_inhibitor_that_came_back_falls_again():
    for _, events in _games():
        for e in (e for e in events if e.kind == "tower" and e.place == "base"):
            down = [i.minute for i in events if i.kind == "inhibitor" and i.side == e.side and i.minute <= e.minute]
            assert down and e.minute - max(down) < 5


def test_objectives_wait_for_their_spawn():
    for _, events in _games():
        dragons = [e for e in events if e.kind == "dragon"]
        elders = [e for e in events if e.kind == "elder"]
        barons = [e for e in events if e.kind == "baron"]
        assert all(e.minute >= 5 for e in dragons)
        assert all(b.minute >= a.minute + 5 for a, b in zip(dragons, dragons[1:]))
        if elders:
            soul = next(d for i, d in enumerate(dragons) if sum(x.side == d.side for x in dragons[: i + 1]) == 4)
            assert elders[0].minute >= soul.minute + 6
            assert dragons[-1] is soul
        assert all(b.minute >= a.minute + 6 for a, b in zip(elders, elders[1:]))
        assert all(14 <= e.minute < 20 for e in events if e.kind == "herald")
        assert all(e.minute >= 20 for e in barons)
        assert all(b.minute >= a.minute + 6 for a, b in zip(barons, barons[1:]))


def test_objectives_are_a_minute_apart():
    for _, events in _games():
        pits = [e.minute for e in events if e.kind in ("dragon", "elder", "herald", "baron")]
        assert all(b - a >= 1 for a, b in zip(pits, pits[1:]))


def test_no_outer_tower_before_eleven():
    for _, events in _games():
        assert all(e.minute >= 11 for e in events if e.kind == "tower")


def test_counts_follow_real_games():
    games = _league()
    w = [win for win, _, _ in games]
    ev = [events for _, events, _ in games]

    def mean(values):
        return float(np.mean(list(values)))

    def near(got, real):
        assert abs(got - real) <= 0.1 * real, (got, real)

    near(mean(e[-1].minute for e in ev), 31.9)
    near(mean(sum(x.kind == "tower" and x.side == s for x in e) for s, e in zip(w, ev)), 9.2)
    near(mean(sum(x.kind == "tower" and x.side != s for x in e) for s, e in zip(w, ev)), 2.7)
    near(mean(sum(k.side == s for x in e for k in x.kills) for s, e in zip(w, ev)), 19.2)
    near(mean(sum(k.side != s for x in e for k in x.kills) for s, e in zip(w, ev)), 9.0)


def test_unbalanced_games_are_shorter():
    games = _games()
    even = [e[-1].minute for _, e in games[:400]]
    uneven = [e[-1].minute for _, e in games[-400:]]
    assert np.mean(uneven) < np.mean(even) - 3


def test_kill_pace_follows_the_copied_game():
    exact = 0
    for win, events, shape in _league():
        got = [k.side == win for e in events for k in e.kills]
        assert (sum(got), len(got) - sum(got)) == (shape.kills_w[4], shape.kills_l[4])
        marks = []
        for mark in (10, 15, 20, 25):
            got = [k.side == win for e in events if e.minute <= mark for k in e.kills]
            marks.append((sum(got), len(got) - sum(got)))
        exact += marks == list(zip(shape.kills_w[:4], shape.kills_l[:4], strict=True))
    # Em jogo de muitos abates em poucos minutos, quem morreu ainda não voltou e a luta passa da marca.
    assert exact >= 0.95 * len(_league())


def test_winner_finishes_ahead_in_gold():
    for win, events in _games():
        assert _behind(win, events[-1].gold) < 0


def test_same_seed_repeats_and_other_seed_differs():
    assert _one(seed=5) == _one(seed=5)
    assert _one(seed=5) != _one(seed=6)


def test_there_are_comebacks():
    comebacks = sum(max(_behind(win, e.gold) for e in events) > 1500 for win, events in _games())
    # Nos jogos reais, 7,7% dos vencedores estavam mais de 1.500 de ouro atrás aos 15 minutos.
    assert comebacks > 0.05 * len(_games())
