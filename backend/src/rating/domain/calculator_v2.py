"""OverallCalculatorV2 — Cálculo do Rating v2 do FF15.

Pilares:
1. Performance base (z-score com shrinkage bayesiano).
2. Fator de força de liga (League Tier Factor ancorado na mediana 50).
   - LCK: 1.00
   - LPL: 0.94
   - LEC: 0.76
   - LCS / LTA-N: 0.65
   - CBLOL: 0.56
   - Outras / Wildcards: 0.48
3. Bônus de premiações e títulos (trava máxima de 4.5).
4. Limite garantido [0.0, 99.0] — Desafiante (91+) exclusivo para a Ásia.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from src.rating.domain.services import OverallCalculator
from src.rating.domain.value_objects import AccoladeType, OverallV2
from src.shared_kernel.value_objects import Role

LEAGUE_FACTORS: dict[str, float] = {
    "LCK": 1.00,
    "LPL": 0.94,
    "LEC": 0.70,
    "LCS": 0.60,
    "LTA-N": 0.60,
    "CBLOL": 0.50,
}

DEFAULT_LEAGUE_FACTOR: float = 0.42

REGIONAL_OVR_CEILINGS: dict[str, float] = {
    "LCK": 99.0,
    "LPL": 97.0,
    "LEC": 89.0,
    "LCS": 84.0,
    "LTA-N": 84.0,
    "CBLOL": 80.0,
}

DEFAULT_OVR_CEILING: float = 76.0

ACCOLADE_BONUSES: dict[AccoladeType, float] = {
    AccoladeType.SPLIT_MVP: 2.0,
    AccoladeType.FINALS_MVP: 1.0,
    AccoladeType.ALL_PRO_1: 1.5,
    AccoladeType.ALL_PRO_2: 0.8,
    AccoladeType.ALL_PRO_3: 0.4,
    AccoladeType.ROOKIE: 0.8,
    AccoladeType.CHAMPION: 1.5,
    AccoladeType.RUNNER_UP: 0.8,
    AccoladeType.SEMIFINALIST: 0.4,
}

MAX_ACCOLADE_BONUS: float = 4.5


@dataclass
class OverallCalculatorV2:
    base_calculator: OverallCalculator = field(default_factory=OverallCalculator)
    default_league_factor: float = DEFAULT_LEAGUE_FACTOR
    default_ovr_ceiling: float = DEFAULT_OVR_CEILING

    def compute(
        self,
        role: Role,
        player_metrics: dict[str, float],
        cohort_metrics: dict[str, list[float]],
        region_code: str = "DEFAULT",
        accolades: list[AccoladeType] | None = None,
    ) -> OverallV2:
        """Calcula o Overall v2 com ponderação regional, honrarias e blindagem de teto."""
        base_ovr = self.base_calculator.compute(role, player_metrics, cohort_metrics).value

        # Fator de força regional
        reg = region_code.upper()
        factor = LEAGUE_FACTORS.get(reg, self.default_league_factor)
        ceiling = REGIONAL_OVR_CEILINGS.get(reg, self.default_ovr_ceiling)

        # Modulação ancorada na mediana (50 OVR)
        regional_ovr = 50.0 + (base_ovr - 50.0) * factor

        # Bônus de premiações com trava anti-inflação
        raw_bonus = sum(ACCOLADE_BONUSES.get(acc, 0.0) for acc in (accolades or []))
        awards_bonus = min(MAX_ACCOLADE_BONUS, round(raw_bonus, 2))

        # Clamp estrito [0.0, ceiling]
        final_ovr = min(ceiling, max(0.0, regional_ovr + awards_bonus))

        return OverallV2(
            overall=round(final_ovr, 1),
            base_overall=round(base_ovr, 1),
            regional_overall=round(regional_ovr, 1),
            awards_bonus=round(awards_bonus, 1),
            league_factor=factor,
        )
