from dataclasses import dataclass

import pytest

from src.rating.domain.services import IncompleteRoster, select_starters
from src.shared_kernel.value_objects import Role


@dataclass
class Row:
    id: int
    role: Role
    games_played: int


def _full(**overrides):
    rows = [
        Row(id=1, role=Role.TOP, games_played=18),
        Row(id=2, role=Role.JUNGLE, games_played=18),
        Row(id=3, role=Role.MID, games_played=18),
        Row(id=4, role=Role.ADC, games_played=18),
        Row(id=5, role=Role.SUPPORT, games_played=18),
    ]
    return rows


def test_picks_the_5_roles():
    starters = select_starters(_full())
    assert set(starters) == {Role.TOP, Role.JUNGLE, Role.MID, Role.ADC, Role.SUPPORT}
    assert starters[Role.MID].id == 3


def test_starter_is_most_games_played():
    rows = _full() + [Row(id=88, role=Role.MID, games_played=3)]
    assert select_starters(rows)[Role.MID].id == 3  # 18 > 3


def test_tie_breaks_on_lowest_id():
    rows = _full() + [Row(id=90, role=Role.MID, games_played=18)]  # empata com id 3
    assert select_starters(rows)[Role.MID].id == 3


def test_missing_role_raises():
    rows = [r for r in _full() if r.role != Role.SUPPORT]
    with pytest.raises(IncompleteRoster) as exc:
        select_starters(rows)
    assert exc.value.missing_roles == [Role.SUPPORT]


def test_empty_raises_all_five_missing():
    with pytest.raises(IncompleteRoster) as exc:
        select_starters([])
    assert exc.value.missing_roles == [Role.TOP, Role.JUNGLE, Role.MID, Role.ADC, Role.SUPPORT]
