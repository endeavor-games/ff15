"""Lances de um jogo já decidido: puro e semeado, sem I/O.

Quem vence vem de fora. Aqui se decide como: o jogo copia o formato de um jogo
real parecido (duração, abates, torres e objetivos, de `game_shapes`) e monta os
lances sobre as regras do mapa: estruturas em ordem e cada objetivo só depois de
nascer. Placar e textos saem desta lista, nunca o contrário.
"""
from __future__ import annotations

import math

import numpy as np

from src.shared_kernel.value_objects import Role
from src.simulation.domain.entities import Kill, TimelineEvent
from src.simulation.domain.game_shapes import GameShape, pick_shape
from src.simulation.domain.services import CarryOverEngine

LANES = ("top", "mid", "bot")
KILL_WEIGHT = {Role.TOP: 1.0, Role.JUNGLE: 1.0, Role.MID: 1.3, Role.ADC: 1.4, Role.SUPPORT: 0.4}
#: Quem está por perto nas lutas da fase de rotas.
NEARBY = {
    "top": (Role.TOP, Role.JUNGLE),
    "mid": (Role.MID, Role.JUNGLE),
    "bot": (Role.ADC, Role.SUPPORT, Role.JUNGLE),
}
GOLD = {"tower": 650, "dragon": 300, "baron": 1800, "inhibitor": 50, "herald": 300, "elder": 500}
KILL_GOLD = 300
#: Parte da desvantagem que um abate devolve a quem está atrás.
COMEBACK = 0.12
#: Vantagem mínima de quem derruba o Nexus.
FINAL_LEAD = 1000
#: Limites entre as quatro faixas de desequilíbrio, em pontos de nota de diferença nas rotas,
#: levados para a escala do motor (log10 da razão de chances).
#: Com eles, os confrontos de uma temporada caem nas faixas na proporção dos jogos reais.
BAND_LIMITS = tuple(points / CarryOverEngine.k for points in (6.6, 20, 34))
#: Minutos entre dois lances: cada lance ocupa uma casa desta largura.
SLOT = 0.3
#: Horário em que cada objetivo nasce e o tempo até nascer de novo.
DRAGON_AT, DRAGON_EVERY, ELDER_EVERY = 5.0, 5.0, 6.0
HERALD_AT, HERALD_UNTIL = 14.0, 20.0
BARON_AT, BARON_EVERY = 20.0, 6.0
#: Menor distância entre dois objetivos, em minutos: ninguém chega de um poço ao outro antes disso.
PIT_GAP = 1.0
#: As placas protegem a torre externa até aqui.
FIRST_TOWER_AT = 11.0
#: Marcas em que a tabela guarda os abates acumulados.
MARKS = (10, 15, 20, 25)
#: Fase de rotas: até aqui, as lutas são de rota.
LANING_UNTIL = 14.0


def _other(side: str) -> str:
    return "b" if side == "a" else "a"


def _sign(side: str) -> int:
    return 1 if side == "a" else -1


def _back(minute: float) -> float:
    """Quando volta quem morreu agora."""
    return minute + 0.2 + 0.02 * minute


class _Slots:
    """Casas de `SLOT` minutos; nenhum lance divide casa com outro."""

    def __init__(self, last: int):
        self.taken: set[int] = set()
        self.last = last

    def take(self, k: int) -> int:
        self.taken.add(k)
        return k

    def up(self, minute: float, before: int | None = None) -> int | None:
        k = math.ceil(minute / SLOT - 1e-9)
        while k in self.taken:
            k += 1
        return self.take(k) if k < (before or self.last) else None

    def near(self, minute: float, lo: float, hi: float) -> int | None:
        first, last = math.floor(lo / SLOT + 1e-9) + 1, min(math.floor(hi / SLOT + 1e-9), self.last - 1)
        free = [k for k in range(first, last + 1) if k not in self.taken]
        return self.take(min(free, key=lambda k: abs(k * SLOT - minute))) if free else None


def _weighted(rng: np.random.Generator, left: dict[str, int]) -> str:
    total = left["w"] + left["l"]
    return "w" if rng.random() * total < left["w"] else "l"


def _lanes(rng: np.random.Generator, towers: int, inhibitors: int) -> dict[str, int]:
    """Quantas estruturas caem em cada rota (3 torres, depois o inibidor = 4)."""
    order = [LANES[int(i)] for i in rng.permutation(3)]
    opened = min(inhibitors, towers // 3, 3)
    plan = {lane: 4 if i < opened else 0 for i, lane in enumerate(order)}
    left = min(towers - 3 * opened, 3 * (3 - opened))
    for _ in range(left):
        open_lanes = [lane for lane in order if plan[lane] < 3]
        weights = np.array([1 + plan[lane] for lane in open_lanes], dtype=float)
        plan[open_lanes[int(rng.choice(len(open_lanes), p=weights / weights.sum()))]] += 1
    return plan


def _kills(
    rng: np.random.Generator,
    counts: dict[str, int],
    alive: dict[str, list[Role]],
    nearby: dict[str, list[Role]],
    power: dict[str, dict[Role, float]],
    first: str | None,
    carry: dict[str, int],
) -> list[Kill]:
    """`alive`: quem está na luta; `nearby`: vivos de fora que chegam se faltar gente."""
    order = [s for s in "ab" for _ in range(counts[s])]
    order = [order[int(i)] for i in rng.permutation(len(order))]
    if first in order:
        order.remove(first)
        order.insert(0, first)
    kills: list[Kill] = []
    for s in order:
        for x in (s, _other(s)):
            if not alive[x] and nearby[x]:
                alive[x].append(nearby[x].pop(0))
        mine, theirs = alive[s], alive[_other(s)]
        if not mine or not theirs:
            carry[s] += 1
            continue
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


def _band(probs: list[float]) -> int:
    p = min(max(probs[0], 1e-9), 1 - 1e-9)
    return sum(abs(math.log10(p / (1 - p))) > limit for limit in BAND_LIMITS)


def _build(
    probs: list[float],
    winner_is_a: bool,
    overalls_a: dict[Role, float],
    overalls_b: dict[Role, float],
    rng: np.random.Generator,
) -> tuple[list[TimelineEvent], GameShape]:
    winner = "a" if winner_is_a else "b"
    side = {"w": winner, "l": _other(winner)}
    power = {"a": overalls_a, "b": overalls_b}
    _, objectives = ("a" if rng.random() < p else "b" for p in probs[:2])
    shape = pick_shape(rng, _band(probs), objectives == winner)
    # Só para cima: nenhum abate do jogo copiado fica depois do fim.
    end = float(min(max(shape.minutes, 20.0) + rng.uniform(0, 0.6), 49.8))

    # (casa, tipo, quem faz: "w"/"l", lugar, abates por lado ou None)
    plan: list[tuple[int, str, str, str, dict[str, int] | None]] = []
    nexus = math.ceil(end / SLOT)
    slots = _Slots(nexus)

    # O avanço final: o que falta da rota aberta, as duas torres do Nexus e o Nexus.
    lanes_w = _lanes(rng, min(shape.towers_w - 2, 9), max(1, min(shape.inhibitors_w, 3)))
    path = next(lane for lane in LANES if lanes_w[lane] == 4)
    push = [("tower", path), ("inhibitor", path), ("tower", "base"), ("tower", "base")]
    k = slots.take(nexus)
    plan.append((k, "nexus", "w", "base", None))
    for kind, place in reversed(push):
        k = slots.take(k - int(rng.integers(1, 3)))
        plan.append((k, kind, "w", place, None))
    start = k * SLOT

    def lane_falls(who: str, lane: str, n: int, hi: float) -> None:
        towers = min(n, 3)
        minutes = FIRST_TOWER_AT + (hi - FIRST_TOWER_AT) * np.sort(rng.random(towers)) ** 1.3
        after = FIRST_TOWER_AT - 1e-6
        for tier, minute in enumerate(minutes):
            # Deixa casa para as estruturas que ainda caem nesta rota.
            k = slots.near(minute, after, hi - SLOT * (n - tier - 1))
            if k is None:
                return
            plan.append((k, "tower", who, lane, None))
            after = k * SLOT
        if n == 4:
            k = slots.near(after + rng.uniform(0.3, 1), after, hi)
            if k is not None:
                plan.append((k, "inhibitor", who, lane, None))

    # A rota aberta pelo vencedor tem as duas primeiras torres antes do avanço.
    lane_falls("w", path, 2, start - 0.6)

    # Objetivos, cada um depois de nascer.
    last_objective = start - 0.6
    pits: list[float] = []

    def pit(minute: float, before: int | None = None) -> int | None:
        while True:
            close = [m for m in pits if abs(minute - m) < PIT_GAP - 1e-9]
            if close:
                minute = max(close) + PIT_GAP
                continue
            k = slots.up(minute, before)
            if k is None or not any(abs(k * SLOT - m) < PIT_GAP - 1e-9 for m in pits):
                break
            slots.taken.discard(k)
            minute = k * SLOT
        if k is not None:
            pits.append(k * SLOT)
        return k

    left = {"w": shape.dragons_w, "l": shape.dragons_l}
    taken = {"w": 0, "l": 0}
    spawn, soul = DRAGON_AT, None
    while left["w"] + left["l"] and soul is None:
        k = pit(spawn + rng.uniform(0.5, 3))
        if k is None or k * SLOT >= last_objective:
            break
        first = shape.first["dragon"]
        who = first if not any(taken.values()) and first and left[first] else _weighted(rng, left)
        left[who] -= 1
        taken[who] += 1
        plan.append((k, "dragon", who, "river", None))
        spawn = k * SLOT + DRAGON_EVERY
        if taken[who] == 4:
            soul = k * SLOT
    if soul is not None:
        left = {"w": shape.elders_w, "l": shape.elders_l}
        spawn = soul + ELDER_EVERY
        while left["w"] + left["l"]:
            k = pit(spawn + rng.uniform(0.5, 2))
            if k is None or k * SLOT >= last_objective:
                break
            who = _weighted(rng, left)
            left[who] -= 1
            plan.append((k, "elder", who, "river", None))
            spawn = k * SLOT + ELDER_EVERY
    if shape.heralds_w + shape.heralds_l:
        k = pit(rng.uniform(HERALD_AT, HERALD_UNTIL - 0.5), before=math.ceil(HERALD_UNTIL / SLOT))
        if k is not None and k * SLOT < last_objective:
            plan.append((k, "herald", _weighted(rng, {"w": shape.heralds_w, "l": shape.heralds_l}), "river", None))
    left = {"w": shape.barons_w, "l": shape.barons_l}
    spawn, first = BARON_AT, shape.first["baron"]
    while left["w"] + left["l"]:
        k = pit(spawn + rng.uniform(0.5, 3))
        if k is None or k * SLOT >= last_objective:
            break
        who = first if first and left[first] else _weighted(rng, left)
        first = None
        left[who] -= 1
        plan.append((k, "baron", who, "river", None))
        spawn = k * SLOT + BARON_EVERY

    # As outras estruturas. O perdedor para antes da reta final.
    lanes_w[path] = 0
    for lane in LANES:
        if lanes_w[lane]:
            lane_falls("w", lane, lanes_w[lane], start - 0.6)
    lanes_l = _lanes(rng, min(shape.towers_l, 9), min(shape.inhibitors_l, 3))
    for lane in LANES:
        if lanes_l[lane]:
            lane_falls("l", lane, lanes_l[lane], start - 2)

    # A primeira torre é de quem fez a primeira torre no jogo copiado.
    towers = sorted((k, i) for i, (k, kind, *_rest) in enumerate(plan) if kind == "tower")
    first = shape.first["tower"]
    if towers and first and plan[towers[0][1]][2] != first:
        mine = [(k, i) for k, i in towers if plan[i][2] == first]
        if mine:
            k_old, i = mine[0]
            below = [k for k in range(math.ceil(FIRST_TOWER_AT / SLOT), towers[0][0]) if k not in slots.taken]
            if below:
                slots.taken.discard(k_old)
                plan[i] = (slots.take(below[-1]), *plan[i][1:])

    # Abates: em cada intervalo, os do jogo copiado, juntos em lutas.
    bounds = (0.0, *map(float, MARKS), end)
    cum_w, cum_l = (0, *shape.kills_w), (0, *shape.kills_l)
    final_at = start - rng.uniform(0.3, 1.2)
    blood = shape.first["blood"]
    for i in range(5):
        lo, hi = bounds[i], min(bounds[i + 1], end - SLOT)
        if hi <= lo:
            continue
        left = {"w": cum_w[i + 1] - cum_w[i], "l": cum_l[i + 1] - cum_l[i]}
        fights: list[dict[str, int]] = []
        if lo < final_at <= hi and left["w"]:
            big = {"w": min(left["w"], int(rng.integers(3, 6))), "l": min(left["l"], int(rng.integers(0, 2)))}
            left = {s: left[s] - big[s] for s in left}
            k = slots.near(final_at, lo, hi)
            if k is not None:
                plan.append((k, "fight", "w", "mid", big))
            else:
                fights.append(big)
        cap = 3 if i == 0 else 4 if i == 1 else 5
        while left["w"] + left["l"]:
            size = int(rng.integers(1, min(cap, left["w"] + left["l"]) + 1))
            w = int(rng.hypergeometric(left["w"], left["l"], size))
            fights.append({"w": w, "l": size - w})
            left = {"w": left["w"] - w, "l": left["l"] - size + w}
        if blood and i == 0 and fights:
            fights.sort(key=lambda f: -f[blood])
        start_at = max(lo, 1.5)
        minutes = np.sort(rng.uniform(start_at, hi, len(fights)))
        here: list[dict[str, int]] = [p[4] for p in plan if p[1] == "fight" and lo < p[0] * SLOT <= hi]
        for fight, minute in zip(fights, minutes, strict=True):
            k = slots.near(minute, lo, hi)
            if k is None and here:
                # Sem casa livre no intervalo: os abates entram numa luta dele.
                for x in fight:
                    here[-1][x] += fight[x]
                continue
            k = k or slots.near(minute, 0, end - SLOT)
            if k is None:
                continue
            most = max(fight, key=lambda s: fight[s])
            plan.append((k, "fight", most, "", fight))
            here.append(fight)

    plan.sort(key=lambda p: p[0])
    back: dict[tuple[str, Role], float] = {}
    carry = dict.fromkeys("ab", 0)
    gold = 0
    events: list[TimelineEvent] = []
    first_kill = True
    label = {winner: "w", _other(winner): "l"}
    i = 0
    while i < len(plan):
        k, kind, who, place, counts = plan[i]
        i += 1
        minute = round(k * SLOT, 2)
        s = side[who]
        kills: list[Kill] = []
        stolen = False
        if counts is None and any(carry.values()) and k * SLOT >= start:
            # Sem casa antes do avanço final: os abates que sobraram saem na defesa da base.
            counts = {}
        if counts is not None:
            by_side = {side[x]: n for x, n in counts.items()}
            by_side = {x: by_side.get(x, 0) + carry[x] for x in "ab"}
            carry = dict.fromkeys("ab", 0)
            if kind == "fight" and not place:
                if minute < LANING_UNTIL and max(by_side.values()) <= 2:
                    place = LANES[int(rng.integers(0, 3))]
                elif minute < LANING_UNTIL and max(by_side.values()) == 3:
                    place = "bot"
                else:
                    place = (*LANES, "river")[int(rng.integers(0, 4))]
            group = NEARBY[place] if minute < LANING_UNTIL and place in NEARBY else tuple(Role)
            up = {x: [r for r in Role if back.get((x, r), 0) <= minute] for x in "ab"}
            alive = {x: [r for r in up[x] if r in group] for x in "ab"}
            nearby = {x: [r for r in up[x] if r not in group] for x in "ab"}
            first = side[blood] if first_kill and blood else None
            kills = _kills(rng, by_side, alive, nearby, power, first, carry)
            first_kill = first_kill and not kills
            for kill in kills:
                back[(_other(kill.side), Role(kill.victim))] = _back(minute)
            if any(carry.values()):
                # Faltou gente viva: o resto vira outra luta, quando houver quem lute.
                def when(x: str, n: int) -> float:
                    return sorted(back.get((x, r), 0) for r in Role)[min(n, 5) - 1]

                ready = max(max(when(_other(x), n), when(x, 1)) for x, n in carry.items() if n)
                lo = max(ready, minute)
                hi = min(next((b for b in bounds if b >= minute), end), end - SLOT)
                k = slots.near(lo + SLOT, lo, hi) or slots.near(lo + SLOT, lo, end - SLOT)
                if k is not None:
                    at = next((j for j in range(i, len(plan)) if plan[j][0] > k), len(plan))
                    plan.insert(at, (k, "fight", label[max(carry, key=carry.get)], "",
                                     {label[x]: n for x, n in carry.items()}))
                    carry = dict.fromkeys("ab", 0)
        elif kind == "baron":
            stolen = _sign(s) * gold < -1500 and rng.random() < 0.5
        for kill in kills:
            behind = max(0, -_sign(kill.side) * gold)
            gold += _sign(kill.side) * int(KILL_GOLD + behind * COMEBACK)
        gold += _sign(s) * GOLD.get(kind, 0)
        if kind == "nexus":
            gold = _sign(s) * max(_sign(s) * gold, FINAL_LEAD)
        if kind == "fight" and not kills:
            continue
        events.append(TimelineEvent(minute, kind, s, place, kills, stolen, gold))
    return events, shape


def build_timeline(
    probs: list[float],
    winner_is_a: bool,
    overalls_a: dict[Role, float],
    overalls_b: dict[Role, float],
    rng: np.random.Generator,
) -> list[TimelineEvent]:
    """`probs`: chance do time A em cada fase (rotas, objetivos, luta final)."""
    return _build(probs, winner_is_a, overalls_a, overalls_b, rng)[0]
