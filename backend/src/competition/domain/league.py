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
