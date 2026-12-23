"""Testes de regressão portados da validação de design da simulação por
fases e do carry-over de estado. Ver histórico completo na página do FF15."""
import pytest

from src.shared_kernel.value_objects import Phase, Role
from src.simulation.domain.services import CarryOverEngine

TEAM_EARLY = {Role.TOP: 85, Role.JUNGLE: 82, Role.MID: 80, Role.ADC: 55, Role.SUPPORT: 58}
TEAM_SCALING = {Role.TOP: 55, Role.JUNGLE: 58, Role.MID: 62, Role.ADC: 88, Role.SUPPORT: 80}
TEAM_IDENTICAL = {Role.TOP: 70, Role.JUNGLE: 70, Role.MID: 70, Role.ADC: 70, Role.SUPPORT: 70}


def test_identical_teams_are_50_50_every_phase():
    engine = CarryOverEngine()
    results = engine.simulate_phases(TEAM_IDENTICAL, TEAM_IDENTICAL)
    for r in results:
        assert r.win_probability_a == pytest.approx(0.5, abs=1e-6)


def test_uniformly_better_team_has_same_probability_every_phase():
    """Time uniformemente melhor (+15 em tudo) não deve ter viés estrutural
    entre fases — a mesma probabilidade em todas quando não há carry-over."""
    engine = CarryOverEngine(decay=0.0, gain=0.0)  # isola o efeito de fase, sem carry-over
    team_better = {role: v + 15 for role, v in TEAM_IDENTICAL.items()}
    results = engine.simulate_phases(team_better, TEAM_IDENTICAL)
    probs = [r.win_probability_a for r in results]
    assert probs[0] == pytest.approx(probs[1], abs=1e-6)
    assert probs[1] == pytest.approx(probs[2], abs=1e-6)


def test_carryover_flips_teamfight_favorite_from_lead_built_earlier():
    """Achado central da validação: sem carry-over o time early é underdog no
    teamfight; com carry-over, a vantagem acumulada em laning+objetivos
    inverte o favoritismo."""
    engine_no_carry = CarryOverEngine(decay=0.0, gain=0.0)
    engine_with_carry = CarryOverEngine(decay=0.6, gain=0.5)

    results_no_carry = engine_no_carry.simulate_phases(TEAM_EARLY, TEAM_SCALING)
    results_with_carry = engine_with_carry.simulate_phases(TEAM_EARLY, TEAM_SCALING)

    teamfight_no_carry = next(r for r in results_no_carry if r.phase == Phase.TEAMFIGHT)
    teamfight_with_carry = next(r for r in results_with_carry if r.phase == Phase.TEAMFIGHT)

    assert teamfight_no_carry.win_probability_a < 0.5   # underdog sem carry-over
    assert teamfight_with_carry.win_probability_a > 0.5  # favorito com carry-over


def test_favorite_wins_about_as_often_as_in_real_games():
    """Times 7,5 pontos melhores vencem 67% dos jogos reais; o motor dá um pouco
    mais, mas não os 93% de quando a constante era 12."""
    better = {role: v + 7.5 for role, v in TEAM_IDENTICAL.items()}
    final = CarryOverEngine().simulate_phases(better, TEAM_IDENTICAL)[-1]
    assert 0.67 < final.win_probability_a < 0.77
