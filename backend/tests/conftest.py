"""Fixtures compartilhadas — banco transacional para testes @pytest.mark.db."""
from collections.abc import Iterator

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from src.shared_kernel.database import engine


def _pg_available() -> bool:
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


PG_AVAILABLE = _pg_available()


def _is_test_database(name: str | None) -> bool:
    """O `_db_baseline` esvazia o banco: só vale para um que tenha "test" no nome."""
    return "test" in (name or "")

_SKIP_REASON = (
    "PostgreSQL indisponível. Rode: docker compose up -d db "
    "&& (cd backend && python -m alembic upgrade head)"
)

# Todas as 23 tabelas do schema. O fixture de sessão as esvazia uma vez
# (TRUNCATE ... RESTART IDENTITY CASCADE) e COMMITa antes de qualquer teste db,
# dando a cada teste um baseline vazio já commitado sobre o qual a própria
# transação do db_session faz rollback no teardown. Sem isso, a ordem
# documentada `python -m scripts.seed` -> `pytest` deixaria linhas commitadas
# que colidiriam com os ids explícitos de load().
_ALL_TABLES = (
    "manager_run_slots",
    "manager_runs",
    "manager_run_tournaments",
    "player_season_overall",
    "external_identity",
    "league_runs",
    "team_season_overall",
    "player_champion_pool_soloq", "player_champion_pool_pro",
    "player_soloq_snapshots", "player_seasons",
    "game_objectives", "game_player_timeline_snapshots", "game_player_stats",
    "games", "matches",
    "team_seasons", "seasons", "leagues", "teams",
    "players", "champions", "regions",
)


def pytest_collection_modifyitems(config, items):
    """Sem Postgres, marca TODO teste `db` como skip — inclusive os que não
    tomam o fixture `db_session` (ex.: tests/test_migrations.py, que só olha o
    engine). No-op quando o Postgres está no ar."""
    if PG_AVAILABLE:
        return
    skip = pytest.mark.skip(reason=_SKIP_REASON)
    for item in items:
        if "db" in item.keywords:
            item.add_marker(skip)


@pytest.fixture(scope="session", autouse=True)
def _db_baseline(request) -> None:
    """Uma vez por sessão, antes de qualquer teste db: migra o schema e zera as
    tabelas do seed, COMMITando.

    - Torna `python -m scripts.seed` -> `pytest` seguro: o seed commitado é
      descartado aqui, então todo teste db começa de um banco vazio.
    - Permite rodar `pytest` num Postgres recém-criado sem
      `alembic upgrade head` manual (roda `command.upgrade(..., "head")`).

    db-gated: só faz algo se o Postgres estiver no ar e a sessão coletou ao
    menos um teste `db`."""
    if not PG_AVAILABLE:
        return
    if not any("db" in item.keywords for item in request.session.items):
        return
    if not _is_test_database(engine.url.database):
        pytest.exit(
            f'O banco "{engine.url.database}" não tem "test" no nome e os testes o '
            "esvaziariam. Defina DATABASE_URL apontando para um banco de testes "
            "(ex.: postgresql://ff15:ff15@localhost:5432/ff15_test).",
            returncode=1,
        )

    from alembic.config import Config

    from alembic import command

    command.upgrade(Config("alembic.ini"), "head")
    with engine.begin() as conn:
        conn.execute(
            text(f"TRUNCATE {', '.join(_ALL_TABLES)} RESTART IDENTITY CASCADE")
        )


@pytest.fixture
def db_session() -> Iterator[Session]:
    if not PG_AVAILABLE:
        pytest.skip(_SKIP_REASON)

    connection = engine.connect()
    trans = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        trans.rollback()
        connection.close()
