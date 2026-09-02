"""Fixtures compartilhadas — banco transacional para testes @pytest.mark.db."""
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

_SKIP_REASON = (
    "PostgreSQL indisponível. Rode: docker compose up -d db "
    "&& (cd backend && python -m alembic upgrade head)"
)


@pytest.fixture
def db_session() -> Session:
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
