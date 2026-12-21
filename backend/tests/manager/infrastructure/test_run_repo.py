from __future__ import annotations

import pytest
from sqlalchemy import delete, select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from src.manager.domain.entities import ManagerRun, ManagerRunSlot
from src.manager.infrastructure.sqlalchemy.run_repo import SqlAlchemyRunRepo
from src.shared_kernel.database import engine
from src.shared_kernel.value_objects import Role

pytestmark = pytest.mark.db


def test_create_makes_run_and_five_slots(db_session):
    repo = SqlAlchemyRunRepo(db_session)
    run = repo.create(seed=15)
    db_session.flush()

    assert run.status == "DRAFTING"
    assert run.rerolls_remaining == 3
    assert run.seed == 15
    slots = db_session.scalars(
        select(ManagerRunSlot).where(ManagerRunSlot.run_id == run.id)
    ).all()
    assert {s.role for s in slots} == set(Role)
    assert all(s.reroll_count == 0 and s.picked_player_season_id is None for s in slots)


def test_active_drafting_finds_only_drafting(db_session):
    repo = SqlAlchemyRunRepo(db_session)
    r1 = repo.create(seed=1)
    db_session.flush()
    assert repo.active_drafting().id == r1.id

    r1.status = "ABANDONED"
    repo.save(r1)
    db_session.flush()
    assert repo.active_drafting() is None


def test_get_and_list(db_session):
    repo = SqlAlchemyRunRepo(db_session)
    a = repo.create(seed=1); db_session.flush()
    b = repo.create(seed=2); db_session.flush()

    assert repo.get(a.id).seed == 1
    assert repo.get(999999) is None
    ids = [r.id for r in repo.list_all()]
    assert a.id in ids and b.id in ids


def test_get_for_update_locks_the_run():
    """Dois re-rolls/rodadas simultâneos na mesma run precisam entrar em fila."""
    with Session(engine) as setup:
        run_id = SqlAlchemyRunRepo(setup).create(seed=1).id
        setup.commit()
    try:
        with Session(engine) as first, Session(engine) as second:
            SqlAlchemyRunRepo(first).get(run_id, for_update=True)
            with pytest.raises(OperationalError):
                second.execute(
                    select(ManagerRun.id)
                    .where(ManagerRun.id == run_id)
                    .with_for_update(nowait=True)
                )
    finally:
        with Session(engine) as cleanup:
            cleanup.execute(delete(ManagerRun).where(ManagerRun.id == run_id))
            cleanup.commit()
