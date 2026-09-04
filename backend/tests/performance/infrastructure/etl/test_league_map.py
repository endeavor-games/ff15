from __future__ import annotations

import pytest

from src.performance.infrastructure.etl.oracles_elixir.champion_class import (
    DEFAULT_CLASS,
    get_class,
)
from src.performance.infrastructure.etl.oracles_elixir.league_map import (
    canonical_league,
    region_for,
)
from src.shared_kernel.value_objects import ChampionClass


def test_canonical_league_resolves_year_aliases():
    assert canonical_league("LCS") == "LTA N"
    assert canonical_league("LTA N") == "LTA N"
    assert canonical_league("CBLOL") == "LTA S"
    assert canonical_league("LTA S") == "LTA S"
    assert canonical_league("LCK") == "LCK"


def test_canonical_league_unknown_passes_through():
    assert canonical_league("SomeNewLeague") == "SomeNewLeague"


def test_region_for_known_leagues():
    assert region_for("LCK") == ("KR", "Korea")
    assert region_for("LTA S")[0] == "SA"


def test_region_for_unknown_raises():
    with pytest.raises(KeyError):
        region_for("SomeNewLeague")


def test_get_class_known_and_default():
    assert get_class("Azir") == ChampionClass.MAGE
    assert get_class("NonexistentChampion") == DEFAULT_CLASS
