"""Domínio puro do context 'competition' — liga: grupos, standings, bracket.

Sem ORM, sem I/O. Opera sobre `int` ids e dataclasses. O orquestrador
(application) simula as partidas e alimenta os resultados de volta.
Ver docs/superpowers/specs/2026-09-03-liga-completa-design.md.
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass

import numpy as np


class InvalidLeagueSize(Exception):
    def __init__(self, n_teams: int, reason: str) -> None:
        self.n_teams = n_teams
        self.reason = reason
        super().__init__(f"{n_teams} times: {reason}")


@dataclass(frozen=True)
class GroupMatchup:
    group: str        # "A" | "B"
    team_a_id: int
    team_b_id: int


@dataclass(frozen=True)
class GroupStagePlan:
    groups: dict[str, list[int]]
    matchups: list[GroupMatchup]


class GroupStage:
    @staticmethod
    def build(team_ids: list[int]) -> GroupStagePlan:
        n = len(team_ids)
        if n < 6:
            raise InvalidLeagueSize(n, "liga precisa de ao menos 6 times")
        groups: dict[str, list[int]] = {"A": [], "B": []}
        for i, tid in enumerate(team_ids):
            pair = i // 2
            if i % 2 == 0:
                g = "A" if pair % 2 == 0 else "B"
            else:
                g = "B" if pair % 2 == 0 else "A"
            groups[g].append(tid)
        # Spec §2.1: com número ímpar de times o grupo A leva o extra. O snake
        # A/B/B/A dá o extra ao grupo B quando (n-1)/2 é ímpar (n=7, 11, 15…).
        if len(groups["A"]) < len(groups["B"]):
            groups["A"].append(groups["B"].pop())
        if len(groups["A"]) < 3 or len(groups["B"]) < 3:
            raise InvalidLeagueSize(n, "cada grupo precisa de ao menos 3 times")
        matchups: list[GroupMatchup] = []
        for g, ids in groups.items():
            for a, b in itertools.combinations(ids, 2):
                matchups.append(GroupMatchup(group=g, team_a_id=a, team_b_id=b))
        return GroupStagePlan(groups=groups, matchups=matchups)


@dataclass(frozen=True)
class SeriesResult:
    team_a_id: int
    team_b_id: int
    winner_id: int
    games_a: int
    games_b: int


@dataclass(frozen=True)
class GroupStanding:
    team_season_id: int
    wins: int
    losses: int
    games_won: int
    games_lost: int
    rank: int


class StandingsCalculator:
    @staticmethod
    def rank(
        group_team_ids: list[int],
        results: list[SeriesResult],
        seed: int,
    ) -> list[GroupStanding]:
        wins = {t: 0 for t in group_team_ids}
        losses = {t: 0 for t in group_team_ids}
        gw = {t: 0 for t in group_team_ids}
        gl = {t: 0 for t in group_team_ids}
        for r in results:
            loser = r.team_b_id if r.winner_id == r.team_a_id else r.team_a_id
            wins[r.winner_id] += 1
            losses[loser] += 1
            gw[r.team_a_id] += r.games_a
            gl[r.team_a_id] += r.games_b
            gw[r.team_b_id] += r.games_b
            gl[r.team_b_id] += r.games_a

        def h2h(subset: list[int]) -> dict[int, int]:
            sub = {t: 0 for t in subset}
            members = set(subset)
            for r in results:
                if r.team_a_id in members and r.team_b_id in members:
                    sub[r.winner_id] += 1
            return sub

        rng = np.random.default_rng(seed)
        shuffled = list(rng.permutation(sorted(group_team_ids)))
        shuffle_key = {int(t): i for i, t in enumerate(shuffled)}

        ordered = sorted(group_team_ids, key=lambda t: -wins[t])
        final: list[int] = []
        for _, block_iter in itertools.groupby(ordered, key=lambda t: wins[t]):
            block = list(block_iter)
            if len(block) > 1:
                hh = h2h(block)
                block.sort(
                    key=lambda t: (-hh[t], -(gw[t] - gl[t]), shuffle_key[t])
                )
            final.extend(block)

        return [
            GroupStanding(
                team_season_id=t,
                wins=wins[t],
                losses=losses[t],
                games_won=gw[t],
                games_lost=gl[t],
                rank=i + 1,
            )
            for i, t in enumerate(final)
        ]


@dataclass(frozen=True)
class FeedRef:
    from_slot: str
    kind: str = "winner"


TieSlot = int | FeedRef


@dataclass(frozen=True)
class PlayoffTie:
    round: int
    slot: str
    fmt: str
    a: TieSlot
    b: TieSlot


@dataclass(frozen=True)
class BracketPlan:
    ties: list[PlayoffTie]


class PlayoffBracket:
    @staticmethod
    def build(qualified: dict[str, list[int]]) -> BracketPlan:
        a1, a2, a3 = qualified["A"]
        b1, b2, b3 = qualified["B"]
        return BracketPlan(ties=[
            PlayoffTie(round=1, slot="QF1", fmt="BO3", a=a2, b=b3),
            PlayoffTie(round=1, slot="QF2", fmt="BO3", a=b2, b=a3),
            PlayoffTie(round=2, slot="SF1", fmt="BO3", a=a1, b=FeedRef("QF2")),
            PlayoffTie(round=2, slot="SF2", fmt="BO3", a=b1, b=FeedRef("QF1")),
            PlayoffTie(round=3, slot="F", fmt="BO5",
                       a=FeedRef("SF1"), b=FeedRef("SF2")),
        ])


@dataclass(frozen=True)
class ResolvedTie:
    slot: str
    round: int
    team_a_id: int
    team_b_id: int
    winner_id: int


def _loser(t: ResolvedTie) -> int:
    return t.team_a_id if t.winner_id == t.team_b_id else t.team_b_id


def assign_final_standings(
    all_team_ids: list[int],
    standings: dict[str, list[GroupStanding]],
    resolved: list[ResolvedTie],
) -> dict[int, int]:
    by_slot = {t.slot: t for t in resolved}
    final_tie = by_slot["F"]
    champion = final_tie.winner_id
    runner_up = _loser(final_tie)

    rank_of: dict[int, int] = {}
    gd_of: dict[int, int] = {}
    for group_standings in standings.values():
        for s in group_standings:
            rank_of[s.team_season_id] = s.rank
            gd_of[s.team_season_id] = s.games_won - s.games_lost

    def ordered(ids: list[int]) -> list[int]:
        return sorted(ids, key=lambda t: (rank_of.get(t, 99), -gd_of.get(t, 0), t))

    out: dict[int, int] = {champion: 1, runner_up: 2}
    for i, t in enumerate(ordered([_loser(by_slot["SF1"]), _loser(by_slot["SF2"])])):
        out[t] = 3 + i
    for i, t in enumerate(ordered([_loser(by_slot["QF1"]), _loser(by_slot["QF2"])])):
        out[t] = 5 + i

    placed = set(out)
    non_qualified = [t for t in all_team_ids if t not in placed]
    for i, t in enumerate(ordered(non_qualified)):
        out[t] = 7 + i
    return out


def split_groups_from_pairs(pairs: list[tuple[int, int]]) -> dict[str, list[int]]:
    adj: dict[int, set[int]] = {}
    for a, b in pairs:
        adj.setdefault(a, set()).add(b)
        adj.setdefault(b, set()).add(a)
    seen: set[int] = set()
    components: list[list[int]] = []
    for node in adj:
        if node in seen:
            continue
        stack = [node]
        comp: list[int] = []
        while stack:
            x = stack.pop()
            if x in seen:
                continue
            seen.add(x)
            comp.append(x)
            stack.extend(adj[x] - seen)
        components.append(sorted(comp))
    components.sort(key=lambda c: c[0])
    labels = ["A", "B", "C", "D"]
    return {labels[i]: comp for i, comp in enumerate(components)}
