"""Entidades do bounded context 'simulation'."""
from __future__ import annotations

from dataclasses import dataclass, field

from src.shared_kernel.value_objects import MatchFormat, Phase


@dataclass(frozen=True)
class PhaseResult:
    phase: Phase
    raw_margin: float          # score_time_a - score_time_b, sem carry-over
    state_entering: float      # estado acumulado ao entrar na fase
    effective_diff: float      # raw_margin + state_entering
    win_probability_a: float   # probabilidade do time A vencer a fase


@dataclass(frozen=True)
class Kill:
    side: str            # "a" | "b": de quem abate
    killer: str          # Role.value, como nos outros dois
    victim: str
    assists: list[str]


@dataclass(frozen=True)
class TimelineEvent:
    minute: float
    kind: str            # "fight" | "dragon" | "baron" | "tower" | "nexus"
    side: str            # "a" | "b": quem ganhou o lance
    place: str           # "top" | "mid" | "bot" | "river" | "base"
    kills: list[Kill] = field(default_factory=list)
    stolen: bool = False
    gold: int = 0        # vantagem do time A depois do lance


@dataclass(frozen=True)
class GameActNarrative:
    phase: str  # "early" | "mid" | "late"
    title: str
    description: str


@dataclass(frozen=True)
class GameNarrative:
    game_number: int
    winner_name: str
    loser_name: str
    duration_min: int
    kills_winner: int
    kills_loser: int
    acts: list[GameActNarrative]
    timeline: list[TimelineEvent] = field(default_factory=list)


@dataclass
class GameResult:
    game_number: int
    blue_side_is_a: bool                 # lado alterna: game ímpar -> A azul
    winner_is_a: bool
    phase_results: list[PhaseResult]     # os 3, base dos lances
    timeline: list[TimelineEvent] = field(default_factory=list)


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
    games_narrative: list[GameNarrative] = field(default_factory=list)

    @property
    def wins_a(self) -> int:
        return sum(g.winner_is_a for g in self.games)

    @property
    def wins_b(self) -> int:
        return sum(not g.winner_is_a for g in self.games)

