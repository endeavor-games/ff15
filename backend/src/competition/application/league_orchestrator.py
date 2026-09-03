"""LeagueOrchestrator — simula uma season inteira: grupos + playoff + standings."""
from __future__ import annotations

import zlib
from dataclasses import dataclass

import numpy as np

from src.competition.application.ports import LeagueRepository
from src.competition.domain.league import (
    BracketPlan,
    FeedRef,
    GroupStage,
    GroupStanding,
    PlayoffBracket,
    ResolvedTie,
    SeriesResult,
    StandingsCalculator,
    assign_final_standings,
)
from src.rating.application.rating_service import RatingService
from src.shared_kernel.value_objects import MatchFormat
from src.simulation.application.match_simulator import MatchSimulator
from src.simulation.application.ports import SimulatedMatchWriter

_MASK63 = 0x7FFFFFFFFFFFFFFF


def _derive(root: int, tag: str, key: object) -> int:
    h = zlib.crc32(f"{tag}:{key}".encode())
    state = np.random.SeedSequence([root & _MASK63, h]).generate_state(
        1, dtype=np.uint64
    )[0]
    return int(state) & _MASK63


@dataclass(frozen=True)
class TieResult:
    slot: str
    round: int
    team_a_id: int
    team_b_id: int
    winner_id: int
    match_id: int


@dataclass(frozen=True)
class LeagueResult:
    season_id: int
    seed: int
    champion_team_season_id: int
    groups: dict[str, list[GroupStanding]]
    playoff: list[TieResult]
    final_standings: dict[int, int]


class LeagueNotReady(Exception):
    def __init__(self, skipped: list[tuple[int, str]]) -> None:
        self.skipped = skipped
        super().__init__(f"rating incompleto para {len(skipped)} team_seasons")


class SeasonHasNoTeams(Exception):
    def __init__(self, season_id: int) -> None:
        self.season_id = season_id
        super().__init__(f"season {season_id} sem team_seasons com rating")


class LeagueAlreadySimulated(Exception):
    def __init__(self, season_id: int) -> None:
        self.season_id = season_id
        super().__init__(
            f"season {season_id} já tem league_run — use force=True para re-simular"
        )


_FMT = {"BO3": MatchFormat.BO3, "BO5": MatchFormat.BO5}


class LeagueOrchestrator:
    def __init__(
        self,
        rating_service: RatingService,
        match_simulator: MatchSimulator,
        match_writer: SimulatedMatchWriter,
        league_repo: LeagueRepository,
    ) -> None:
        self._rating = rating_service
        self._sim = match_simulator
        self._writer = match_writer
        self._repo = league_repo

    def simulate(
        self, season_id: int, seed: int | None, force: bool = False
    ) -> LeagueResult:
        if self._repo.run_exists(season_id):
            if not force:
                raise LeagueAlreadySimulated(season_id)
            self._repo.wipe_league(season_id)

        report = self._rating.recompute(season_id)
        if report.skipped:
            raise LeagueNotReady(
                [(s.team_season_id, s.reason) for s in report.skipped]
            )

        ranked = self._repo.team_seasons_ranked(season_id)
        if not ranked:
            raise SeasonHasNoTeams(season_id)

        root = seed if seed is not None else int(
            np.random.SeedSequence().entropy & _MASK63
        )

        plan = GroupStage.build(ranked)
        group_results: dict[str, list[SeriesResult]] = {g: [] for g in plan.groups}
        for i, m in enumerate(plan.matchups):
            sub = self._sim.simulate(
                m.team_a_id, m.team_b_id, MatchFormat.BO3, seed=_derive(root, "G", i)
            )
            self._writer.persist(sub, stage="GROUP", round=0)
            winner = m.team_a_id if sub.winner_is_a else m.team_b_id
            group_results[m.group].append(
                SeriesResult(
                    team_a_id=m.team_a_id,
                    team_b_id=m.team_b_id,
                    winner_id=winner,
                    games_a=sub.wins_a,
                    games_b=sub.wins_b,
                )
            )

        standings = {
            g: StandingsCalculator.rank(ids, group_results[g], root)
            for g, ids in plan.groups.items()
        }
        qualified = {
            g: [s.team_season_id for s in standings[g][:3]] for g in ("A", "B")
        }

        bracket: BracketPlan = PlayoffBracket.build(qualified)
        winners: dict[str, int] = {}
        playoff: list[TieResult] = []
        for tie in bracket.ties:
            a_id = tie.a if isinstance(tie.a, int) else winners[tie.a.from_slot]
            b_id = tie.b if isinstance(tie.b, int) else winners[tie.b.from_slot]
            sub = self._sim.simulate(
                a_id, b_id, _FMT[tie.fmt], seed=_derive(root, "P", tie.slot)
            )
            match_id = self._writer.persist(
                sub, stage="PLAYOFF", round=tie.round
            )
            winner = a_id if sub.winner_is_a else b_id
            winners[tie.slot] = winner
            playoff.append(
                TieResult(
                    slot=tie.slot,
                    round=tie.round,
                    team_a_id=a_id,
                    team_b_id=b_id,
                    winner_id=winner,
                    match_id=match_id,
                )
            )

        champion = winners["F"]
        resolved = [
            ResolvedTie(
                slot=t.slot,
                round=t.round,
                team_a_id=t.team_a_id,
                team_b_id=t.team_b_id,
                winner_id=t.winner_id,
            )
            for t in playoff
        ]
        final_standings = assign_final_standings(ranked, standings, resolved)

        self._repo.set_final_standings(final_standings)
        self._repo.record_run(season_id, root, champion)

        return LeagueResult(
            season_id=season_id,
            seed=root,
            champion_team_season_id=champion,
            groups=standings,
            playoff=playoff,
            final_standings=final_standings,
        )
