"""Motor de simulação de partida: score de fase, carry-over de estado entre
fases (efeito bola de neve) e o modificador de entrosamento (chemistry).

Ver validação completa (times opostos early/scaling, controles de times
idênticos e uniformemente melhores, e a inversão de favoritismo no teamfight
com carry-over) na página de design do FF15.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations

from src.shared_kernel.value_objects import Phase, Role
from src.simulation.domain.entities import PhaseResult

# Peso de cada role no score de cada fase. Somam 1.0 em cada coluna.
PHASE_WEIGHTS: dict[Phase, dict[Role, float]] = {
    Phase.LANING: {Role.TOP: 0.25, Role.JUNGLE: 0.20, Role.MID: 0.25, Role.ADC: 0.15, Role.SUPPORT: 0.15},
    Phase.OBJECTIVES: {Role.TOP: 0.10, Role.JUNGLE: 0.35, Role.MID: 0.20, Role.ADC: 0.10, Role.SUPPORT: 0.25},
    Phase.TEAMFIGHT: {Role.TOP: 0.15, Role.JUNGLE: 0.10, Role.MID: 0.25, Role.ADC: 0.30, Role.SUPPORT: 0.20},
}


class PhaseScorer:
    """Agrega os 5 overalls de role num único score por fase."""

    @staticmethod
    def score(role_overalls: dict[Role, float], phase: Phase) -> float:
        weights = PHASE_WEIGHTS[phase]
        return sum(role_overalls[role] * w for role, w in weights.items())


@dataclass
class CarryOverEngine:
    """Encadeia as 3 fases via um estado acumulado (equivalente a vantagem de
    gold/xp) que decai entre fases — em vez de tratar cada fase como evento
    independente."""

    # Escala da fórmula logística: quanto maior, mais zebra. Nos jogos reais o time de nota
    # maior vence 67%; com 12 vencia 87%, com 55 daria 65%. 30 (74%) ainda premia montar bem o time.
    k: float = 30.0
    decay: float = 0.6    # quanto do estado sobrevive pra próxima fase
    gain: float = 0.5     # quanto da margem desta fase vira estado acumulado

    @staticmethod
    def _win_probability(effective_diff: float, k: float) -> float:
        return 1 / (1 + 10 ** (-effective_diff / k))

    def simulate_phases(
        self,
        team_a_overalls: dict[Role, float],
        team_b_overalls: dict[Role, float],
        phases: list[Phase] = (Phase.LANING, Phase.OBJECTIVES, Phase.TEAMFIGHT),
    ) -> list[PhaseResult]:
        state = 0.0
        results: list[PhaseResult] = []
        for phase in phases:
            score_a = PhaseScorer.score(team_a_overalls, phase)
            score_b = PhaseScorer.score(team_b_overalls, phase)
            raw_margin = score_a - score_b
            effective_diff = raw_margin + state
            win_prob_a = self._win_probability(effective_diff, self.k)

            results.append(PhaseResult(
                phase=phase,
                raw_margin=raw_margin,
                state_entering=state,
                effective_diff=effective_diff,
                win_probability_a=win_prob_a,
            ))
            state = self.decay * state + self.gain * raw_margin
        return results


@dataclass
class ChemistryCalculator:
    """Modificador de entrosamento inspirado no chemistry do FIFA — vínculos
    par-a-par por continuidade de roster, nacionalidade e região/idioma."""

    splits_together_cap: int = 3
    points_per_split: float = 3.0
    points_same_nationality: float = 3.0
    points_same_region: float = 1.0
    modifier_range: float = 0.05  # ±5%

    def _pair_score(self, p1: dict, p2: dict) -> float:
        score = 0.0
        if p1["team_id"] == p2["team_id"]:
            shared_splits = min(p1["splits_together"], p2["splits_together"])
            score += min(shared_splits, self.splits_together_cap) * self.points_per_split
        if p1["country"] is not None and p1["country"] == p2["country"]:
            score += self.points_same_nationality
        elif (
            p1["home_region_id"] is not None
            and p1["home_region_id"] == p2["home_region_id"]
        ):
            score += self.points_same_region
        return score

    def calculate_synergy_score(self, roster: list[dict]) -> float:
        """Calcula a pontuação de sinergia do elenco em escala 0.0 a 100.0%.

        Usada na interface do usuário (Manager e Torneios) para refletir
        a química e coesão das escolhas (vínculos de time, país e região).
        """
        if not roster or len(roster) < 2:
            return 30.0

        pairs = list(combinations(roster, 2))
        base_score = 30.0  # Base neutra para 5 pro-players sem vínculos prévios
        bonus = 0.0

        for p1, p2 in pairs:
            # Vínculo de mesma organização / time
            if p1.get("team_id") and p2.get("team_id") and p1["team_id"] == p2["team_id"]:
                splits = min(p1.get("splits_together", 1), p2.get("splits_together", 1))
                if splits > 0:
                    bonus += 14.0 + min(splits, self.splits_together_cap) * 4.0

            # Vínculo de mesma nacionalidade
            if p1.get("country") and p2.get("country") and p1["country"] == p2["country"]:
                bonus += 6.0
            # Vínculo de mesma região / liga
            elif (
                p1.get("home_region_id") is not None
                and p2.get("home_region_id") is not None
                and p1["home_region_id"] == p2["home_region_id"]
            ):
                bonus += 3.0

        total = base_score + bonus
        return max(25.0, min(100.0, round(total, 1)))

    def team_modifier(self, roster: list[dict]) -> float:
        """roster: lista de 5 dicts com team_id, splits_together, country, home_region_id."""
        pairs = list(combinations(roster, 2))
        avg_score = sum(self._pair_score(a, b) for a, b in pairs) / len(pairs)
        max_possible = self.points_per_split * self.splits_together_cap + self.points_same_nationality
        normalized = avg_score / max_possible
        return -self.modifier_range + 2 * self.modifier_range * normalized

