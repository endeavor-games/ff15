"""Entidades do bounded context 'simulation'."""
from __future__ import annotations

from dataclasses import dataclass

from src.shared_kernel.value_objects import MatchFormat, Phase


@dataclass(frozen=True)
class PhaseResult:
    phase: Phase
    raw_margin: float          # score_time_a - score_time_b, sem carry-over
    state_entering: float      # estado acumulado ao entrar na fase
    effective_diff: float      # raw_margin + state_entering
    win_probability_a: float   # probabilidade do time A vencer a fase


@dataclass
class GameResult:
    game_number: int
    blue_side_is_a: bool                 # lado alterna: game ímpar -> A azul
    winner_is_a: bool
    phase_results: list[PhaseResult]     # os 3, para o narrative


@dataclass
class SimulatedMatch:
    team_season_a_id: int
    team_season_b_id: int
    match_format: MatchFormat
    seed: int
    chemistry_modifier_a: float
    chemistry_modifier_b: float
    games: list[GameResult]
    winner_is_a: bool
    narrative_log: list[str]

    @property
    def wins_a(self) -> int:
        return sum(g.winner_is_a for g in self.games)

    @property
    def wins_b(self) -> int:
        return sum(not g.winner_is_a for g in self.games)
