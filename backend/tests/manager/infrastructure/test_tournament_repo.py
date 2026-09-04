from __future__ import annotations

import pytest
from sqlalchemy import select

from src.manager.domain.entities import ManagerRun, ManagerRunTournament
from src.manager.infrastructure.sqlalchemy.run_repo import SqlAlchemyRunRepo
from src.manager.infrastructure.sqlalchemy.tournament_repo import SqlAlchemyTournamentRepo

pytestmark = pytest.mark.db


def test_tournament_repo_create_and_get(db_session):
    run_repo = SqlAlchemyRunRepo(db_session)
    run = run_repo.create(seed=42)
    db_session.flush()

    tourney_repo = SqlAlchemyTournamentRepo(db_session)
    assert tourney_repo.get_by_run_id(run.id) is None

    created = tourney_repo.create(
        run_id=run.id,
        current_phase="GROUPS",
        current_round=1,
        state_data={"teams": [], "matches": []},
    )
    db_session.flush()

    assert created.id is not None
    assert created.run_id == run.id
    assert created.current_phase == "GROUPS"
    assert created.current_round == 1

    fetched = tourney_repo.get_by_run_id(run.id)
    assert fetched is not None
    assert fetched.id == created.id
    assert fetched.state_data == {"teams": [], "matches": []}


def test_tournament_repo_save_update(db_session):
    run_repo = SqlAlchemyRunRepo(db_session)
    run = run_repo.create(seed=42)
    db_session.flush()

    tourney_repo = SqlAlchemyTournamentRepo(db_session)
    tourney = tourney_repo.create(
        run_id=run.id,
        current_phase="GROUPS",
        current_round=1,
        state_data={"phase": "GROUPS"},
    )
    db_session.flush()

    tourney.current_phase = "QUARTERS"
    tourney.current_round = 1
    tourney.state_data = {"phase": "QUARTERS"}
    tourney_repo.save(tourney)
    db_session.flush()

    reloaded = tourney_repo.get_by_run_id(run.id)
    assert reloaded.current_phase == "QUARTERS"
    assert reloaded.state_data == {"phase": "QUARTERS"}


def test_tournament_repo_sample_opponent_fallback(db_session):
    tourney_repo = SqlAlchemyTournamentRepo(db_session)
    # If no team_seasons exist in db_session, fallback returns synthetic IDs
    opponents = tourney_repo.sample_opponent_team_seasons(count=7, seed=42)
    assert len(opponents) == 7


def test_tournament_repo_get_player_roster_data_empty_or_missing(db_session):
    tourney_repo = SqlAlchemyTournamentRepo(db_session)
    assert tourney_repo.get_player_roster_data([]) == []

    # Non-existent player_season_id returns fallback roster dict
    roster = tourney_repo.get_player_roster_data([999999])
    assert len(roster) == 1
    assert roster[0]["team_id"] == 0
    assert roster[0]["country"] == "BR"
