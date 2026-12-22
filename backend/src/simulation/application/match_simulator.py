"""MatchSimulator — orquestra overalls (via C) + chemistry + fases + série BoN."""
from __future__ import annotations

import os

import numpy as np

from src.shared_kernel.value_objects import MatchFormat
from src.simulation.application.ports import ChemistryRosterSource, TeamStrengthSource
from src.simulation.domain.entities import GameResult, SimulatedMatch
from src.simulation.domain.narrative import build_games_narrative, build_narrative_log
from src.simulation.domain.services import CarryOverEngine, ChemistryCalculator
from src.simulation.domain.timeline import build_timeline

_WINS_NEEDED = {MatchFormat.BO1: 1, MatchFormat.BO3: 2, MatchFormat.BO5: 3}


class MatchSimulator:
    def __init__(
        self,
        strength: TeamStrengthSource,
        chemistry_roster: ChemistryRosterSource,
    ) -> None:
        self._strength = strength
        self._chemistry_roster = chemistry_roster

    def simulate(
        self, ts_a_id: int, ts_b_id: int, fmt: MatchFormat, seed: int | None
    ) -> SimulatedMatch:
        if seed is None:
            seed = int.from_bytes(os.urandom(4), "big")
        rng = np.random.default_rng(seed)

        ov_a = self._strength.role_overalls(ts_a_id)
        ov_b = self._strength.role_overalls(ts_b_id)
        roster_a = self._chemistry_roster.roster(ts_a_id)
        roster_b = self._chemistry_roster.roster(ts_b_id)
        chem_a = ChemistryCalculator().team_modifier(roster_a)
        chem_b = ChemistryCalculator().team_modifier(roster_b)
        adj_a = {r: v * (1 + chem_a) for r, v in ov_a.items()}
        adj_b = {r: v * (1 + chem_b) for r, v in ov_b.items()}

        wins_needed = _WINS_NEEDED[fmt]
        engine = CarryOverEngine()
        games: list[GameResult] = []
        wins_a = wins_b = 0
        n = 0
        while wins_a < wins_needed and wins_b < wins_needed:
            n += 1
            phase_results = engine.simulate_phases(adj_a, adj_b)
            winner_is_a = bool(rng.random() < phase_results[-1].win_probability_a)
            games.append(
                GameResult(
                    game_number=n,
                    blue_side_is_a=(n % 2 == 1),
                    winner_is_a=winner_is_a,
                    phase_results=list(phase_results),
                    # Sorteio à parte: os lances nunca mudam quem vence.
                    timeline=build_timeline(
                        [pr.win_probability_a for pr in phase_results],
                        winner_is_a, adj_a, adj_b, np.random.default_rng([seed, n, 1]),
                    ),
                )
            )
            wins_a += int(winner_is_a)
            wins_b += int(not winner_is_a)

        winner_is_a = wins_a > wins_b
        label_a = self._strength.label(ts_a_id)
        label_b = self._strength.label(ts_b_id)
        # O mesmo time de dois anos: o ano separa um do outro nos textos.
        year_a, year_b = (r[0].get("year") if r else None for r in (roster_a, roster_b))
        if label_a == label_b and year_a and year_b and year_a != year_b:
            label_a, label_b = f"{label_a} {year_a}", f"{label_b} {year_b}"
        narrative_log = build_narrative_log(games, wins_a, wins_b, label_a, label_b)
        games_narrative = build_games_narrative(games, label_a, label_b)

        return SimulatedMatch(
            team_season_a_id=ts_a_id,
            team_season_b_id=ts_b_id,
            match_format=fmt,
            seed=seed,
            chemistry_modifier_a=chem_a,
            chemistry_modifier_b=chem_b,
            games=games,
            winner_is_a=winner_is_a,
            narrative_log=narrative_log,
            games_narrative=games_narrative,
        )
