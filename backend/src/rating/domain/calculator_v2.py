"""OverallCalculatorV2 — Cálculo do Rating v2 do FF15 com Âncora 70 e Descompressão do Topo.

Pilares:
1. Performance base (z-score com shrinkage bayesiano e descompressão por sigma_eff=0.65).
2. Escala probabilística ancorada em 70.0 com amplitude 54.0; poucos jogos puxam
   a nota para a âncora.
3. Força de liga: ponto de partida próprio (REGION_OFFSETS) e fator que encurta
   a distância até a média:
   - KR (LCK): 1.05 (Teto 99.0) — Acesso pleno a Desafiante (91+)
   - CN (LPL): 0.98 (Teto 98.0) — Acesso pleno a Desafiante (91+)
   - EU (LEC): 0.76 (Teto 89.0) — Grão-Mestre e Mestre (Blindagem estrita < 90)
   - NA (LCS): 0.65 (Teto 84.0) — Grão-Mestre e Mestre (Teto < 85)
   - SA (CBLOL/LLA): 0.56 (Teto 79.0) — Mestre e Esmeralda (Teto < 80)
   - Outras / Wildcards: 0.48 (Teto 75.0) — Mestre e Esmeralda (Teto < 76)
4. Bônus de premiações e títulos (trava máxima de 2.5).
5. Limite garantido [0.0, Ceiling] — Desafiante (91+) 100% exclusivo para a Ásia.

Os 5 fatores de liga + âncora/amplitude/trava-de-honrarias acima são o que o
painel /admin persiste em `rating_v2_configs` (RatingV2Config) e o
OverallCalculatorV2 de fato lê — ver `config` abaixo. Tetos regionais e o
mapa de bônus por honraria (ACCOLADE_BONUSES) não são editáveis pelo painel
de propósito: são a blindagem "Desafiante só pra Ásia", não um parâmetro de
calibração fina."""
from __future__ import annotations

from dataclasses import dataclass, field

from scipy.stats import norm

from src.rating.domain.services import (
    METRICS,
    ROLE_WEIGHTS,
    OverallCalculator,
)
from src.rating.domain.value_objects import AccoladeType, OverallV2
from src.shared_kernel.value_objects import Role


@dataclass(frozen=True)
class RatingV2Config:
    anchor_ovr: float = 70.0
    spread_scale: float = 54.0
    lck_multiplier: float = 1.05
    lpl_multiplier: float = 0.98
    lec_multiplier: float = 0.76
    lcs_multiplier: float = 0.65
    cblol_multiplier: float = 0.56
    max_accolade_bonus: float = 2.5


DEFAULT_RATING_V2_CONFIG = RatingV2Config()

ANCHOR_OVR: float = 70.0
Z_SCALE_STD: float = 0.65
GAMES_K = 10  # com 10 jogos, metade do desvio em relação à média conta

DEFAULT_LEAGUE_FACTOR: float = 0.48


def _league_factors(config: RatingV2Config) -> dict[str, float]:
    """Fator de força por `regions.code`, derivado do RatingV2Config vigente
    (persistido em rating_v2_configs / editável no painel /admin)."""
    return {
        "KR": config.lck_multiplier,
        "CN": config.lpl_multiplier,
        "EU": config.lec_multiplier,
        "NA": config.lcs_multiplier,
        "SA": config.cblol_multiplier,
    }


# Mantido pra compatibilidade de leitura externa (ex.: scripts, notebooks) —
# reflete o DEFAULT_RATING_V2_CONFIG. O cálculo em compute() usa
# _league_factors(self.config), não este dict.
LEAGUE_FACTORS: dict[str, float] = _league_factors(DEFAULT_RATING_V2_CONFIG)

# Pontos que o jogador médio da liga perde em relação ao da LCK. Medido em jogos
# internacionais reais (2023 a 2025) na escala do motor de partida (CarryOverEngine.k):
# o fator acima só aproxima as notas da média, não baixa a média da liga.
REGION_OFFSETS: dict[str, float] = {
    "KR": 0.0,
    "CN": -3.0,
    "EU": -6.0,
    "NA": -6.0,
    "SA": -12.0,
}

DEFAULT_REGION_OFFSET: float = -12.0

REGIONAL_OVR_CEILINGS: dict[str, float] = {
    "KR": 99.0,
    "CN": 98.0,
    "EU": 89.0,
    "NA": 84.0,
    "SA": 79.0,
}

DEFAULT_OVR_CEILING: float = 75.0

ACCOLADE_BONUSES: dict[AccoladeType, float] = {
    AccoladeType.SPLIT_MVP: 1.2,
    AccoladeType.FINALS_MVP: 0.6,
    AccoladeType.ALL_PRO_1: 0.8,
    AccoladeType.ALL_PRO_2: 0.5,
    AccoladeType.ALL_PRO_3: 0.25,
    AccoladeType.ROOKIE: 0.4,
    AccoladeType.CHAMPION: 0.8,
    AccoladeType.RUNNER_UP: 0.5,
    AccoladeType.SEMIFINALIST: 0.25,
}

MAX_ACCOLADE_BONUS: float = 2.5


@dataclass
class OverallCalculatorV2:
    base_calculator: OverallCalculator = field(default_factory=OverallCalculator)
    config: RatingV2Config = field(default_factory=lambda: DEFAULT_RATING_V2_CONFIG)
    z_scale_std: float = Z_SCALE_STD
    default_league_factor: float = DEFAULT_LEAGUE_FACTOR
    default_ovr_ceiling: float = DEFAULT_OVR_CEILING

    def compute(
        self,
        role: Role,
        player_metrics: dict[str, float],
        cohort_metrics: dict[str, list[float]],
        region_code: str = "DEFAULT",
        accolades: list[AccoladeType] | None = None,
        games_played: int | None = None,
    ) -> OverallV2:
        """Calcula o Overall v2 descomprimindo z-scores, ancorando em self.config.anchor_ovr
        e modulando pelos fatores de liga de self.config."""
        weights = ROLE_WEIGHTS[role]
        weighted_z = 0.0
        for metric in METRICS:
            stats = self.base_calculator._shrunk_cohort_stats(
                role, metric, cohort_metrics.get(metric, [])
            )
            std = stats.std if stats.std > 0 else 1e-6
            z = (player_metrics[metric] - stats.mean) / std
            weighted_z += z * weights[metric]
        if games_played is not None:
            weighted_z *= games_played / (games_played + GAMES_K)

        anchor_ovr = self.config.anchor_ovr

        # 1. Descompressão do z-score composto
        z_comp = weighted_z / self.z_scale_std

        # 2. Base ancorada em anchor_ovr
        prob = float(norm.cdf(z_comp))
        base_ovr = anchor_ovr + (prob - 0.5) * self.config.spread_scale

        # 3. Fator de força regional ancorado em anchor_ovr
        reg = region_code.upper()
        factor = _league_factors(self.config).get(reg, self.default_league_factor)
        ceiling = REGIONAL_OVR_CEILINGS.get(reg, self.default_ovr_ceiling)
        offset = REGION_OFFSETS.get(reg, DEFAULT_REGION_OFFSET)
        regional_ovr = anchor_ovr + offset + (base_ovr - anchor_ovr) * factor

        # 4. Bônus de honrarias com trava anti-inflação
        raw_bonus = sum(ACCOLADE_BONUSES.get(acc, 0.0) for acc in (accolades or []))
        awards_bonus = min(self.config.max_accolade_bonus, round(raw_bonus, 2))

        # 5. Clamp estrito [0.0, ceiling]
        final_ovr = min(ceiling, max(0.0, regional_ovr + awards_bonus))

        return OverallV2(
            overall=round(final_ovr, 1),
            base_overall=round(base_ovr, 1),
            regional_overall=round(regional_ovr, 1),
            awards_bonus=round(awards_bonus, 1),
            league_factor=factor,
        )
