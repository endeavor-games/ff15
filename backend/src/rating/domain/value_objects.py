"""Value objects do bounded context 'rating'."""
from dataclasses import dataclass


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
