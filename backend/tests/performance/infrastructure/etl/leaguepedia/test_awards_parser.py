from __future__ import annotations

import pytest

from src.performance.infrastructure.etl.leaguepedia.awards_parser import (
    is_playoff_event,
    match_tournament_to_season,
    parse_award_code,
)


@pytest.mark.parametrize(
    "description,expected",
    [
        ("Regular Season MVP", "SPLIT_MVP"),
        ("Split MVP", "SPLIT_MVP"),
        ("Player of the Split", "SPLIT_MVP"),
        ("MVP", "SPLIT_MVP"),
        ("Finals MVP", "FINALS_MVP"),
        ("Playoff MVP", "FINALS_MVP"),
        ("1st All-Pro Team", "ALL_PRO_1ST"),
        ("All-Pro 1st Team", "ALL_PRO_1ST"),
        ("2nd All-Pro Team", "ALL_PRO_2ND"),
        ("All-Pro 2nd Team", "ALL_PRO_2ND"),
        ("3rd All-Pro Team", "ALL_PRO_3RD"),
        ("All-Pro 3rd Team", "ALL_PRO_3RD"),
        ("Rookie of the Split", "ROOKIE_OF_SPLIT"),
        ("Outstanding Rookie", "ROOKIE_OF_SPLIT"),
        ("Most Valuable Player", "SPLIT_MVP"),
        ("Final MVP", "FINALS_MVP"),
        ("All Pro Team", "ALL_PRO_1ST"),
        ("1st Round MVP", None),
        ("2nd Round MVP", None),
        ("Best Coach", None),
        ("Best Top", None),
        ("Best Ad", None),
        ("Coach of the Split", None),
        ("Man of the Match", None),
        ("", None),
        (None, None),
    ],
)
def test_parse_award_code(description, expected):
    assert parse_award_code(description) == expected


@pytest.mark.parametrize(
    "event,expected",
    [
        ("LCK 2024 Spring Playoffs", True),
        ("CBLOL 2024 Split 1 Playoffs", True),
        ("LCS 2024 Championship", True),
        ("LEC 2024 Season Finals", True),
        ("LCK 2024 Spring Season", False),
        ("CBLOL 2024 Split 1", False),
    ],
)
def test_is_playoff_event(event, expected):
    assert is_playoff_event(event) is expected


def test_match_tournament_to_season():
    lookup = {
        ("LCK", 2024, "Spring"): 101,
        ("CBLOL", 2024, "Split 1"): 102,
    }
    assert match_tournament_to_season("LCK 2024 Spring Season", lookup) == 101
    assert match_tournament_to_season("LCK/2024 Season/Spring Season", lookup) == 101
    assert match_tournament_to_season("LCK 2024 Spring Playoffs", lookup) == 101
    assert match_tournament_to_season("CBLOL 2024 Split 1", lookup) == 102
    assert match_tournament_to_season("Unknown Event 2025", lookup) is None


def test_annual_season_takes_any_split_and_lta_names():
    lookup = {("LCS", 2025, "Ano"): 7, ("LCK", 2024, "Ano"): 8}
    assert match_tournament_to_season("LTA North 2025 Split 3 Playoffs", lookup) == 7
    assert match_tournament_to_season("LTA North/2025 Season/Split 1", lookup) == 7
    assert match_tournament_to_season("LCK 2024 Summer Playoffs", lookup) == 8
    # split ainda casa quando não é anual
    assert match_tournament_to_season("LCK 2024 Spring Playoffs", {("LCK", 2024, "Spring"): 1}) == 1


@pytest.mark.parametrize(
    "event",
    ["LCK CL 2024 Summer Playoffs", "LCK CL/2024 Season/Summer Playoffs",
     "LCS Academy 2025 Summer", "LTA 2025 Split 1 Playoffs"],
)
def test_annual_season_leaves_other_competitions_out(event):
    lookup = {("LCS", 2025, "Ano"): 7, ("LCK", 2024, "Ano"): 8}
    assert match_tournament_to_season(event, lookup) is None
