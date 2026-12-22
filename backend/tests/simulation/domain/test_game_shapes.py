"""Escolha de um jogo real parecido com o simulado."""
import numpy as np
import pytest

from src.simulation.domain import game_shapes
from src.simulation.domain.game_shapes import BANDS, SHAPES, pick_shape


def _band(gd: int) -> int:
    return sum(abs(gd) > b for b in BANDS)


@pytest.mark.parametrize("band", range(4))
@pytest.mark.parametrize("ahead", [True, False])
def test_pick_shape_matches_band_and_who_led(band, ahead):
    rng = np.random.default_rng(band)
    for _ in range(30):
        s = pick_shape(rng, band, ahead)
        assert _band(s.gd15) == band
        assert (s.gd15 > 0) == ahead


def test_without_a_match_only_the_band_counts(monkeypatch):
    only = [s for s in SHAPES if _band(s.gd15) == 3 and s.gd15 > 0][:5]
    monkeypatch.setattr(game_shapes, "SHAPES", tuple(only))
    s = pick_shape(np.random.default_rng(0), 3, False)
    assert s in only


def test_table_has_real_games():
    assert len(SHAPES) > 5000
    assert 31 < np.mean([s.minutes for s in SHAPES]) < 33
