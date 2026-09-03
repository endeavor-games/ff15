"""Dependencies compartilhadas da API."""
from collections.abc import Iterator

from sqlalchemy.orm import Session

from src.shared_kernel.database import SessionLocal


def get_session() -> Iterator[Session]:
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
