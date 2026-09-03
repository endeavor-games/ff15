import pytest

from src.competition.domain.league import (
    GroupMatchup,
    GroupStage,
    InvalidLeagueSize,
)


def test_split_snake_10_teams():
    plan = GroupStage.build(list(range(1, 11)))  # seeds 1..10
    assert plan.groups["A"] == [1, 4, 5, 8, 9]
    assert plan.groups["B"] == [2, 3, 6, 7, 10]


def test_split_snake_8_teams():
    plan = GroupStage.build(list(range(1, 9)))
    assert plan.groups["A"] == [1, 4, 5, 8]
    assert plan.groups["B"] == [2, 3, 6, 7]


def test_split_odd_group_a_gets_extra():
    plan = GroupStage.build(list(range(1, 10)))  # 9 teams
    assert len(plan.groups["A"]) == 5
    assert len(plan.groups["B"]) == 4


def test_round_robin_schedule_is_complete_and_intra_group():
    plan = GroupStage.build(list(range(1, 11)))
    per_group = {"A": 0, "B": 0}
    for m in plan.matchups:
        per_group[m.group] += 1
        assert m.team_a_id in plan.groups[m.group]
        assert m.team_b_id in plan.groups[m.group]
    assert per_group == {"A": 10, "B": 10}  # C(5,2)
    pairs = {frozenset((m.team_a_id, m.team_b_id)) for m in plan.matchups}
    assert len(pairs) == 20  # sem repetição


def test_rejects_fewer_than_six():
    with pytest.raises(InvalidLeagueSize) as ei:
        GroupStage.build([1, 2, 3, 4, 5])
    assert ei.value.n_teams == 5


def test_six_teams_allowed_degenerate():
    plan = GroupStage.build([1, 2, 3, 4, 5, 6])
    assert len(plan.groups["A"]) == 3 and len(plan.groups["B"]) == 3
    assert isinstance(plan.matchups[0], GroupMatchup)
