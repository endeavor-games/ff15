import json
from dataclasses import asdict
from unittest.mock import MagicMock

import pytest

from src.manager.application.tournament_simulator import (
    ManagerChemistryAdapter,
    ManagerTeamStrengthAdapter,
    TournamentSimulator,
)
from src.manager.domain.tournament import TournamentMatch
from src.shared_kernel.value_objects import Role
from src.simulation.application.ports import ChemistryRosterSource, TeamStrengthSource
from src.simulation.domain.entities import SimulatedMatch

_ROLES = (Role.TOP, Role.JUNGLE, Role.MID, Role.ADC, Role.SUPPORT)
user_overalls = {r: 75.0 for r in _ROLES}
opponent_overalls = {r: 70.0 for r in _ROLES}

user_roster = [
    {"team_id": 0, "splits_together": 1, "country": "BR", "home_region_id": 1,
     "role": r.value, "handle": f"me-{r.value}", "team": "G2 Esports", "year": 2024}
    for r in _ROLES
]
opponent_roster = [
    {"team_id": 101, "splits_together": 2, "country": "KR", "home_region_id": 2,
     "role": r.value, "handle": f"them-{r.value}", "team": "Gen.G", "year": 2024}
    for r in _ROLES
]


def test_manager_team_strength_adapter():
    mock_base = MagicMock(spec=TeamStrengthSource)
    mock_base.role_overalls.return_value = opponent_overalls
    mock_base.label.return_value = "LOUD"
    mock_base.season_id.return_value = 1

    adapter = ManagerTeamStrengthAdapter(
        user_overalls=user_overalls,
        user_label="Seu time",
        base_strength=mock_base,
    )

    assert isinstance(adapter, TeamStrengthSource)

    # For team_season_id == 0
    assert adapter.role_overalls(0) == user_overalls
    assert adapter.label(0) == "Seu time"
    assert adapter.season_id(0) is None
    mock_base.role_overalls.assert_not_called()
    mock_base.label.assert_not_called()
    mock_base.season_id.assert_not_called()

    # For team_season_id == 101
    assert adapter.role_overalls(101) == opponent_overalls
    mock_base.role_overalls.assert_called_once_with(101)

    assert adapter.label(101) == "LOUD"
    mock_base.label.assert_called_once_with(101)

    assert adapter.season_id(101) == 1
    mock_base.season_id.assert_called_once_with(101)

    # If base_strength is None and called with team_season_id > 0, raises ValueError
    adapter_no_base = ManagerTeamStrengthAdapter(
        user_overalls=user_overalls,
        user_label="Seu time",
        base_strength=None,
    )
    with pytest.raises(ValueError):
        adapter_no_base.role_overalls(101)

    with pytest.raises(ValueError):
        adapter_no_base.label(101)

    with pytest.raises(ValueError):
        adapter_no_base.season_id(101)


def test_manager_team_strength_adapter_boosts_only_opponent_overalls():
    mock_base = MagicMock(spec=TeamStrengthSource)
    mock_base.role_overalls.return_value = dict(opponent_overalls)

    adapter = ManagerTeamStrengthAdapter(
        user_overalls=user_overalls,
        base_strength=mock_base,
        opponent_boost=1.08,
    )

    # Time do usuário nunca é reforçado.
    assert adapter.role_overalls(0) == user_overalls

    boosted = adapter.role_overalls(101)
    for role, value in opponent_overalls.items():
        assert boosted[role] == pytest.approx(value * 1.08)


def test_manager_chemistry_adapter():
    mock_base = MagicMock(spec=ChemistryRosterSource)
    mock_base.roster.return_value = opponent_roster

    adapter = ManagerChemistryAdapter(
        user_roster=user_roster,
        base_chemistry=mock_base,
    )

    assert isinstance(adapter, ChemistryRosterSource)

    # For team_season_id == 0
    assert adapter.roster(0) == user_roster
    mock_base.roster.assert_not_called()

    # For team_season_id == 101
    assert adapter.roster(101) == opponent_roster
    mock_base.roster.assert_called_once_with(101)

    # If base_chemistry is None and called with team_season_id > 0, raises ValueError
    adapter_no_base = ManagerChemistryAdapter(
        user_roster=user_roster,
        base_chemistry=None,
    )
    with pytest.raises(ValueError):
        adapter_no_base.roster(101)


def test_tournament_simulator_bo1_simulation():
    mock_strength = MagicMock(spec=TeamStrengthSource)
    mock_strength.role_overalls.side_effect = lambda tid: user_overalls if tid == 0 else opponent_overalls
    mock_strength.label.side_effect = lambda tid: "Seu time" if tid == 0 else "Opponent"
    mock_strength.season_id.return_value = None

    mock_chemistry = MagicMock(spec=ChemistryRosterSource)
    mock_chemistry.roster.side_effect = lambda tid: user_roster if tid == 0 else opponent_roster

    simulator = TournamentSimulator(
        user_overalls=user_overalls,
        user_roster=user_roster,
        user_label="Seu time",
        base_strength=mock_strength,
        base_chemistry=mock_chemistry,
    )

    match = TournamentMatch(
        id="G_A_R1_1",
        phase="GROUPS",
        round_num=1,
        group_name="A",
        team_a_id=0,
        team_b_id=101,
        match_format="BO1",
    )

    result = simulator.simulate_match(match, seed=42)

    assert isinstance(result, SimulatedMatch)
    assert match.played is True
    assert match.winner_id in (0, 101)
    assert match.score_a + match.score_b == 1
    assert (match.winner_id == 0 and match.score_a == 1) or (match.winner_id == 101 and match.score_b == 1)
    assert isinstance(match.narrative_log, list)
    assert len(match.narrative_log) > 0
    assert all(isinstance(line, str) for line in match.narrative_log)


def test_tournament_simulator_bo3_and_bo5():
    mock_strength = MagicMock(spec=TeamStrengthSource)
    mock_strength.role_overalls.return_value = opponent_overalls
    mock_strength.label.return_value = "Opponent"

    mock_chemistry = MagicMock(spec=ChemistryRosterSource)
    mock_chemistry.roster.return_value = opponent_roster

    simulator = TournamentSimulator(
        user_overalls=user_overalls,
        user_roster=user_roster,
        base_strength=mock_strength,
        base_chemistry=mock_chemistry,
    )

    # BO3
    match_bo3 = TournamentMatch(
        id="SF_1",
        phase="SEMIS",
        round_num=1,
        group_name=None,
        team_a_id=0,
        team_b_id=101,
        match_format="BO3",
    )
    simulator.simulate_match(match_bo3, seed=10)
    assert match_bo3.played is True
    assert (match_bo3.score_a, match_bo3.score_b) in [(2, 0), (2, 1), (0, 2), (1, 2)]
    winning_score = max(match_bo3.score_a, match_bo3.score_b)
    assert winning_score == 2
    if match_bo3.score_a > match_bo3.score_b:
        assert match_bo3.winner_id == match_bo3.team_a_id
    else:
        assert match_bo3.winner_id == match_bo3.team_b_id

    # BO5
    match_bo5 = TournamentMatch(
        id="F_1",
        phase="FINALS",
        round_num=2,
        group_name=None,
        team_a_id=0,
        team_b_id=101,
        match_format="BO5",
    )
    simulator.simulate_match(match_bo5, seed=20)
    assert match_bo5.played is True
    assert (match_bo5.score_a, match_bo5.score_b) in [(3, 0), (3, 1), (3, 2), (0, 3), (1, 3), (2, 3)]
    winning_score_bo5 = max(match_bo5.score_a, match_bo5.score_b)
    assert winning_score_bo5 == 3
    if match_bo5.score_a > match_bo5.score_b:
        assert match_bo5.winner_id == match_bo5.team_a_id
    else:
        assert match_bo5.winner_id == match_bo5.team_b_id


def test_tournament_simulator_deterministic_with_seed():
    def make_simulator():
        mock_strength = MagicMock(spec=TeamStrengthSource)
        mock_strength.role_overalls.return_value = opponent_overalls
        mock_strength.label.return_value = "Opponent"
        mock_chemistry = MagicMock(spec=ChemistryRosterSource)
        mock_chemistry.roster.return_value = opponent_roster
        return TournamentSimulator(
            user_overalls=user_overalls,
            user_roster=user_roster,
            base_strength=mock_strength,
            base_chemistry=mock_chemistry,
        )

    sim1 = make_simulator()
    match1 = TournamentMatch(
        id="M1",
        phase="GROUPS",
        round_num=1,
        group_name="A",
        team_a_id=0,
        team_b_id=101,
        match_format="BO3",
    )
    res1 = sim1.simulate_match(match1, seed=12345)

    sim2 = make_simulator()
    match2 = TournamentMatch(
        id="M1",
        phase="GROUPS",
        round_num=1,
        group_name="A",
        team_a_id=0,
        team_b_id=101,
        match_format="BO3",
    )
    res2 = sim2.simulate_match(match2, seed=12345)

    assert match1.winner_id == match2.winner_id
    assert match1.score_a == match2.score_a
    assert match1.score_b == match2.score_b
    assert match1.narrative_log == match2.narrative_log
    assert [g.winner_is_a for g in res1.games] == [g.winner_is_a for g in res2.games]


def test_tournament_simulator_user_as_team_b():
    mock_strength = MagicMock(spec=TeamStrengthSource)
    mock_strength.role_overalls.return_value = opponent_overalls
    mock_strength.label.return_value = "Opponent"
    mock_chemistry = MagicMock(spec=ChemistryRosterSource)
    mock_chemistry.roster.return_value = opponent_roster

    simulator = TournamentSimulator(
        user_overalls=user_overalls,
        user_roster=user_roster,
        base_strength=mock_strength,
        base_chemistry=mock_chemistry,
    )

    match = TournamentMatch(
        id="M2",
        phase="GROUPS",
        round_num=1,
        group_name="A",
        team_a_id=101,
        team_b_id=0,
        match_format="BO1",
    )
    res = simulator.simulate_match(match, seed=42)
    expected_winner = match.team_a_id if res.winner_is_a else match.team_b_id
    assert match.winner_id == expected_winner
    assert match.score_a == res.wins_a
    assert match.score_b == res.wins_b


def test_tournament_simulator_populates_games_narrative():
    mock_strength = MagicMock(spec=TeamStrengthSource)
    mock_strength.role_overalls.return_value = opponent_overalls
    mock_strength.label.return_value = "Opponent"
    mock_chemistry = MagicMock(spec=ChemistryRosterSource)
    mock_chemistry.roster.return_value = opponent_roster
    simulator = TournamentSimulator(
        user_overalls=user_overalls,
        user_roster=user_roster,
        base_strength=mock_strength,
        base_chemistry=mock_chemistry,
    )
    match = TournamentMatch(
        id="M1",
        phase="GROUPS",
        round_num=1,
        group_name="A",
        team_a_id=0,
        team_b_id=101,
        match_format="BO3",
    )
    simulator.simulate_match(match, seed=42)
    assert match.games_narrative is not None
    assert len(match.games_narrative) == match.score_a + match.score_b
    assert all("acts" in g and len(g["acts"]) == 3 for g in match.games_narrative)




def _play(team_a_id: int, team_b_id: int) -> TournamentMatch:
    strength = MagicMock(spec=TeamStrengthSource)
    strength.role_overalls.return_value = opponent_overalls
    strength.label.side_effect = lambda tid: f"T{tid}"
    chemistry = MagicMock(spec=ChemistryRosterSource)
    chemistry.roster.return_value = opponent_roster
    simulator = TournamentSimulator(
        user_overalls=user_overalls, user_roster=user_roster,
        base_strength=strength, base_chemistry=chemistry,
    )
    match = TournamentMatch(id="M1", phase="GROUPS", round_num=1, group_name="A",
                            team_a_id=team_a_id, team_b_id=team_b_id, match_format="BO3")
    simulator.simulate_match(match, seed=42)
    return match


def test_user_match_keeps_events_and_rosters():
    match = _play(team_a_id=101, team_b_id=0)
    assert all(g["timeline"][-1]["kind"] == "nexus" for g in match.games_narrative)
    assert [p["handle"] for p in match.rosters["b"]] == [p["handle"] for p in user_roster]
    assert match.rosters["a"][0] == {"role": "TOP", "handle": "them-TOP", "team": "Gen.G", "year": 2024}
    json.dumps(asdict(match))


def test_other_matches_do_not_store_events():
    match = _play(team_a_id=101, team_b_id=102)
    assert match.rosters is None
    assert all(g["timeline"] == [] for g in match.games_narrative)
