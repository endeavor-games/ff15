from __future__ import annotations

import pytest

from src.performance.infrastructure.etl.leaguepedia.bio import (
    BioUpdate,
    build_bio_update,
    parse_birth_year,
)


@pytest.mark.parametrize("raw,expected", [
    ("1996-05-07", 1996),
    ("2005-01-01", 2005),
    ("1998", 1998),
    ("2000-00-00", 2000),
    ("", None),
    (None, None),
    ("   ", None),
    ("lixo", None),
    ("1975-01-01", None),   # antes de 1980 — implausível
    ("2020-01-01", None),   # depois de 2015 — implausível
])
def test_parse_birth_year(raw, expected):
    assert parse_birth_year(raw) == expected


def test_build_bio_update_full_row():
    row = {"OverviewPage": "Faker", "Name": "Lee Sang-hyeok",
           "Country": "South Korea", "Birthdate": "1996-05-07"}
    bio = build_bio_update(row, region_id=1)
    assert bio == BioUpdate(country="South Korea", home_region_id=1,
                            birth_year=1996, real_name="Lee Sang-hyeok")


def test_build_bio_update_empty_fields_become_none():
    row = {"OverviewPage": "X", "Name": "  ", "Country": "", "Birthdate": ""}
    bio = build_bio_update(row, region_id=None)
    assert bio == BioUpdate(country=None, home_region_id=None,
                            birth_year=None, real_name=None)


def test_build_bio_update_trims_strings():
    row = {"Name": "  Kim Gimoon  ", "Country": "  South Korea  ", "Birthdate": "2001-03-03"}
    bio = build_bio_update(row, region_id=2)
    assert bio.real_name == "Kim Gimoon"
    assert bio.country == "South Korea"


def test_bio_update_is_frozen():
    bio = BioUpdate(country=None, home_region_id=None, birth_year=None, real_name=None)
    with pytest.raises(Exception):
        bio.country = "X"  # type: ignore[misc]
