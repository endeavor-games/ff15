"""Domínio puro do context 'competition' — liga: grupos, standings, bracket.

Sem ORM, sem I/O. Opera sobre `int` ids e dataclasses. O orquestrador
(application) simula as partidas e alimenta os resultados de volta.
Ver docs/superpowers/specs/2026-09-03-liga-completa-design.md.
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass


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
