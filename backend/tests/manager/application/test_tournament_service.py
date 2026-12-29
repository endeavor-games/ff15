"""Testes unitários do TournamentService."""
from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from src.manager.application.ports import Card
from src.manager.application.tournament_service import (
    NotEnoughOpponents,
    RoundPlayResult,
    RunNotFound,
    TournamentAlreadyCompleted,
    TournamentAlreadyExists,
    TournamentNotFound,
    TournamentService,
    TournamentStartInvalidStatus,
)
from src.manager.application.tournament_simulator import TournamentSimulator
from src.manager.domain.entities import ManagerRun, ManagerRunSlot, ManagerRunTournament
from src.manager.domain.tournament import TournamentMatch
from src.shared_kernel.value_objects import MatchFormat, Role
from src.simulation.application.ports import ChemistryRosterSource, TeamStrengthSource
from src.simulation.domain.entities import GameResult, SimulatedMatch

_ROLES = (Role.TOP, Role.JUNGLE, Role.MID, Role.ADC, Role.SUPPORT)


def _make_dummy_cards() -> dict[int, Card]:
    return {
        idx: Card(
            player_season_id=idx,
            handle=f"Player_{idx}",
            role=role,
            overall=80.0,
            cohort_size=10,
            team_name="Test Team",
            season_year=2024,
            season_split="Spring",
            region_code="SA",
        )
        for idx, role in enumerate(_ROLES, start=1)
    }


def _make_mock_simulator() -> MagicMock:
    sim = MagicMock(spec=TournamentSimulator)

    def fake_simulate(match: TournamentMatch, seed: int | None = None) -> SimulatedMatch:
        match.played = True
        match.winner_id = match.team_a_id
        if match.match_format == "BO1":
            match.score_a = 1
            match.score_b = 0
            games = [GameResult(game_number=1, blue_side_is_a=True, winner_is_a=True, phase_results=[])]
        elif match.match_format == "BO3":
            match.score_a = 2
            match.score_b = 0
            games = [
                GameResult(game_number=1, blue_side_is_a=True, winner_is_a=True, phase_results=[]),
                GameResult(game_number=2, blue_side_is_a=False, winner_is_a=True, phase_results=[]),
            ]
        else:  # BO5
            match.score_a = 3
            match.score_b = 0
            games = [
                GameResult(game_number=1, blue_side_is_a=True, winner_is_a=True, phase_results=[]),
                GameResult(game_number=2, blue_side_is_a=False, winner_is_a=True, phase_results=[]),
                GameResult(game_number=3, blue_side_is_a=True, winner_is_a=True, phase_results=[]),
            ]
        match.narrative_log = ["Team A venceu com facilidade."]
        return SimulatedMatch(
            team_season_a_id=match.team_a_id,
            team_season_b_id=match.team_b_id,
            match_format=MatchFormat(match.match_format),
            seed=seed or 0,
            chemistry_modifier_a=0.0,
            chemistry_modifier_b=0.0,
            games=games,
            winner_is_a=True,
            narrative_log=match.narrative_log,
        )

    sim.simulate_match.side_effect = fake_simulate
    return sim


class FakeTournamentRepo:
    def __init__(self) -> None:
        self.tournaments: dict[int, ManagerRunTournament] = {}
        self._next_id = 1

    def get_by_run_id(self, run_id: int) -> ManagerRunTournament | None:
        return self.tournaments.get(run_id)

    def create(
        self, run_id: int, current_phase: str, current_round: int, state_data: dict
    ) -> ManagerRunTournament:
        t = ManagerRunTournament(
            id=self._next_id,
            run_id=run_id,
            current_phase=current_phase,
            current_round=current_round,
            state_data=state_data,
        )
        self._next_id += 1
        self.tournaments[run_id] = t
        return t

    def save(self, tournament: ManagerRunTournament) -> None:
        self.tournaments[tournament.run_id] = tournament

    def sample_opponent_team_seasons(self, count: int = 7, seed: int | None = None) -> list[int]:
        return [101, 102, 103, 104, 105, 106, 107][:count]

    def get_player_roster_data(self, player_season_ids: list[int]) -> list[dict]:
        return [
            {"team_id": 1, "country": "BR", "home_region_id": 1, "splits_together": 1}
            for _ in player_season_ids
        ]


class FakeRunRepo:
    def __init__(self) -> None:
        self.runs: dict[int, ManagerRun] = {}

    def get(self, run_id: int, for_update: bool = False) -> ManagerRun | None:
        return self.runs.get(run_id)

    def save(self, run: ManagerRun) -> None:
        self.runs[run.id] = run


class FakeCardPoolRepo:
    def __init__(self, cards: dict[int, Card]) -> None:
        self._cards = cards

    def pool_for_role(self, role: Role) -> list:
        return []

    def cards_by_ids(self, player_season_ids: list[int]) -> dict[int, Card]:
        return {pid: self._cards[pid] for pid in player_season_ids if pid in self._cards}


@pytest.fixture
def service_setup():
    cards = _make_dummy_cards()
    run_repo = FakeRunRepo()
    tournament_repo = FakeTournamentRepo()
    card_pool = FakeCardPoolRepo(cards)

    mock_strength = MagicMock(spec=TeamStrengthSource)
    mock_strength.role_overalls.return_value = {r: 72.0 for r in _ROLES}
    mock_strength.label.side_effect = lambda tid: f"Team_{tid}"
    mock_strength.season_id.return_value = 1

    mock_chemistry = MagicMock(spec=ChemistryRosterSource)
    mock_chemistry.roster.return_value = [
        {"team_id": 10, "country": "KR", "home_region_id": 2, "splits_together": 1}
        for _ in range(5)
    ]

    mock_sim = _make_mock_simulator()

    service = TournamentService(
        runs=run_repo,
        tournaments=tournament_repo,
        cards=card_pool,
        strength_source=mock_strength,
        chemistry_source=mock_chemistry,
        simulator_factory=lambda **kwargs: mock_sim,
    )

    # Helper to create a locked run
    slots = [
        ManagerRunSlot(role=role, picked_player_season_id=idx, reroll_count=0)
        for idx, role in enumerate(_ROLES, start=1)
    ]
    run = ManagerRun(
        id=1,
        seed=42,
        status="ROSTER_LOCKED",
        rerolls_remaining=0,
        slots=slots,
    )
    run_repo.runs[1] = run

    return {
        "service": service,
        "run_repo": run_repo,
        "tournament_repo": tournament_repo,
        "run": run,
        "mock_sim": mock_sim,
    }


def test_start_tournament_success(service_setup):
    service = service_setup["service"]
    run = service_setup["run"]

    record = service.start_tournament(run.id)

    assert record.run_id == run.id
    assert record.current_phase == "GROUPS"
    assert record.current_round == 1
    assert run.status == "TOURNAMENT_GROUPS"

    state_data = record.state_data
    assert len(state_data["teams"]) == 8
    # User team is team 0
    user_t = next(t for t in state_data["teams"] if t["id"] == 0)
    assert user_t["is_user"] is True
    assert user_t["name"] == "Seu time"
    assert user_t["overall"] == 80.0
    assert 25.0 <= user_t["chemistry"] <= 100.0

    # Opponent teams
    opponents = [t for t in state_data["teams"] if t["id"] != 0]
    assert len(opponents) == 7
    assert all(not t["is_user"] for t in opponents)
    assert all(25.0 <= t["chemistry"] <= 100.0 for t in opponents)

    # 12 group matches generated
    assert len(state_data["matches"]) == 12
    # Standings for A and B initialized with 4 teams each
    assert len(state_data["standings"]["A"]) == 4
    assert len(state_data["standings"]["B"]) == 4


@pytest.mark.parametrize("difficulty, expected", [("normal", 70.9), ("challenger", 72.0)])
def test_opponents_are_eased_only_in_normal(service_setup, difficulty, expected):
    """No Desafiante os adversários jogam mais forte que no Normal, não só o draft é mais raro."""
    service = service_setup["service"]
    run = service_setup["run"]
    run.difficulty = difficulty

    record = service.start_tournament(run.id)

    opponents = [t for t in record.state_data["teams"] if t["id"] != 0]
    assert len(opponents) == 7
    # role_overalls mockado em 72.0 parelho
    assert all(t["overall"] == pytest.approx(expected, abs=0.05) for t in opponents)

    user_t = next(t for t in record.state_data["teams"] if t["id"] == 0)
    assert user_t["overall"] == 80.0  # time do usuário nunca muda


@pytest.mark.parametrize("difficulty, expected", [("normal", 0.985), ("challenger", 1.0)])
def test_play_next_round_passes_opponent_boost_to_simulator(service_setup, difficulty, expected):
    service = service_setup["service"]
    run = service_setup["run"]
    run.difficulty = difficulty
    service.start_tournament(run.id)

    captured: dict = {}

    def _factory(**kwargs):
        captured.update(kwargs)
        return service_setup["mock_sim"]

    service._simulator_factory = _factory
    service.play_next_round(run.id)

    assert captured["opponent_boost"] == pytest.approx(expected)


def test_play_next_round_refreshes_stale_opponent_overalls(service_setup):
    """A nota gravada desempata o grupo: tem que ser a mesma força da simulação."""
    service = service_setup["service"]
    run = service_setup["run"]
    run.difficulty = "challenger"
    record = service.start_tournament(run.id)
    for t in record.state_data["teams"]:
        if t["id"] != 0:
            t["overall"] = 77.8  # gravada quando o reforço era 1.08

    result = service.play_next_round(run.id)

    overalls = {t.id: t.overall for t in result.state.teams}
    assert overalls.pop(0) == 80.0
    assert list(overalls.values()) == pytest.approx([72.0] * 7, abs=0.05)


def test_start_tournament_invalid_status(service_setup):
    service = service_setup["service"]
    run = service_setup["run"]

    run.status = "DRAFTING"
    with pytest.raises(TournamentStartInvalidStatus):
        service.start_tournament(run.id)

    run.status = "ABANDONED"
    with pytest.raises(TournamentStartInvalidStatus):
        service.start_tournament(run.id)


def test_start_tournament_run_not_found(service_setup):
    service = service_setup["service"]
    with pytest.raises(RunNotFound):
        service.start_tournament(999)


def test_start_tournament_already_exists(service_setup):
    service = service_setup["service"]
    run = service_setup["run"]

    service.start_tournament(run.id)
    with pytest.raises(TournamentAlreadyExists):
        service.start_tournament(run.id)


def test_start_tournament_not_enough_opponents(service_setup):
    service = service_setup["service"]
    run = service_setup["run"]
    tournament_repo = service_setup["tournament_repo"]

    # banco com só 3 team_seasons elegíveis em vez dos 7 exigidos
    tournament_repo.sample_opponent_team_seasons = lambda count=7, seed=None: [101, 102, 103]

    with pytest.raises(NotEnoughOpponents):
        service.start_tournament(run.id)


def test_play_next_round_groups_progression(service_setup):
    service = service_setup["service"]
    run = service_setup["run"]

    service.start_tournament(run.id)

    # Round 1
    res1 = service.play_next_round(run.id)
    assert isinstance(res1, RoundPlayResult)
    assert res1.tournament.current_round == 2
    assert res1.state.current_round == 2
    assert res1.state.phase == "GROUPS"
    assert res1.last_user_match is not None
    assert res1.last_user_match.round_num == 1
    assert res1.last_user_match.played is True
    assert run.status == "TOURNAMENT_GROUPS"
    played_r1 = [m for m in res1.state.matches if m.round_num == 1 and m.played]
    assert len(played_r1) == 4

    # Round 2
    res2 = service.play_next_round(run.id)
    assert res2.tournament.current_round == 3
    assert res2.state.current_round == 3
    assert res2.state.phase == "GROUPS"
    assert res2.last_user_match is not None
    assert res2.last_user_match.round_num == 2
    played_r2 = [m for m in res2.state.matches if m.round_num == 2 and m.played]
    assert len(played_r2) == 4

    # Round 3
    res3 = service.play_next_round(run.id)
    # After round 3 of groups, phase advances to QUARTERS and run status to TOURNAMENT_PLAYOFFS
    assert res3.state.phase == "QUARTERS"
    assert res3.tournament.current_phase == "QUARTERS"
    assert res3.state.current_round == 1
    assert run.status == "TOURNAMENT_PLAYOFFS"
    assert res3.last_user_match is not None
    assert res3.last_user_match.round_num == 3
    played_r3 = [m for m in res3.state.matches if m.phase == "GROUPS" and m.round_num == 3 and m.played]
    assert len(played_r3) == 4

    # 4 quarterfinal matches should now exist in matches
    qf_matches = [m for m in res3.state.matches if m.phase == "QUARTERS"]
    assert len(qf_matches) == 4
    assert all(not m.played for m in qf_matches)


def test_play_next_round_uses_independent_seed_per_match(service_setup):
    service = service_setup["service"]
    run = service_setup["run"]
    mock_sim = service_setup["mock_sim"]

    service.start_tournament(run.id)
    service.play_next_round(run.id, seed=12345)

    seeds_used = [call.kwargs["seed"] for call in mock_sim.simulate_match.call_args_list]
    assert len(seeds_used) == 4
    assert len(set(seeds_used)) == 4, "todas as partidas da rodada usaram o MESMO seed"


def test_play_next_round_playoffs_through_completion(service_setup):
    service = service_setup["service"]
    run = service_setup["run"]

    service.start_tournament(run.id)
    # Play the 3 group rounds
    service.play_next_round(run.id)
    service.play_next_round(run.id)
    service.play_next_round(run.id)

    # 1. Play QUARTERS
    res_qf = service.play_next_round(run.id)
    assert res_qf.state.phase == "SEMIS"
    assert res_qf.tournament.current_phase == "SEMIS"
    qf_played = [m for m in res_qf.state.matches if m.phase == "QUARTERS" and m.played]
    assert len(qf_played) == 4
    sf_matches = [m for m in res_qf.state.matches if m.phase == "SEMIS"]
    assert len(sf_matches) == 2
    assert all(not m.played for m in sf_matches)

    # 2. Play SEMIS
    res_sf = service.play_next_round(run.id)
    assert res_sf.state.phase == "FINALS"
    assert res_sf.tournament.current_phase == "FINALS"
    sf_played = [m for m in res_sf.state.matches if m.phase == "SEMIS" and m.played]
    assert len(sf_played) == 2
    final_matches = [m for m in res_sf.state.matches if m.phase == "FINALS"]
    assert len(final_matches) == 1
    assert not final_matches[0].played

    # 3. Play FINALS
    res_final = service.play_next_round(run.id)
    assert res_final.state.phase == "COMPLETED"
    assert res_final.tournament.current_phase == "COMPLETED"
    assert res_final.state.champion_id is not None
    assert run.status == "COMPLETED"
    assert res_final.state.user_final_rank is not None


def test_play_round_when_already_completed(service_setup):
    service = service_setup["service"]
    run = service_setup["run"]

    service.start_tournament(run.id)
    for _ in range(6):  # 3 groups + QF + SF + Finals
        service.play_next_round(run.id)

    with pytest.raises(TournamentAlreadyCompleted):
        service.play_next_round(run.id)


def test_get_tournament(service_setup):
    service = service_setup["service"]
    run = service_setup["run"]

    with pytest.raises(TournamentNotFound):
        service.get_tournament(run.id)

    created = service.start_tournament(run.id)
    fetched = service.get_tournament(run.id)

    assert fetched.id == created.id
    assert fetched.run_id == run.id


def test_user_roster_carries_card_names(service_setup):
    service = service_setup["service"]
    run = service_setup["run"]
    service.start_tournament(run.id)
    captured: dict = {}

    def _factory(**kwargs):
        captured.update(kwargs)
        return service_setup["mock_sim"]

    service._simulator_factory = _factory
    service.play_next_round(run.id)

    first = captured["user_roster"][0]
    assert (first["role"], first["handle"], first["team"], first["year"]) == (
        "TOP", "Player_1", "Test Team", 2024)
    assert first["team_id"] is not None
