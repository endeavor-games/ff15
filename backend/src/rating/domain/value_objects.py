"""Value objects do bounded context 'rating'."""
from __future__ import annotations

from dataclasses import dataclass

from src.shared_kernel.value_objects import Role


@dataclass(frozen=True)
class Overall:
    """Overall calculado (0-100). Nunca é fonte de verdade persistida como
    número bruto fora de cache — é sempre recalculável a partir das métricas."""
    value: float

    def __post_init__(self) -> None:
        if not (0.0 <= self.value <= 100.0):
            raise ValueError(f"Overall fora do intervalo [0, 100]: {self.value}")


@dataclass(frozen=True)
class CohortStats:
    """Média/desvio-padrão de uma métrica dentro de um cohort (role + season +
    região), já com shrinkage aplicado em relação à baseline global."""
    metric_name: str
    mean: float
    std: float
    cohort_size: int
    local_weight: float  # peso que o cohort local teve no shrinkage (0-1)


@dataclass(frozen=True)
class TeamOverall:
    """Overall de um team_season: os 5 overalls de role + a média simples."""

    team_season_id: int
    role_overalls: dict[Role, Overall]
    geral: Overall

    @classmethod
    def from_role_overalls(
        cls, team_season_id: int, role_overalls: dict[Role, Overall]
    ) -> TeamOverall:
        vals = sorted((o.value for o in role_overalls.values()), reverse=True)
        if len(vals) == 5:
            weighted = vals[0] * 0.25 + vals[1] * 0.25 + sum(vals[2:]) * (0.5 / 3.0)
            mean_value = round(weighted, 1)
        elif vals:
            mean_value = round(sum(vals) / len(vals), 1)
        else:
            mean_value = 0.0
        return cls(team_season_id, dict(role_overalls), Overall(mean_value))


from enum import Enum


class AccoladeType(str, Enum):
    """Honrarias competitivas individuais e títulos de playoffs."""
    SPLIT_MVP = "split_mvp"
    FINALS_MVP = "finals_mvp"
    ALL_PRO_1 = "all_pro_1"
    ALL_PRO_2 = "all_pro_2"
    ALL_PRO_3 = "all_pro_3"
    ROOKIE = "rookie"
    CHAMPION = "champion"
    RUNNER_UP = "runner_up"
    SEMIFINALIST = "semifinalist"


@dataclass(frozen=True)
class OverallV2:
    """Overall consolidado na versão 2, detalhando decomposição regional e honrarias."""
    overall: float
    base_overall: float
    regional_overall: float
    awards_bonus: float
    league_factor: float

    def __post_init__(self) -> None:
        if not (0.0 <= self.overall <= 99.0):
            raise ValueError(f"OverallV2 fora do intervalo [0, 99]: {self.overall}")

