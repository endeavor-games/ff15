"""OverallCalculator — fórmula validada: z-score dentro do cohort (com
shrinkage estatístico para cohorts pequenos) -> soma ponderada por role ->
CDF normal -> escala 0-100.

Ver validação completa (3 testes de ordenação + one-stat-wonder + percentil
vs CDF, e o teste de shrinkage com 4 cenários de tamanho de cohort) na página
de design do FF15.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

import numpy as np
from scipy.stats import norm

from src.rating.domain.value_objects import CohortStats, Overall
from src.shared_kernel.value_objects import Role

# Pesos por métrica, por role (somam 1.0): dividem a nota DENTRO da posição, não
# dizem quanto a posição pesa na partida (isso é PHASE_WEIGHTS, na simulação).
# Calibrados em dezembro de 2026 com as partidas reais de 2023 a 2025: kda e
# consistência acompanham vitória; participação em abates varia muito e quase não.
ROLE_WEIGHTS: dict[Role, dict[str, float]] = {
    Role.TOP: {"kda": 0.30, "cs_per_min": 0.25, "gold_share": 0.10, "kill_participation": 0.05,
               "damage_share": 0.15, "vision_score_per_min": 0.05, "consistency_score": 0.10},
    Role.JUNGLE: {"kda": 0.30, "cs_per_min": 0.20, "gold_share": 0.10, "kill_participation": 0.10,
                  "damage_share": 0.10, "vision_score_per_min": 0.10, "consistency_score": 0.10},
    Role.MID: {"kda": 0.30, "cs_per_min": 0.20, "gold_share": 0.10, "kill_participation": 0.05,
               "damage_share": 0.20, "vision_score_per_min": 0.05, "consistency_score": 0.10},
    Role.ADC: {"kda": 0.30, "cs_per_min": 0.25, "gold_share": 0.15, "kill_participation": 0.05,
               "damage_share": 0.15, "vision_score_per_min": 0.00, "consistency_score": 0.10},
    Role.SUPPORT: {"kda": 0.30, "cs_per_min": 0.00, "gold_share": 0.05, "kill_participation": 0.15,
                   "damage_share": 0.05, "vision_score_per_min": 0.30, "consistency_score": 0.15},
}

METRICS = ["kda", "cs_per_min", "gold_share", "kill_participation",
           "damage_share", "vision_score_per_min", "consistency_score"]

# (média, desvio) reais de cada posição nas cinco ligas, 2023 a 2025 (1.137
# temporadas de jogador). O desvio é o típico dentro de uma liga e ano.
ROLE_BASELINE: dict[Role, dict[str, tuple[float, float]]] = {
    Role.TOP: {"kda": (2.59, 0.73), "cs_per_min": (7.92, 0.36), "gold_share": (0.2110, 0.0069),
               "kill_participation": (0.563, 0.043), "damage_share": (0.220, 0.021),
               "vision_score_per_min": (1.06, 0.10), "consistency_score": (6.5, 9.1)},
    Role.JUNGLE: {"kda": (3.32, 1.00), "cs_per_min": (5.92, 0.38), "gold_share": (0.1894, 0.0057),
                  "kill_participation": (0.728, 0.036), "damage_share": (0.155, 0.018),
                  "vision_score_per_min": (1.58, 0.14), "consistency_score": (10.6, 12.0)},
    Role.MID: {"kda": (3.51, 1.14), "cs_per_min": (8.62, 0.38), "gold_share": (0.2235, 0.0068),
               "kill_participation": (0.676, 0.042), "damage_share": (0.265, 0.020),
               "vision_score_per_min": (1.17, 0.14), "consistency_score": (11.0, 10.7)},
    Role.ADC: {"kda": (4.03, 1.41), "cs_per_min": (9.27, 0.46), "gold_share": (0.2389, 0.0069),
               "kill_participation": (0.696, 0.046), "damage_share": (0.275, 0.020),
               "vision_score_per_min": (1.29, 0.17), "consistency_score": (12.6, 11.8)},
    Role.SUPPORT: {"kda": (3.09, 1.02), "cs_per_min": (1.14, 0.31), "gold_share": (0.1349, 0.0047),
                   "kill_participation": (0.739, 0.043), "damage_share": (0.079, 0.013),
                   "vision_score_per_min": (3.39, 0.24), "consistency_score": (7.7, 9.9)},
}

SHRINKAGE_K = 15  # "quantos jogadores equivalem a confiança plena no cohort local"


@dataclass
class OverallCalculator:
    shrinkage_k: int = SHRINKAGE_K

    def _shrunk_cohort_stats(
        self, role: Role, metric: str, cohort_values: list[float]
    ) -> CohortStats:
        n = len(cohort_values)
        base_mean, base_std = ROLE_BASELINE[role][metric]
        local_mean = float(np.mean(cohort_values)) if n > 0 else base_mean
        local_std = float(np.std(cohort_values, ddof=1)) if n > 1 else base_std
        weight_local = n / (n + self.shrinkage_k)
        eff_mean = weight_local * local_mean + (1 - weight_local) * base_mean
        eff_std = weight_local * local_std + (1 - weight_local) * base_std
        return CohortStats(metric, eff_mean, eff_std or base_std, n, weight_local)

    def compute(
        self,
        role: Role,
        player_metrics: dict[str, float],
        cohort_metrics: dict[str, list[float]],
    ) -> Overall:
        """
        player_metrics: métricas do jogador avaliado (mesmas chaves de METRICS).
        cohort_metrics: para cada métrica, os valores de todos os jogadores do
            cohort (mesma role + season + região) — inclui o próprio jogador.
        """
        weights = ROLE_WEIGHTS[role]
        weighted_z = 0.0
        for metric in METRICS:
            stats = self._shrunk_cohort_stats(role, metric, cohort_metrics.get(metric, []))
            std = stats.std if stats.std > 0 else 1e-6
            z = (player_metrics[metric] - stats.mean) / std
            weighted_z += z * weights[metric]

        overall_value = float(norm.cdf(weighted_z) * 100)
        return Overall(round(overall_value, 1))


ROLES: tuple[Role, ...] = (Role.TOP, Role.JUNGLE, Role.MID, Role.ADC, Role.SUPPORT)


class IncompleteRoster(Exception):
    """Um team_season não tem player_season para alguma das 5 roles."""

    def __init__(self, missing_roles: list[Role]) -> None:
        self.missing_roles = missing_roles
        super().__init__(
            f"roster incompleto, faltam roles: {[r.value for r in missing_roles]}"
        )


class _StarterRow(Protocol):
    id: int
    role: Role
    games_played: int


def select_starters(rows: list[_StarterRow]) -> dict[Role, _StarterRow]:
    """Por role, o titular = maior games_played (empate -> menor id).
    Levanta IncompleteRoster(missing) se faltar alguma das 5 roles de ROLES."""
    by_role: dict[Role, _StarterRow] = {}
    for row in sorted(rows, key=lambda r: (-r.games_played, r.id)):
        by_role.setdefault(row.role, row)
    missing = [r for r in ROLES if r not in by_role]
    if missing:
        raise IncompleteRoster(missing)
    return {r: by_role[r] for r in ROLES}
