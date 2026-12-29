"""Escolha de um jogo real parecido com o simulado."""
import numpy as np
import pytest

from src.simulation.domain.game_shapes import BANDS, SHAPES, pick_shape


def _band(gd: int) -> int:
    return sum(abs(gd) > b for b in BANDS)


@pytest.mark.parametrize("band", range(4))
def test_pick_shape_matches_band_and_keeps_the_real_share_of_leads(band):
    rng = np.random.default_rng(band)
    picked = [pick_shape(rng, band) for _ in range(400)]
    assert all(_band(s.gd15) == band for s in picked)
    real = np.mean([s.gd15 > 0 for s in SHAPES if _band(s.gd15) == band])
    assert abs(np.mean([s.gd15 > 0 for s in picked]) - real) < 0.07


def test_table_has_real_games():
    assert len(SHAPES) > 5000
    assert 31 < np.mean([s.minutes for s in SHAPES]) < 33
