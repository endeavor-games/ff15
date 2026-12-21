from __future__ import annotations

import pytest

from src.manager.domain.tournament import (
    GroupStanding,
    TournamentMatch,
    TournamentState,
    TournamentTeam,
    advance_playoffs,
    calculate_group_standings,
    create_initial_tournament_state,
    create_playoff_bracket,
    from_dict,
    to_dict,
)


def _make_teams() -> tuple[TournamentTeam, list[TournamentTeam]]:
    user_team = TournamentTeam(
        id=1,
        name="User FC",
        is_user=True,
        overall=78.5,
        chemistry=65.0,
        team_season_id=10,
    )
    opponents = [
        TournamentTeam(
            id=i,
            name=f"Opponent {i}",
            is_user=False,
            overall=70.0 + i,
            chemistry=50.0 + i,
            team_season_id=10 + i,
        )
        for i in range(2, 9)
    ]
    return user_team, opponents


def test_create_initial_tournament_state():
    user_team, opponents = _make_teams()

    # 1 user team + 7 opponent teams = 8 teams total
    state = create_initial_tournament_state(user_team, opponents)

    assert len(state.teams) == 8
    assert state.phase == "GROUPS"
    assert state.current_round == 1
    assert state.champion_id is None
    assert state.user_final_rank is None

    # Raises ValueError if not 7 opponent teams
    with pytest.raises(ValueError, match="7 opponent teams"):
        create_initial_tournament_state(user_team, opponents[:6])

    with pytest.raises(ValueError, match="7 opponent teams"):
        create_initial_tournament_state(user_team, opponents + [opponents[0]])

    # Raises ValueError if duplicate team IDs or duplicate team names
    with pytest.raises(ValueError, match="unique IDs"):
        dup_id_opponents = [TournamentTeam(id=user_team.id, name="Unique Name", is_user=False, overall=70, chemistry=50)] + opponents[1:]
        create_initial_tournament_state(user_team, dup_id_opponents)

    with pytest.raises(ValueError, match="unique names"):
        dup_name_opponents = [TournamentTeam(id=999, name=opponents[1].name, is_user=False, overall=70, chemistry=50)] + opponents[1:]
        create_initial_tournament_state(user_team, dup_name_opponents)

    # User team is in Group A
    group_a_team_ids = {s.team_id for s in state.standings["A"]}
    group_b_team_ids = {s.team_id for s in state.standings["B"]}

    assert user_team.id in group_a_team_ids
    assert user_team.id not in group_b_team_ids

    user_standings = [s for s in state.standings["A"] if s.team_id == user_team.id]
    assert len(user_standings) == 1
    assert user_standings[0].is_user is True

    assert not any(s.is_user for s in state.standings["B"])

    # Exactly 12 group matches generated (3 rounds, 2 matches per group per round)
    assert len(state.matches) == 12
    for match in state.matches:
        assert match.phase == "GROUPS"
        assert match.match_format == "BO1"
        assert match.played is False
        assert match.winner_id is None
        assert match.score_a == 0
        assert match.score_b == 0

    # Verify rounds and match IDs
    for r in (1, 2, 3):
        r_matches = [m for m in state.matches if m.round_num == r]
        assert len(r_matches) == 4
        a_matches = [m for m in r_matches if m.group_name == "A"]
        b_matches = [m for m in r_matches if m.group_name == "B"]
        assert len(a_matches) == 2
        assert len(b_matches) == 2

        expected_a_ids = {f"G_A_R{r}_1", f"G_A_R{r}_2"}
        expected_b_ids = {f"G_B_R{r}_1", f"G_B_R{r}_2"}
        assert {m.id for m in a_matches} == expected_a_ids
        assert {m.id for m in b_matches} == expected_b_ids

    # Initial standings have 4 teams in A, 4 teams in B, all with 0 wins, 0 losses
    assert len(state.standings["A"]) == 4
    assert len(state.standings["B"]) == 4
    for group_key in ("A", "B"):
        for standing in state.standings[group_key]:
            assert standing.wins == 0
            assert standing.losses == 0
            assert standing.game_diff == 0
            assert standing.rank in (1, 2, 3, 4)


def test_calculate_group_standings():
    teams = [
        TournamentTeam(id=1, name="Team 1", is_user=True, overall=80.0, chemistry=70.0),
        TournamentTeam(id=2, name="Team 2", is_user=False, overall=78.0, chemistry=60.0),
        TournamentTeam(id=3, name="Team 3", is_user=False, overall=76.0, chemistry=50.0),
        TournamentTeam(id=4, name="Team 4", is_user=False, overall=74.0, chemistry=40.0),
    ]

    # Subtest 1: Clear hierarchy without ties (3-0, 2-1, 1-2, 0-3)
    matches_clear = [
        TournamentMatch(
            id="G_A_R1_1", phase="GROUPS", round_num=1, group_name="A",
            team_a_id=1, team_b_id=2, match_format="BO1", played=True,
            winner_id=1, score_a=1, score_b=0
        ),
        TournamentMatch(
            id="G_A_R1_2", phase="GROUPS", round_num=1, group_name="A",
            team_a_id=3, team_b_id=4, match_format="BO1", played=True,
            winner_id=3, score_a=1, score_b=0
        ),
        TournamentMatch(
            id="G_A_R2_1", phase="GROUPS", round_num=2, group_name="A",
            team_a_id=1, team_b_id=3, match_format="BO1", played=True,
            winner_id=1, score_a=1, score_b=0
        ),
        TournamentMatch(
            id="G_A_R2_2", phase="GROUPS", round_num=2, group_name="A",
            team_a_id=2, team_b_id=4, match_format="BO1", played=True,
            winner_id=2, score_a=1, score_b=0
        ),
        TournamentMatch(
            id="G_A_R3_1", phase="GROUPS", round_num=3, group_name="A",
            team_a_id=1, team_b_id=4, match_format="BO1", played=True,
            winner_id=1, score_a=1, score_b=0
        ),
        TournamentMatch(
            id="G_A_R3_2", phase="GROUPS", round_num=3, group_name="A",
            team_a_id=2, team_b_id=3, match_format="BO1", played=True,
            winner_id=2, score_a=1, score_b=0
        ),
    ]

    standings = calculate_group_standings(teams, matches_clear, "A")
    assert len(standings) == 4
    assert [s.team_id for s in standings] == [1, 2, 3, 4]
    assert [s.rank for s in standings] == [1, 2, 3, 4]
    assert standings[0].wins == 3 and standings[0].losses == 0 and standings[0].game_diff == 3
    assert standings[1].wins == 2 and standings[1].losses == 1 and standings[1].game_diff == 1
    assert standings[2].wins == 1 and standings[2].losses == 2 and standings[2].game_diff == -1
    assert standings[3].wins == 0 and standings[3].losses == 3 and standings[3].game_diff == -3

    # Subtest 2: Head-to-head tiebreak when 2 teams have the same wins
    # Both T1 and T2 have 2 wins. But T2 beat T1 head-to-head!
    matches_h2h = [
        TournamentMatch(
            id="G_A_R1_1", phase="GROUPS", round_num=1, group_name="A",
            team_a_id=1, team_b_id=2, match_format="BO1", played=True,
            winner_id=2, score_a=0, score_b=1  # T2 beat T1
        ),
        TournamentMatch(
            id="G_A_R1_2", phase="GROUPS", round_num=1, group_name="A",
            team_a_id=3, team_b_id=4, match_format="BO1", played=True,
            winner_id=4, score_a=0, score_b=1  # T4 beat T3
        ),
        TournamentMatch(
            id="G_A_R2_1", phase="GROUPS", round_num=2, group_name="A",
            team_a_id=1, team_b_id=3, match_format="BO1", played=True,
            winner_id=1, score_a=1, score_b=0  # T1 beat T3
        ),
        TournamentMatch(
            id="G_A_R2_2", phase="GROUPS", round_num=2, group_name="A",
            team_a_id=2, team_b_id=4, match_format="BO1", played=True,
            winner_id=2, score_a=1, score_b=0  # T2 beat T4
        ),
        TournamentMatch(
            id="G_A_R3_1", phase="GROUPS", round_num=3, group_name="A",
            team_a_id=1, team_b_id=4, match_format="BO1", played=True,
            winner_id=1, score_a=1, score_b=0  # T1 beat T4
        ),
        TournamentMatch(
            id="G_A_R3_2", phase="GROUPS", round_num=3, group_name="A",
            team_a_id=2, team_b_id=3, match_format="BO1", played=True,
            winner_id=3, score_a=0, score_b=1  # T3 beat T2
        ),
    ]

    standings_h2h = calculate_group_standings(teams, matches_h2h, "A")
    assert standings_h2h[0].team_id == 2
    assert standings_h2h[0].rank == 1
    assert standings_h2h[0].wins == 2

    assert standings_h2h[1].team_id == 1
    assert standings_h2h[1].rank == 2
    assert standings_h2h[1].wins == 2

    # Between T3 and T4 (both 1 win): T4 beat T3 head-to-head
    assert standings_h2h[2].team_id == 4
    assert standings_h2h[2].rank == 3
    assert standings_h2h[3].team_id == 3
    assert standings_h2h[3].rank == 4

    # Subtest 3: Deterministic secondary tiebreak (game_diff, overall)
    # 3-way circular tie: T1 beat T2, T2 beat T3, T3 beat T1 (all 2-1). T4 is 0-3.
    matches_gamediff = [
        TournamentMatch(
            id="G_A_R1_1", phase="GROUPS", round_num=1, group_name="A",
            team_a_id=1, team_b_id=2, match_format="BO1", played=True,
            winner_id=1, score_a=2, score_b=0
        ),
        TournamentMatch(
            id="G_A_R1_2", phase="GROUPS", round_num=1, group_name="A",
            team_a_id=3, team_b_id=4, match_format="BO1", played=True,
            winner_id=3, score_a=1, score_b=0
        ),
        TournamentMatch(
            id="G_A_R2_1", phase="GROUPS", round_num=2, group_name="A",
            team_a_id=1, team_b_id=3, match_format="BO1", played=True,
            winner_id=3, score_a=0, score_b=1
        ),
        TournamentMatch(
            id="G_A_R2_2", phase="GROUPS", round_num=2, group_name="A",
            team_a_id=2, team_b_id=4, match_format="BO1", played=True,
            winner_id=2, score_a=1, score_b=0
        ),
        TournamentMatch(
            id="G_A_R3_1", phase="GROUPS", round_num=3, group_name="A",
            team_a_id=1, team_b_id=4, match_format="BO1", played=True,
            winner_id=1, score_a=1, score_b=0
        ),
        TournamentMatch(
            id="G_A_R3_2", phase="GROUPS", round_num=3, group_name="A",
            team_a_id=2, team_b_id=3, match_format="BO1", played=True,
            winner_id=2, score_a=1, score_b=0
        ),
    ]

    standings_gd = calculate_group_standings(teams, matches_gamediff, "A")
    assert [s.team_id for s in standings_gd[:3]] == [1, 3, 2]
    assert [s.rank for s in standings_gd] == [1, 2, 3, 4]


def test_create_playoff_bracket():
    standings_a = [
        GroupStanding(team_id=101, team_name="A1", is_user=True, wins=3, losses=0, game_diff=3, rank=1),
        GroupStanding(team_id=102, team_name="A2", is_user=False, wins=2, losses=1, game_diff=1, rank=2),
        GroupStanding(team_id=103, team_name="A3", is_user=False, wins=1, losses=2, game_diff=-1, rank=3),
        GroupStanding(team_id=104, team_name="A4", is_user=False, wins=0, losses=3, game_diff=-3, rank=4),
    ]
    standings_b = [
        GroupStanding(team_id=201, team_name="B1", is_user=False, wins=3, losses=0, game_diff=3, rank=1),
        GroupStanding(team_id=202, team_name="B2", is_user=False, wins=2, losses=1, game_diff=1, rank=2),
        GroupStanding(team_id=203, team_name="B3", is_user=False, wins=1, losses=2, game_diff=-1, rank=3),
        GroupStanding(team_id=204, team_name="B4", is_user=False, wins=0, losses=3, game_diff=-3, rank=4),
    ]

    bracket = create_playoff_bracket(standings_a, standings_b)

    assert len(bracket) == 4
    for m in bracket:
        assert m.phase == "QUARTERS"
        assert m.match_format == "BO3"
        assert m.played is False
        assert m.winner_id is None

    matches_by_id = {m.id: m for m in bracket}

    # QF1: 1ºA vs 4ºB
    assert matches_by_id["QF1"].team_a_id == 101
    assert matches_by_id["QF1"].team_b_id == 204

    # QF2: 2ºA vs 3ºB
    assert matches_by_id["QF2"].team_a_id == 102
    assert matches_by_id["QF2"].team_b_id == 203

    # QF3: 1ºB vs 4ºA
    assert matches_by_id["QF3"].team_a_id == 201
    assert matches_by_id["QF3"].team_b_id == 104

    # QF4: 2ºB vs 3ºA
    assert matches_by_id["QF4"].team_a_id == 202
    assert matches_by_id["QF4"].team_b_id == 103


def test_advance_playoffs():
    # 1. Advance from QUARTERS to SEMIS
    qf_matches = [
        TournamentMatch(
            id="QF1", phase="QUARTERS", round_num=1, group_name=None,
            team_a_id=101, team_b_id=204, match_format="BO3", played=True,
            winner_id=101, score_a=2, score_b=0
        ),
        TournamentMatch(
            id="QF2", phase="QUARTERS", round_num=1, group_name=None,
            team_a_id=102, team_b_id=203, match_format="BO3", played=True,
            winner_id=102, score_a=2, score_b=1
        ),
        TournamentMatch(
            id="QF3", phase="QUARTERS", round_num=1, group_name=None,
            team_a_id=201, team_b_id=104, match_format="BO3", played=True,
            winner_id=201, score_a=2, score_b=0
        ),
        TournamentMatch(
            id="QF4", phase="QUARTERS", round_num=1, group_name=None,
            team_a_id=202, team_b_id=103, match_format="BO3", played=True,
            winner_id=202, score_a=2, score_b=1
        ),
    ]

    next_phase, sf_matches, champ_id = advance_playoffs(qf_matches, "QUARTERS")
    assert next_phase == "SEMIS"
    assert champ_id is None
    assert len(sf_matches) == 2

    sf_by_id = {m.id: m for m in sf_matches}
    # SF1: Winner QF1 vs Winner QF2
    assert sf_by_id["SF1"].team_a_id == 101
    assert sf_by_id["SF1"].team_b_id == 102
    assert sf_by_id["SF1"].match_format == "BO3"
    assert sf_by_id["SF1"].phase == "SEMIS"
    assert sf_by_id["SF1"].played is False

    # SF2: Winner QF3 vs Winner QF4
    assert sf_by_id["SF2"].team_a_id == 201
    assert sf_by_id["SF2"].team_b_id == 202
    assert sf_by_id["SF2"].match_format == "BO3"
    assert sf_by_id["SF2"].phase == "SEMIS"
    assert sf_by_id["SF2"].played is False

    # 2. Advance from SEMIS to FINALS
    completed_sf = [
        TournamentMatch(
            id="SF1", phase="SEMIS", round_num=1, group_name=None,
            team_a_id=101, team_b_id=102, match_format="BO3", played=True,
            winner_id=101, score_a=2, score_b=1
        ),
        TournamentMatch(
            id="SF2", phase="SEMIS", round_num=1, group_name=None,
            team_a_id=201, team_b_id=202, match_format="BO3", played=True,
            winner_id=201, score_a=2, score_b=0
        ),
    ]

    next_phase, final_matches, champ_id = advance_playoffs(completed_sf, "SEMIS")
    assert next_phase == "FINALS"
    assert champ_id is None
    assert len(final_matches) == 1

    final_match = final_matches[0]
    # FINAL: Winner SF1 vs Winner SF2
    assert final_match.id == "FINAL"
    assert final_match.team_a_id == 101
    assert final_match.team_b_id == 201
    assert final_match.match_format == "BO5"
    assert final_match.phase == "FINALS"
    assert final_match.played is False

    # 3. Advance from FINALS to COMPLETED
    completed_final = [
        TournamentMatch(
            id="FINAL", phase="FINALS", round_num=1, group_name=None,
            team_a_id=101, team_b_id=201, match_format="BO5", played=True,
            winner_id=101, score_a=3, score_b=2
        )
    ]

    next_phase, comp_matches, champ_id = advance_playoffs(completed_final, "FINALS")
    assert next_phase == "COMPLETED"
    assert comp_matches == []
    assert champ_id == 101

    # 4. Raises ValueError if trying to advance before all current phase matches are played
    unplayed_qf = [
        TournamentMatch(
            id="QF1", phase="QUARTERS", round_num=1, group_name=None,
            team_a_id=101, team_b_id=204, match_format="BO3", played=True,
            winner_id=101, score_a=2, score_b=0
        ),
        TournamentMatch(
            id="QF2", phase="QUARTERS", round_num=1, group_name=None,
            team_a_id=102, team_b_id=203, match_format="BO3", played=False,
            winner_id=None, score_a=0, score_b=0
        ),
    ]
    with pytest.raises(ValueError, match="played"):
        advance_playoffs(unplayed_qf, "QUARTERS")


def test_serialization_roundtrip():
    user_team, opponents = _make_teams()
    state = create_initial_tournament_state(user_team, opponents)

    # Record some match results
    m1 = state.matches[0]
    m1.played = True
    m1.winner_id = m1.team_a_id
    m1.score_a = 1
    m1.score_b = 0
    m1.narrative_log = ["First blood in top lane", "Nexus destroyed"]
    m1.games_narrative = [{"game_number": 1, "acts": []}]

    # Calculate standings for Group A
    state.standings["A"] = calculate_group_standings(state.teams, state.matches, "A")
    state.champion_id = 1
    state.user_final_rank = "CHAMPION"

    serialized = to_dict(state)
    assert isinstance(serialized, dict)
    assert serialized["phase"] == "GROUPS"
    assert serialized["champion_id"] == 1
    assert serialized["user_final_rank"] == "CHAMPION"
    assert isinstance(serialized["teams"], list)
    assert isinstance(serialized["matches"], list)
    assert isinstance(serialized["standings"], dict)

    deserialized = from_dict(serialized)
    assert isinstance(deserialized, TournamentState)
    assert deserialized == state

    # Check that individual types were restored
    assert isinstance(deserialized.teams[0], TournamentTeam)
    assert isinstance(deserialized.matches[0], TournamentMatch)
    assert isinstance(deserialized.standings["A"][0], GroupStanding)
    assert deserialized.matches[0].narrative_log == ["First blood in top lane", "Nexus destroyed"]


def test_old_state_without_rosters_still_loads():
    user_team, opponents = _make_teams()
    data = to_dict(create_initial_tournament_state(user_team, opponents))
    for m in data["matches"]:
        m.pop("rosters")
    assert all(m.rosters is None for m in from_dict(data).matches)


def test_rosters_survive_the_roundtrip():
    user_team, opponents = _make_teams()
    state = create_initial_tournament_state(user_team, opponents)
    state.matches[0].rosters = {"a": [{"role": "TOP", "handle": "x", "team": "T1", "year": 2024}], "b": []}
    assert from_dict(to_dict(state)) == state
