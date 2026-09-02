"""Entidades do bounded context 'simulation'."""
from __future__ import annotations

from dataclasses import dataclass, field

from src.shared_kernel.value_objects import Phase


@dataclass(frozen=True)
class PhaseResult:
    phase: Phase
    raw_margin: float          # score_time_a - score_time_b, sem carry-over
    state_entering: float      # estado acumulado ao entrar na fase
    effective_diff: float      # raw_margin + state_entering
    win_probability_a: float   # probabilidade do time A vencer a fase


@dataclass
class SimulatedMatch:
    team_a_id: int
    team_b_id: int
    phase_results: list[PhaseResult] = field(default_factory=list)
    chemistry_modifier_a: float = 0.0
    chemistry_modifier_b: float = 0.0
    narrative_log: list[str] = field(default_factory=list)
    winner_team_id: int | None = None
