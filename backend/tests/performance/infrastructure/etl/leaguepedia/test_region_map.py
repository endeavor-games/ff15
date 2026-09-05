from __future__ import annotations

import pytest

from src.performance.infrastructure.etl.leaguepedia.region_map import (
    COUNTRY_TO_REGION,
    derive_region,
)


@pytest.mark.parametrize("country,code", [
    ("South Korea", "KR"),
    ("China", "CN"),
    ("Denmark", "EU"),
    ("United States", "NA"),
    ("Brazil", "SA"),
    ("Vietnam", "VN"),
    ("Japan", "AP"),
])
def test_known_countries_map_to_region(country, code):
    assert derive_region(country) == code


def test_unknown_country_returns_none():
    assert derive_region("Kazakhstan") is None


def test_none_and_empty_return_none():
    assert derive_region(None) is None
    assert derive_region("") is None
    assert derive_region("   ") is None


def test_whitespace_is_trimmed():
    assert derive_region("  South Korea  ") == "KR"


def test_every_mapped_code_is_one_of_the_seven_seeded_regions():
    assert set(COUNTRY_TO_REGION.values()) <= {"KR", "CN", "EU", "NA", "SA", "AP", "VN"}
