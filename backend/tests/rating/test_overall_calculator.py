"""Testes de regressão portados da validação de design do OverallCalculator.
Ver histórico completo de validação na página do FF15 no Notion."""
import numpy as np
import pytest

from src.rating.domain.services import METRICS, ROLE_BASELINE, ROLE_WEIGHTS, OverallCalculator
from src.shared_kernel.value_objects import Role


def _make_cohort(n: int, archetype_offset: float, seed: int) -> tuple[dict, dict]:
    """Gera um jogador + cohort sintético deslocado por archetype_offset
    desvios-padrão nas métricas relevantes (mesma lógica do protótipo)."""
    rng = np.random.default_rng(seed)
    player_metrics = {}
    cohort_metrics = {m: [] for m in METRICS}
    for metric in METRICS:
        mean, std = ROLE_BASELINE[Role.MID][metric]
        values = rng.normal(mean + archetype_offset * std, std * 0.3, n)
        cohort_metrics[metric] = list(values)
        player_metrics[metric] = values[0]
    return player_metrics, cohort_metrics


def test_carry_ranks_above_mediano_and_fraco():
    calc = OverallCalculator()
    carry_metrics, carry_cohort = _make_cohort(20, archetype_offset=2.0, seed=1)
    mediano_metrics, mediano_cohort = _make_cohort(20, archetype_offset=0.0, seed=2)
    fraco_metrics, fraco_cohort = _make_cohort(20, archetype_offset=-2.0, seed=3)

    carry = calc.compute(Role.MID, carry_metrics, carry_cohort)
    mediano = calc.compute(Role.MID, mediano_metrics, mediano_cohort)
    fraco = calc.compute(Role.MID, fraco_metrics, fraco_cohort)

    assert carry.value > mediano.value > fraco.value


def test_one_stat_wonder_is_ignored_when_weight_is_zero():
    """ADC não é medido por vision_score_per_min (peso 0.00) — um outlier
    nessa métrica não deve mudar o overall."""
    calc = OverallCalculator()
    metrics, cohort = _make_cohort(20, archetype_offset=0.0, seed=4)

    baseline = calc.compute(Role.ADC, metrics, cohort)

    wonder_metrics = dict(metrics)
    wonder_metrics["vision_score_per_min"] = 50.0  # outlier absurdo, peso 0 pra ADC
    wonder = calc.compute(Role.ADC, wonder_metrics, cohort)

    assert baseline.value == pytest.approx(wonder.value, abs=0.5)


def test_shrinkage_pulls_small_cohort_toward_role_baseline():
    """Cohort mínimo (n=1) deve ficar quase todo apoiado na baseline da posição;
    cohort grande (n=50) deve confiar majoritariamente no dado local."""
    calc = OverallCalculator(shrinkage_k=15)

    small_cohort_values = [4.5]  # 1 jogador só, bem acima da baseline de KDA do meio (3.5)
    large_cohort_values = list(np.random.default_rng(5).normal(4.5, 0.6, 50))

    small_stats = calc._shrunk_cohort_stats(Role.MID, "kda", small_cohort_values)
    large_stats = calc._shrunk_cohort_stats(Role.MID, "kda", large_cohort_values)

    assert small_stats.local_weight < 0.10
    assert large_stats.local_weight > 0.70


def test_role_weights_sum_to_one():
    for role, weights in ROLE_WEIGHTS.items():
        assert set(weights) == set(METRICS)
        assert sum(weights.values()) == pytest.approx(1.0), role
