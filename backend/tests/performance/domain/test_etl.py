from __future__ import annotations

import pytest

from src.performance.domain.etl import consistency_score


@pytest.mark.parametrize(
    "kdas, expected",
    [
        ([3.0], 50.0),                      # N<2 -> neutro
        ([], 50.0),                         # vazio -> neutro
        ([2.0, 2.0, 2.0], 100.0),           # cv=0 -> perfeito
        ([0.0, 0.0], 0.0),                  # mean=0 -> 0
    ],
)
def test_consistency_score_edge_cases(kdas, expected):
    assert consistency_score(kdas) == expected


def test_consistency_score_volatile_below_stable():
    stable = consistency_score([4.0, 4.2, 3.8, 4.1])
    volatile = consistency_score([1.0, 9.0, 0.5, 8.0])
    assert stable > volatile
    assert 0.0 <= volatile <= 100.0
    assert 0.0 <= stable <= 100.0
