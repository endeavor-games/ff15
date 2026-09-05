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

# Pesos por métrica, por role. Somam 1.0 em cada coluna.
ROLE_WEIGHTS: dict[Role, dict[str, float]] = {
    Role.TOP: {"kda": 0.20, "cs_per_min": 0.25, "gold_share": 0.15, "kill_participation": 0.10,
               "damage_share": 0.20, "vision_score_per_min": 0.05, "consistency_score": 0.05},
    Role.JUNGLE: {"kda": 0.20, "cs_per_min": 0.05, "gold_share": 0.10, "kill_participation": 0.30,
                  "damage_share": 0.15, "vision_score_per_min": 0.15, "consistency_score": 0.05},
    Role.MID: {"kda": 0.20, "cs_per_min": 0.20, "gold_share": 0.15, "kill_participation": 0.15,
               "damage_share": 0.25, "vision_score_per_min": 0.00, "consistency_score": 0.05},
    Role.ADC: {"kda": 0.20, "cs_per_min": 0.30, "gold_share": 0.20, "kill_participation": 0.10,
               "damage_share": 0.15, "vision_score_per_min": 0.00, "consistency_score": 0.05},
    Role.SUPPORT: {"kda": 0.15, "cs_per_min": 0.00, "gold_share": 0.05, "kill_participation": 0.25,
                   "damage_share": 0.05, "vision_score_per_min": 0.35, "consistency_score": 0.15},
}

METRICS = ["kda", "cs_per_min", "gold_share", "kill_participation",
           "damage_share", "vision_score_per_min", "consistency_score"]

# TODO(etl): baseline global real deve vir de um agregado histórico calculado
# sobre todo o dataset ingerido (todas regiões/seasons). Estes são valores
# placeholder aproximados de pro play, usados só até o ETL popular a baseline
# de verdade — ver pendência "Rodar o ETL real" na página de design.
GLOBAL_BASELINE: dict[str, tuple[float, float]] = {
    "kda": (3.2, 1.0),
    "cs_per_min": (7.8, 0.8),
    "gold_share": (0.21, 0.02),
    "kill_participation": (0.62, 0.10),
    "damage_share": (0.22, 0.04),
    "vision_score_per_min": (1.1, 0.3),
    "consistency_score": (70.0, 12.0),
}

SHRINKAGE_K = 15  # "quantos jogadores equivalem a confiança plena no cohort local"


@dataclass
class OverallCalculator:
    shrinkage_k: int = SHRINKAGE_K

    def _shrunk_cohort_stats(self, metric: str, cohort_values: list[float]) -> CohortStats:
        n = len(cohort_values)
        global_mean, global_std = GLOBAL_BASELINE[metric]
        local_mean = float(np.mean(cohort_values)) if n > 0 else global_mean
        local_std = float(np.std(cohort_values, ddof=1)) if n > 1 else global_std
        weight_local = n / (n + self.shrinkage_k)
        eff_mean = weight_local * local_mean + (1 - weight_local) * global_mean
        eff_std = weight_local * local_std + (1 - weight_local) * global_std
        return CohortStats(metric, eff_mean, eff_std or global_std, n, weight_local)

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
            stats = self._shrunk_cohort_stats(metric, cohort_metrics.get(metric, []))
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
