"""Tournament domain logic: groups, standings, playoffs brackets and phase progression.

Pure domain model and business rules: no database or FastAPI imports.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass
class TournamentTeam:
    id: int
    name: str
    is_user: bool
    overall: float
    chemistry: float
    team_season_id: int | None = None


@dataclass
class TournamentMatch:
    id: str
    phase: str
    round_num: int
    group_name: str | None
    team_a_id: int
    team_b_id: int
    match_format: str
    played: bool = False
    winner_id: int | None = None
    score_a: int = 0
    score_b: int = 0
    narrative_log: list[str] | None = None
    games_narrative: list[dict] | None = None
    #: Os dez titulares, só nas partidas do usuário: {"a": [...], "b": [...]}.
    rosters: dict | None = None


@dataclass
class GroupStanding:
    team_id: int
    team_name: str
    is_user: bool
    wins: int
    losses: int
    game_diff: int
    rank: int


@dataclass
class TournamentState:
    phase: str
    current_round: int
    teams: list[TournamentTeam]
    matches: list[TournamentMatch]
    standings: dict[str, list[GroupStanding]]
    champion_id: int | None = None
    user_final_rank: str | None = None


def create_initial_tournament_state(
    user_team: TournamentTeam,
    opponent_teams: list[TournamentTeam],
) -> TournamentState:
    """Creates the initial tournament state with 8 teams split into groups A and B.

    User team is placed in Group A with the first 3 opponents.
    The remaining 4 opponents form Group B.
    Generates 12 group matches (3 rounds, 2 matches per group per round).
    """
    if len(opponent_teams) != 7:
        raise ValueError(
            f"Expected exactly 7 opponent teams, got {len(opponent_teams)}"
        )

    all_teams = [user_team] + list(opponent_teams)
    all_team_ids = [t.id for t in all_teams]
    if len(set(all_team_ids)) != 8:
        raise ValueError("All 8 teams must have unique IDs")
    all_team_names = [t.name for t in all_teams]
    if len(set(all_team_names)) != 8:
        raise ValueError("All 8 teams must have unique names (no duplicate franchises)")

    group_a_teams = [user_team, opponent_teams[0], opponent_teams[1], opponent_teams[2]]
    group_b_teams = opponent_teams[3:7]

    # Standard round robin schedule for 4 teams [T0, T1, T2, T3]:
    # Round 1: T0 vs T1, T2 vs T3
    # Round 2: T0 vs T2, T1 vs T3
    # Round 3: T0 vs T3, T1 vs T2
    round_pairings = [
        [(0, 1), (2, 3)],  # Round 1
        [(0, 2), (1, 3)],  # Round 2
        [(0, 3), (1, 2)],  # Round 3
    ]

    matches: list[TournamentMatch] = []
    for round_idx, pairings in enumerate(round_pairings):
        round_num = round_idx + 1
        for group_name, g_teams in (("A", group_a_teams), ("B", group_b_teams)):
            for match_idx, (idx_a, idx_b) in enumerate(pairings):
                match_id = f"G_{group_name}_R{round_num}_{match_idx + 1}"
                matches.append(
                    TournamentMatch(
                        id=match_id,
                        phase="GROUPS",
                        round_num=round_num,
                        group_name=group_name,
                        team_a_id=g_teams[idx_a].id,
                        team_b_id=g_teams[idx_b].id,
                        match_format="BO1",
                        played=False,
                        winner_id=None,
                        score_a=0,
                        score_b=0,
                        narrative_log=None,
                    )
                )

    standings = {
        "A": calculate_group_standings(group_a_teams, matches, "A"),
        "B": calculate_group_standings(group_b_teams, matches, "B"),
    }

    return TournamentState(
        phase="GROUPS",
        current_round=1,
        teams=all_teams,
        matches=matches,
        standings=standings,
        champion_id=None,
        user_final_rank=None,
    )


def _sort_tied_teams(
    tied: list[TournamentTeam],
    stats: dict[int, dict[str, int]],
    matches: list[TournamentMatch],
) -> list[TournamentTeam]:
    """Recursively resolves ties among teams with the same win count.

    Tiebreaker hierarchy:
    1. Head-to-head wins among tied teams
    2. Overall game difference across all group matches
    3. Team overall rating (descending)
    4. Deterministic fallback by team id (ascending)
    """
    if len(tied) <= 1:
        return tied

    tied_ids = {t.id for t in tied}
    h2h_wins = {t.id: 0 for t in tied}

    for m in matches:
        if m.played and m.winner_id is not None:
            if m.team_a_id in tied_ids and m.team_b_id in tied_ids:
                if m.winner_id in h2h_wins:
                    h2h_wins[m.winner_id] += 1

    distinct_h2h = set(h2h_wins.values())
    if len(distinct_h2h) > 1:
        by_h2h: dict[int, list[TournamentTeam]] = {}
        for t in tied:
            by_h2h.setdefault(h2h_wins[t.id], []).append(t)

        resolved: list[TournamentTeam] = []
        for w in sorted(by_h2h.keys(), reverse=True):
            resolved.extend(_sort_tied_teams(by_h2h[w], stats, matches))
        return resolved

    # Head-to-head does not resolve the tie, fall back to secondary criteria
    return sorted(
        tied,
        key=lambda t: (
            stats[t.id]["game_diff"],
            t.overall,
            -t.id,  # -id with reverse=True means smaller id ranks first
        ),
        reverse=True,
    )


def calculate_group_standings(
    teams: list[TournamentTeam],
    matches: list[TournamentMatch],
    group_name: str,
) -> list[GroupStanding]:
    """Calculates rankings and statistics for teams in the specified group."""
    group_matches = [m for m in matches if m.group_name == group_name]

    if group_matches:
        group_team_ids = {m.team_a_id for m in group_matches} | {
            m.team_b_id for m in group_matches
        }
        group_teams = [t for t in teams if t.id in group_team_ids]
    else:
        group_teams = list(teams)

    stats: dict[int, dict[str, int]] = {
        t.id: {"wins": 0, "losses": 0, "game_diff": 0} for t in group_teams
    }

    for m in group_matches:
        if not m.played:
            continue

        team_a_in = m.team_a_id in stats
        team_b_in = m.team_b_id in stats
        if not (team_a_in or team_b_in):
            continue

        if m.score_a != 0 or m.score_b != 0:
            diff_a = m.score_a - m.score_b
            diff_b = m.score_b - m.score_a
        else:
            diff_a = 1 if m.winner_id == m.team_a_id else (-1 if m.winner_id == m.team_b_id else 0)
            diff_b = 1 if m.winner_id == m.team_b_id else (-1 if m.winner_id == m.team_a_id else 0)

        if team_a_in:
            if m.winner_id == m.team_a_id:
                stats[m.team_a_id]["wins"] += 1
            elif m.winner_id is not None:
                stats[m.team_a_id]["losses"] += 1
            stats[m.team_a_id]["game_diff"] += diff_a

        if team_b_in:
            if m.winner_id == m.team_b_id:
                stats[m.team_b_id]["wins"] += 1
            elif m.winner_id is not None:
                stats[m.team_b_id]["losses"] += 1
            stats[m.team_b_id]["game_diff"] += diff_b

    # Group teams by total wins descending
    teams_by_wins: dict[int, list[TournamentTeam]] = {}
    for t in group_teams:
        teams_by_wins.setdefault(stats[t.id]["wins"], []).append(t)

    sorted_teams: list[TournamentTeam] = []
    for wins_count in sorted(teams_by_wins.keys(), reverse=True):
        tied_group = teams_by_wins[wins_count]
        sorted_teams.extend(_sort_tied_teams(tied_group, stats, group_matches))

    standings: list[GroupStanding] = []
    for idx, t in enumerate(sorted_teams):
        st = stats[t.id]
        standings.append(
            GroupStanding(
                team_id=t.id,
                team_name=t.name,
                is_user=t.is_user,
                wins=st["wins"],
                losses=st["losses"],
                game_diff=st["game_diff"],
                rank=idx + 1,
            )
        )

    return standings


def create_playoff_bracket(
    standings_a: list[GroupStanding],
    standings_b: list[GroupStanding],
) -> list[TournamentMatch]:
    """Generates the 4 Quarterfinal matches based on group stage standings.

    Pairings (BO3):
    - QF1: 1ºA vs 4ºB
    - QF2: 2ºA vs 3ºB
    - QF3: 1ºB vs 4ºA
    - QF4: 2ºB vs 3ºA
    """
    if len(standings_a) < 4 or len(standings_b) < 4:
        raise ValueError("Both groups must have at least 4 teams in standings")

    rank_a = {s.rank: s.team_id for s in standings_a}
    rank_b = {s.rank: s.team_id for s in standings_b}

    for r in (1, 2, 3, 4):
        if r not in rank_a or r not in rank_b:
            raise ValueError(f"Missing rank {r} in group standings")

    return [
        TournamentMatch(
            id="QF1",
            phase="QUARTERS",
            round_num=1,
            group_name=None,
            team_a_id=rank_a[1],
            team_b_id=rank_b[4],
            match_format="BO3",
            played=False,
        ),
        TournamentMatch(
            id="QF2",
            phase="QUARTERS",
            round_num=1,
            group_name=None,
            team_a_id=rank_a[2],
            team_b_id=rank_b[3],
            match_format="BO3",
            played=False,
        ),
        TournamentMatch(
            id="QF3",
            phase="QUARTERS",
            round_num=1,
            group_name=None,
            team_a_id=rank_b[1],
            team_b_id=rank_a[4],
            match_format="BO3",
            played=False,
        ),
        TournamentMatch(
            id="QF4",
            phase="QUARTERS",
            round_num=1,
            group_name=None,
            team_a_id=rank_b[2],
            team_b_id=rank_a[3],
            match_format="BO3",
            played=False,
        ),
    ]


def advance_playoffs(
    current_matches: list[TournamentMatch],
    current_phase: str,
) -> tuple[str, list[TournamentMatch], int | None]:
    """Advances playoff bracket to the next phase after current matches are completed.

    QUARTERS -> SEMIS (2 BO3 matches)
    SEMIS -> FINALS (1 BO5 match)
    FINALS -> COMPLETED (0 matches, champion_id set)
    """
    valid_phases = ("QUARTERS", "SEMIS", "FINALS")
    if current_phase not in valid_phases:
        raise ValueError(f"Invalid playoff phase to advance from: {current_phase}")

    if not current_matches:
        raise ValueError("No matches provided to advance playoffs")

    for m in current_matches:
        if not m.played or m.winner_id is None:
            raise ValueError(f"Match {m.id} has not been played yet")

    by_id = {m.id: m for m in current_matches}

    if current_phase == "QUARTERS":
        if len(current_matches) < 4:
            raise ValueError("Expected 4 completed quarterfinal matches")

        w_qf1 = by_id["QF1"].winner_id if "QF1" in by_id else current_matches[0].winner_id
        w_qf2 = by_id["QF2"].winner_id if "QF2" in by_id else current_matches[1].winner_id
        w_qf3 = by_id["QF3"].winner_id if "QF3" in by_id else current_matches[2].winner_id
        w_qf4 = by_id["QF4"].winner_id if "QF4" in by_id else current_matches[3].winner_id

        assert w_qf1 is not None and w_qf2 is not None and w_qf3 is not None and w_qf4 is not None

        semis = [
            TournamentMatch(
                id="SF1",
                phase="SEMIS",
                round_num=1,
                group_name=None,
                team_a_id=w_qf1,
                team_b_id=w_qf2,
                match_format="BO3",
                played=False,
            ),
            TournamentMatch(
                id="SF2",
                phase="SEMIS",
                round_num=1,
                group_name=None,
                team_a_id=w_qf3,
                team_b_id=w_qf4,
                match_format="BO3",
                played=False,
            ),
        ]
        return ("SEMIS", semis, None)

    if current_phase == "SEMIS":
        if len(current_matches) < 2:
            raise ValueError("Expected 2 completed semifinal matches")

        w_sf1 = by_id["SF1"].winner_id if "SF1" in by_id else current_matches[0].winner_id
        w_sf2 = by_id["SF2"].winner_id if "SF2" in by_id else current_matches[1].winner_id

        assert w_sf1 is not None and w_sf2 is not None

        final_match = [
            TournamentMatch(
                id="FINAL",
                phase="FINALS",
                round_num=1,
                group_name=None,
                team_a_id=w_sf1,
                team_b_id=w_sf2,
                match_format="BO5",
                played=False,
            )
        ]
        return ("FINALS", final_match, None)

    # current_phase == "FINALS"
    champ_match = by_id["FINAL"] if "FINAL" in by_id else current_matches[0]
    return ("COMPLETED", [], champ_match.winner_id)


def to_dict(state: TournamentState) -> dict:
    """Serializes TournamentState to a standard Python dictionary."""
    return asdict(state)


def from_dict(data: dict) -> TournamentState:
    """Deserializes dictionary back into TournamentState."""
    teams = [
        TournamentTeam(
            id=t["id"],
            name=t["name"],
            is_user=t["is_user"],
            overall=float(t["overall"]),
            chemistry=float(t["chemistry"]),
            team_season_id=t.get("team_season_id"),
        )
        for t in data.get("teams", [])
    ]

    matches = [
        TournamentMatch(
            id=m["id"],
            phase=m["phase"],
            round_num=m["round_num"],
            group_name=m.get("group_name"),
            team_a_id=m["team_a_id"],
            team_b_id=m["team_b_id"],
            match_format=m["match_format"],
            played=m.get("played", False),
            winner_id=m.get("winner_id"),
            score_a=m.get("score_a", 0),
            score_b=m.get("score_b", 0),
            narrative_log=m.get("narrative_log"),
            games_narrative=m.get("games_narrative"),
            rosters=m.get("rosters"),
        )
        for m in data.get("matches", [])
    ]

    standings = {
        group_key: [
            GroupStanding(
                team_id=s["team_id"],
                team_name=s["team_name"],
                is_user=s["is_user"],
                wins=s["wins"],
                losses=s["losses"],
                game_diff=s["game_diff"],
                rank=s["rank"],
            )
            for s in standings_list
        ]
        for group_key, standings_list in data.get("standings", {}).items()
    }

    return TournamentState(
        phase=data["phase"],
        current_round=data["current_round"],
        teams=teams,
        matches=matches,
        standings=standings,
        champion_id=data.get("champion_id"),
        user_final_rank=data.get("user_final_rank"),
    )
