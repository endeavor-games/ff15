"""Lances de um jogo já decidido: puro e semeado, sem I/O.

Quem vence vem de fora. Aqui só se decide como: quem sai na frente nas rotas e
nos objetivos (pelas chances que o CarryOverEngine calculou), quem abate quem e
o que cada time derruba. Placar e textos saem desta lista, nunca o contrário.
"""
from __future__ import annotations

import numpy as np

from src.shared_kernel.value_objects import Role
from src.simulation.domain.entities import Kill, TimelineEvent

LANES = ("top", "mid", "bot")
#: Minutos entre dois lances. Maior que a volta de quem morreu, que vai a 1 min.
MIN_GAP = 1.2
#: Chance de um lance sair para quem está melhor naquela fase.
FAVOR = 0.75
KILL_WEIGHT = {Role.TOP: 1.0, Role.JUNGLE: 1.0, Role.MID: 1.3, Role.ADC: 1.4, Role.SUPPORT: 0.4}
#: Quem está por perto nas lutas da fase de rotas.
NEARBY = {
    "top": (Role.TOP, Role.JUNGLE),
    "mid": (Role.MID, Role.JUNGLE),
    "bot": (Role.ADC, Role.SUPPORT, Role.JUNGLE),
}
GOLD = {"tower": 650, "dragon": 300, "baron": 1800}
KILL_GOLD = 300
#: Parte da desvantagem que um abate devolve a quem está atrás.
COMEBACK = 0.12
#: Vantagem mínima de quem derruba o Nexus.
FINAL_LEAD = 1000


def _other(side: str) -> str:
    return "b" if side == "a" else "a"


def _sign(side: str) -> int:
    return 1 if side == "a" else -1


def _kills(
    rng: np.random.Generator,
    side: str,
    won: int,
    lost: int,
    group: tuple[Role, ...],
    power: dict[str, dict[Role, float]],
) -> list[Kill]:
    alive = {"a": list(group), "b": list(group)}
    order = [side] * won
    for _ in range(lost):
        order.insert(int(rng.integers(0, len(order))), _other(side))

    kills: list[Kill] = []
    for s in order:
        mine, theirs = alive[s], alive[_other(s)]
        weights = np.array([KILL_WEIGHT[r] * power[s][r] ** 2 for r in mine])
        killer = mine[int(rng.choice(len(mine), p=weights / weights.sum()))]
        victim = theirs.pop(int(rng.integers(0, len(theirs))))
        rest = [r for r in mine if r != killer]
        count = int(rng.integers(0, min(len(rest), 3) + 1))
        assists = [rest[int(i)] for i in rng.choice(len(rest), size=count, replace=False)] if count else []
        if Role.SUPPORT in rest and Role.SUPPORT not in assists and rng.random() < 0.6:
            assists.append(Role.SUPPORT)
        kills.append(Kill(s, killer.value, victim.value, [r.value for r in assists]))
    return kills


def _minutes(
    rng: np.random.Generator, count: int, start: float, stop: float, dragon: int | None = None
) -> list[float]:
    slack = (stop - start) - MIN_GAP * (count - 1)
    out = [start + c + MIN_GAP * i for i, c in enumerate(np.sort(rng.random(count)) * slack)]
    if dragon is not None and out[dragon] < 5:
        # O dragão nasce aos 5 minutos; o que vem depois anda junto.
        late = 5 - out[dragon]
        out[dragon:] = [m + late for m in out[dragon:]]
    return [float(m) for m in out]


def build_timeline(
    probs: list[float],
    winner_is_a: bool,
    overalls_a: dict[Role, float],
    overalls_b: dict[Role, float],
    rng: np.random.Generator,
) -> list[TimelineEvent]:
    """`probs`: chance do time A em cada fase (rotas, objetivos, luta final)."""
    winner = "a" if winner_is_a else "b"
    power = {"a": overalls_a, "b": overalls_b}
    laning, objectives = ("a" if rng.random() < p else "b" for p in probs[:2])
    # Jogo decidido acaba cedo; jogo apertado se alonga.
    decisiveness = abs(2 * probs[2] - 1)
    end = float(np.clip(38 - 12 * decisiveness + rng.uniform(-2, 2), 26, 39.5))

    def favored(side: str) -> str:
        return side if rng.random() < FAVOR else _other(side)

    early = [("fight", favored(laning)), ("dragon", favored(laning)), ("fight", laning), ("tower", laning)]
    mid = [("fight", objectives), ("dragon", favored(objectives)), ("tower", objectives)]
    extra = int(rng.integers(0, 3))
    if extra == 0:
        early.insert(1, ("fight", favored(laning)))
    elif extra == 1:
        mid.append(("fight", favored(objectives)))
    else:
        mid.append(("tower", favored(objectives)))
    baron = favored(winner)
    late = [("baron", baron), ("tower", baron), ("fight", winner), ("tower", winner), ("nexus", winner)]
    if end > 33:
        late.insert(2, ("fight", favored(winner)))

    #: Rota que o vencedor abre até o Nexus.
    path = LANES[int(rng.integers(0, 3))]
    minutes = [
        *_minutes(rng, len(early), 2.5, 12.5, dragon=early.index(next(e for e in early if e[0] == "dragon"))),
        *_minutes(rng, len(mid), 14, 19.5),
        *_minutes(rng, len(late), 21, end)[:-1],
        end,
    ]
    plan = [(phase, *e) for phase, events in enumerate((early, mid, late)) for e in events]
    last_fight, last_push = len(plan) - 3, len(plan) - 2

    gold = 0
    fallen = {"a": dict.fromkeys(LANES, 0), "b": dict.fromkeys(LANES, 0)}
    events: list[TimelineEvent] = []
    for i, ((phase, kind, side), minute) in enumerate(zip(plan, minutes, strict=True)):
        down = fallen[_other(side)]
        place, kills, stolen = "river", [], False

        if kind == "fight":
            if i == last_fight:
                place, won, lost = "mid", int(rng.integers(4, 6)), int(rng.integers(0, 3))
            elif phase == 0:
                place, won, lost = LANES[int(rng.integers(0, 3))], 2 if rng.random() < 0.3 else 1, 0
            else:
                place = (*LANES, "river")[int(rng.integers(0, 4))]
                won, lost = (2, int(rng.integers(0, 3))) if phase == 1 else (
                    int(rng.integers(2, 4)), int(rng.integers(0, 2)))
            kills = _kills(rng, side, won, lost, tuple(Role) if phase else NEARBY[place], power)
        elif kind == "baron":
            won = int(rng.integers(0, 3))
            kills = _kills(rng, side, won, min(int(rng.integers(0, 2)), won), tuple(Role), power)
            stolen = _sign(side) * gold < -1500 and rng.random() < 0.5
        elif kind == "tower":
            standing = [lane for lane in LANES if down[lane] < 3]
            place = path if side == winner and phase and path in standing else (
                standing[int(rng.integers(0, len(standing)))])
            down[place] += 1
        elif kind == "nexus":
            place = "base"

        for k in kills:
            behind = max(0, -_sign(k.side) * gold)
            gold += _sign(k.side) * int(KILL_GOLD + behind * COMEBACK)
        gold += _sign(side) * GOLD.get(kind, 0)
        if kind == "nexus":
            gold = _sign(side) * max(_sign(side) * gold, FINAL_LEAD)
        events.append(TimelineEvent(round(minute, 2), kind, side, place, kills, stolen, gold))

        if i == last_push:
            # O que faltava na rota cai no mesmo avanço, antes do Nexus.
            for n in range(1, 4 - down[path]):
                gold += _sign(side) * GOLD["tower"]
                events.append(TimelineEvent(round(minute + 0.25 * n, 2), "tower", side, path, gold=gold))
    return events
