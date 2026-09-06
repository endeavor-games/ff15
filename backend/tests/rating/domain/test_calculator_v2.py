from __future__ import annotations

import numpy as np
import pytest

from src.rating.domain.calculator_v2 import (
    ANCHOR_OVR,
    DEFAULT_LEAGUE_FACTOR,
    LEAGUE_FACTORS,
    MAX_ACCOLADE_BONUS,
    OverallCalculatorV2,
)
from src.rating.domain.value_objects import AccoladeType, OverallV2
from src.shared_kernel.value_objects import Role

METRICS = [
    "kda",
    "cs_per_min",
    "gold_share",
    "kill_participation",
    "damage_share",
    "vision_score_per_min",
    "consistency_score",
]
BASELINE = {
    "kda": (3.2, 1.0),
    "cs_per_min": (7.8, 0.8),
    "gold_share": (0.21, 0.02),
    "kill_participation": (0.62, 0.10),
    "damage_share": (0.22, 0.04),
    "vision_score_per_min": (1.1, 0.3),
    "consistency_score": (70.0, 12.0),
}


def _make_high_performance_cohort(
    seed: int = 42,
) -> tuple[dict[str, float], dict[str, list[float]]]:
    """Cria um jogador superstar dentro de um cohort de 20 jogadores."""
    rng = np.random.default_rng(seed)
    player_metrics: dict[str, float] = {}
    cohort_metrics: dict[str, list[float]] = {m: [] for m in METRICS}
    for m in METRICS:
        mean, std = BASELINE[m]
        cohort_vals = list(rng.normal(mean, std * 0.5, 20))
        top_val = float(mean + 2.2 * std)
        cohort_vals[0] = top_val
        cohort_metrics[m] = cohort_vals
        player_metrics[m] = top_val
    return player_metrics, cohort_metrics


def _make_medium_performance_cohort(
    seed: int = 123,
) -> tuple[dict[str, float], dict[str, list[float]]]:
    """Cria um jogador titular sólido dentro de um cohort."""
    rng = np.random.default_rng(seed)
    player_metrics: dict[str, float] = {}
    cohort_metrics: dict[str, list[float]] = {m: [] for m in METRICS}
    for m in METRICS:
        mean, std = BASELINE[m]
        cohort_vals = list(rng.normal(mean, std * 0.5, 20))
        val = float(mean + 0.1 * std)
        cohort_vals[0] = val
        cohort_metrics[m] = cohort_vals
        player_metrics[m] = val
    return player_metrics, cohort_metrics


def test_league_factor_hierarchy():
    calc = OverallCalculatorV2()
    player_metrics, cohort_metrics = _make_high_performance_cohort()

    res_lck = calc.compute(Role.MID, player_metrics, cohort_metrics, region_code="LCK")
    res_lpl = calc.compute(Role.MID, player_metrics, cohort_metrics, region_code="LPL")
    res_lec = calc.compute(Role.MID, player_metrics, cohort_metrics, region_code="LEC")
    res_lcs = calc.compute(Role.MID, player_metrics, cohort_metrics, region_code="LCS")
    res_cblol = calc.compute(Role.MID, player_metrics, cohort_metrics, region_code="CBLOL")
    res_wildcard = calc.compute(Role.MID, player_metrics, cohort_metrics, region_code="LLA")

    assert res_lck.league_factor == 1.05
    assert res_lpl.league_factor == 0.98
    assert res_lec.league_factor == 0.76
    assert res_lcs.league_factor == 0.65
    assert res_cblol.league_factor == 0.56
    assert res_wildcard.league_factor == 0.48

    # Hierarquia rigorosa
    assert (
        res_lck.overall
        > res_lpl.overall
        > res_lec.overall
        > res_lcs.overall
        > res_cblol.overall
        > res_wildcard.overall
    )


def test_average_player_anchored_around_70():
    calc = OverallCalculatorV2()
    player_metrics, cohort_metrics = _make_medium_performance_cohort()

    res = calc.compute(Role.MID, player_metrics, cohort_metrics, region_code="LCK")
    assert abs(res.overall - ANCHOR_OVR) <= 5.0
    assert 67.0 <= res.overall <= 77.0


def test_elite_asian_pro_reaches_challenger():
    """Atuação dominante na LCK ou LPL com premiações entra com autoridade em Desafiante (>= 91.0)."""
    calc = OverallCalculatorV2()
    player_metrics, cohort_metrics = _make_high_performance_cohort()

    res_lck = calc.compute(
        Role.ADC,
        player_metrics,
        cohort_metrics,
        region_code="LCK",
        accolades=[AccoladeType.SPLIT_MVP, AccoladeType.CHAMPION],
    )
    assert res_lck.overall >= 91.0, f"Destaque da LCK deveria atingir Desafiante, obteve {res_lck.overall}"

    res_lpl = calc.compute(
        Role.ADC,
        player_metrics,
        cohort_metrics,
        region_code="LPL",
        accolades=[AccoladeType.SPLIT_MVP, AccoladeType.CHAMPION],
    )
    assert res_lpl.overall >= 91.0, f"Destaque da LPL deveria atingir Desafiante, obteve {res_lpl.overall}"


def test_blindagem_da_casa_dos_90_exclusividade_asiatica():
    """Nenhum jogador da LEC para baixo pode atingir 90 OVR, mesmo com todos os prêmios."""
    calc = OverallCalculatorV2()
    player_metrics, cohort_metrics = _make_high_performance_cohort()

    all_accolades = [
        AccoladeType.SPLIT_MVP,
        AccoladeType.FINALS_MVP,
        AccoladeType.ALL_PRO_1,
        AccoladeType.CHAMPION,
    ]

    res_lec_max = calc.compute(
        Role.MID, player_metrics, cohort_metrics, region_code="LEC", accolades=all_accolades
    )
    res_lcs_max = calc.compute(
        Role.MID, player_metrics, cohort_metrics, region_code="LCS", accolades=all_accolades
    )
    res_cblol_max = calc.compute(
        Role.MID, player_metrics, cohort_metrics, region_code="CBLOL", accolades=all_accolades
    )
    res_wildcard_max = calc.compute(
        Role.MID, player_metrics, cohort_metrics, region_code="PCS", accolades=all_accolades
    )

    # LEC para baixo é ESTRITAMENTE menor que 90
    assert res_lec_max.overall <= 89.0
    assert res_lcs_max.overall <= 84.0
    assert res_cblol_max.overall <= 79.0
    assert res_wildcard_max.overall <= 75.0


def test_accolade_bonuses_and_cap():
    calc = OverallCalculatorV2()
    player_metrics, cohort_metrics = _make_medium_performance_cohort()

    base_res = calc.compute(
        Role.MID, player_metrics, cohort_metrics, region_code="LCK", accolades=[]
    )
    assert base_res.awards_bonus == 0.0

    # MVP Split (+1.2) + Campeão (+0.8) = +2.0
    res_mvp_champ = calc.compute(
        Role.MID,
        player_metrics,
        cohort_metrics,
        region_code="LCK",
        accolades=[AccoladeType.SPLIT_MVP, AccoladeType.CHAMPION],
    )
    assert res_mvp_champ.awards_bonus == pytest.approx(2.0, abs=0.01)
    assert res_mvp_champ.overall == pytest.approx(base_res.regional_overall + 2.0, abs=0.1)

    # Acúmulo excessivo é travado em MAX_ACCOLADE_BONUS (2.5)
    res_capped = calc.compute(
        Role.MID,
        player_metrics,
        cohort_metrics,
        region_code="LCK",
        accolades=[
            AccoladeType.SPLIT_MVP,   # +1.2
            AccoladeType.FINALS_MVP,  # +0.6
            AccoladeType.ALL_PRO_1,   # +0.8
            AccoladeType.CHAMPION,    # +0.8 -> soma = 3.4
        ],
    )
    assert res_capped.awards_bonus == MAX_ACCOLADE_BONUS
    assert res_capped.awards_bonus == 2.5


def test_overall_v2_dataclass_structure():
    calc = OverallCalculatorV2()
    player_metrics, cohort_metrics = _make_high_performance_cohort()

    res = calc.compute(
        Role.MID, player_metrics, cohort_metrics, region_code="CBLOL", accolades=[AccoladeType.SPLIT_MVP]
    )
    assert isinstance(res, OverallV2)
    assert 0.0 <= res.overall <= 99.0
    assert 0.0 <= res.base_overall <= 100.0
    assert 0.0 <= res.regional_overall <= 100.0
    assert res.awards_bonus == 1.2
    assert res.league_factor == 0.56


def test_clamping_at_boundaries():
    calc = OverallCalculatorV2()
    top_metrics = {m: 999.0 for m in METRICS}
    top_cohort = {m: [0.0] * 10 for m in METRICS}

    res_super = calc.compute(
        Role.MID,
        top_metrics,
        top_cohort,
        region_code="LCK",
        accolades=[AccoladeType.SPLIT_MVP, AccoladeType.CHAMPION, AccoladeType.ALL_PRO_1],
    )
    assert res_super.overall <= 99.0

    low_metrics = {m: -999.0 for m in METRICS}
    low_cohort = {m: [100.0] * 10 for m in METRICS}
    res_low = calc.compute(Role.MID, low_metrics, low_cohort, region_code="LCK")
    assert res_low.overall >= 0.0
