"""Testes de regressão portados da validação de design do ChemistryCalculator."""
import pytest

from src.simulation.domain.services import ChemistryCalculator

VETERANO = [
    {"team_id": 1, "splits_together": 3, "country": "KR", "home_region_id": 1}
    for _ in range(5)
]

FRANKEN_ROSTER = [
    {"team_id": 2, "splits_together": 0, "country": "KR", "home_region_id": 1},
    {"team_id": 2, "splits_together": 0, "country": "DK", "home_region_id": 2},
    {"team_id": 2, "splits_together": 0, "country": "CN", "home_region_id": 3},
    {"team_id": 2, "splits_together": 0, "country": "US", "home_region_id": 4},
    {"team_id": 2, "splits_together": 0, "country": "BR", "home_region_id": 4},
]


def test_veteran_roster_hits_ceiling_modifier():
    calc = ChemistryCalculator()
    modifier = calc.team_modifier(VETERANO)
    assert modifier == pytest.approx(0.05, abs=1e-6)


def test_franken_roster_near_floor_modifier():
    calc = ChemistryCalculator()
    modifier = calc.team_modifier(FRANKEN_ROSTER)
    assert modifier < -0.04


def test_modifier_always_within_bounds():
    calc = ChemistryCalculator()
    for roster in (VETERANO, FRANKEN_ROSTER):
        modifier = calc.team_modifier(roster)
        assert -0.05 <= modifier <= 0.05


NO_BIO_ROSTER = [
    {"team_id": 9, "splits_together": 0, "country": None, "home_region_id": None}
    for _ in range(5)
]


def test_missing_bio_gives_no_nationality_or_region_bonus():
    calc = ChemistryCalculator()
    modifier = calc.team_modifier(NO_BIO_ROSTER)
    # sem splits, sem país, sem região → score par-a-par 0 → modificador no piso
    assert modifier == pytest.approx(-0.05, abs=1e-6)


def test_calculate_synergy_score_veteran_and_franken():
    calc = ChemistryCalculator()
    # Time veterano da mesma organização e país atinge sinergia máxima (100%)
    vet_score = calc.calculate_synergy_score(VETERANO)
    assert vet_score == 100.0

    # Time franken sem sinergia fica em torno do baseline básico (35-45%)
    franken_score = calc.calculate_synergy_score(FRANKEN_ROSTER)
    assert 25.0 <= franken_score <= 45.0

    # Time com 2 jogadores do mesmo time e mesma região tem boa sinergia (>= 60%)
    good_draft = [
        {"team_id": 10, "splits_together": 1, "country": "US", "home_region_id": 4},
        {"team_id": 10, "splits_together": 1, "country": "US", "home_region_id": 4},
        {"team_id": 12, "splits_together": 1, "country": "US", "home_region_id": 4},
        {"team_id": 14, "splits_together": 1, "country": "CA", "home_region_id": 4},
        {"team_id": 15, "splits_together": 1, "country": "KR", "home_region_id": 1},
    ]
    good_score = calc.calculate_synergy_score(good_draft)
    assert good_score >= 65.0

