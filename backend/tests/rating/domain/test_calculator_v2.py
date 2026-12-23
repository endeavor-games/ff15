from __future__ import annotations

import numpy as np
import pytest

from src.rating.domain.calculator_v2 import (
    ANCHOR_OVR,
    MAX_ACCOLADE_BONUS,
    REGION_OFFSETS,
    OverallCalculatorV2,
)
from src.rating.domain.services import METRICS, ROLE_BASELINE
from src.rating.domain.value_objects import AccoladeType, OverallV2
from src.shared_kernel.value_objects import Role


def _make_high_performance_cohort(
    seed: int = 42, role: Role = Role.MID
) -> tuple[dict[str, float], dict[str, list[float]]]:
    """Cria um jogador superstar dentro de um cohort de 20 jogadores."""
    rng = np.random.default_rng(seed)
    player_metrics: dict[str, float] = {}
    cohort_metrics: dict[str, list[float]] = {m: [] for m in METRICS}
    for m in METRICS:
        mean, std = ROLE_BASELINE[role][m]
        cohort_vals = list(rng.normal(mean, std * 0.5, 20))
        top_val = float(mean + 2.2 * std)
        cohort_vals[0] = top_val
        cohort_metrics[m] = cohort_vals
        player_metrics[m] = top_val
    return player_metrics, cohort_metrics


def _make_medium_performance_cohort(
    seed: int = 123, role: Role = Role.MID
) -> tuple[dict[str, float], dict[str, list[float]]]:
    """Cria um jogador titular sólido dentro de um cohort."""
    rng = np.random.default_rng(seed)
    player_metrics: dict[str, float] = {}
    cohort_metrics: dict[str, list[float]] = {m: [] for m in METRICS}
    for m in METRICS:
        mean, std = ROLE_BASELINE[role][m]
        cohort_vals = list(rng.normal(mean, std * 0.5, 20))
        val = float(mean + 0.1 * std)
        cohort_vals[0] = val
        cohort_metrics[m] = cohort_vals
        player_metrics[m] = val
    return player_metrics, cohort_metrics


def test_league_factor_hierarchy():
    calc = OverallCalculatorV2()
    player_metrics, cohort_metrics = _make_high_performance_cohort()

    res_lck = calc.compute(Role.MID, player_metrics, cohort_metrics, region_code="KR")
    res_lpl = calc.compute(Role.MID, player_metrics, cohort_metrics, region_code="CN")
    res_lec = calc.compute(Role.MID, player_metrics, cohort_metrics, region_code="EU")
    res_lcs = calc.compute(Role.MID, player_metrics, cohort_metrics, region_code="NA")
    res_cblol = calc.compute(Role.MID, player_metrics, cohort_metrics, region_code="SA")
    res_wildcard = calc.compute(Role.MID, player_metrics, cohort_metrics, region_code="VN")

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

    res = calc.compute(Role.MID, player_metrics, cohort_metrics, region_code="KR")
    assert abs(res.overall - ANCHOR_OVR) <= 5.0
    assert 67.0 <= res.overall <= 77.0


def test_elite_asian_pro_reaches_challenger():
    """Atuação dominante na LCK ou LPL com premiações entra com autoridade em Desafiante (>= 91.0)."""
    calc = OverallCalculatorV2()
    player_metrics, cohort_metrics = _make_high_performance_cohort(role=Role.ADC)

    res_lck = calc.compute(
        Role.ADC,
        player_metrics,
        cohort_metrics,
        region_code="KR",
        accolades=[AccoladeType.SPLIT_MVP, AccoladeType.CHAMPION],
    )
    assert res_lck.overall >= 91.0, f"Destaque da LCK deveria atingir Desafiante, obteve {res_lck.overall}"

    res_lpl = calc.compute(
        Role.ADC,
        player_metrics,
        cohort_metrics,
        region_code="CN",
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
        Role.MID, player_metrics, cohort_metrics, region_code="EU", accolades=all_accolades
    )
    res_lcs_max = calc.compute(
        Role.MID, player_metrics, cohort_metrics, region_code="NA", accolades=all_accolades
    )
    res_cblol_max = calc.compute(
        Role.MID, player_metrics, cohort_metrics, region_code="SA", accolades=all_accolades
    )
    res_wildcard_max = calc.compute(
        Role.MID, player_metrics, cohort_metrics, region_code="AP", accolades=all_accolades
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
        Role.MID, player_metrics, cohort_metrics, region_code="KR", accolades=[]
    )
    assert base_res.awards_bonus == 0.0

    # MVP Split (+1.2) + Campeão (+0.8) = +2.0
    res_mvp_champ = calc.compute(
        Role.MID,
        player_metrics,
        cohort_metrics,
        region_code="KR",
        accolades=[AccoladeType.SPLIT_MVP, AccoladeType.CHAMPION],
    )
    assert res_mvp_champ.awards_bonus == pytest.approx(2.0, abs=0.01)
    assert res_mvp_champ.overall == pytest.approx(base_res.regional_overall + 2.0, abs=0.1)

    # Acúmulo excessivo é travado em MAX_ACCOLADE_BONUS (2.5)
    res_capped = calc.compute(
        Role.MID,
        player_metrics,
        cohort_metrics,
        region_code="KR",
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
        Role.MID, player_metrics, cohort_metrics, region_code="SA", accolades=[AccoladeType.SPLIT_MVP]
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
        region_code="KR",
        accolades=[AccoladeType.SPLIT_MVP, AccoladeType.CHAMPION, AccoladeType.ALL_PRO_1],
    )
    assert res_super.overall <= 99.0

    low_metrics = {m: -999.0 for m in METRICS}
    low_cohort = {m: [100.0] * 10 for m in METRICS}
    res_low = calc.compute(Role.MID, low_metrics, low_cohort, region_code="KR")
    assert res_low.overall >= 0.0


@pytest.mark.parametrize("role", list(Role))
def test_average_player_of_any_role_gets_the_anchor(role):
    """Sem isto a posição decidia a nota: com uma referência só para todas, o
    suporte médio ganhava pela visão e o topo médio perdia."""
    average = {m: mean for m, (mean, _) in ROLE_BASELINE[role].items()}
    res = OverallCalculatorV2().compute(
        role, average, {m: [v] * 12 for m, v in average.items()}, region_code="KR"
    )
    assert res.overall == ANCHOR_OVR


def test_few_games_pull_the_score_toward_the_anchor():
    calc = OverallCalculatorV2()
    player_metrics, cohort_metrics = _make_high_performance_cohort()
    few, many = (
        calc.compute(
            Role.MID, player_metrics, cohort_metrics, region_code="EU", games_played=n
        ).overall
        for n in (5, 100)
    )
    assert ANCHOR_OVR + REGION_OFFSETS["EU"] < few < many


def test_average_player_is_worth_less_in_a_weaker_league():
    average = {m: mean for m, (mean, _) in ROLE_BASELINE[Role.MID].items()}
    cohort = {m: [v] * 12 for m, v in average.items()}
    calc = OverallCalculatorV2()
    got = [
        calc.compute(Role.MID, average, cohort, region_code=r).overall
        for r in ("KR", "CN", "EU", "NA", "SA", "VN")
    ]
    assert got == [70.0, 67.0, 64.0, 64.0, 58.0, 58.0]
