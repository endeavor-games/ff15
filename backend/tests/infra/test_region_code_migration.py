"""Migration 0017 — códigos de região do seed antigo -> vocabulário do ETL."""
from __future__ import annotations

from collections.abc import Iterator

import pytest
from alembic.config import Config
from sqlalchemy import text

from alembic import command
from src.shared_kernel.database import engine

pytestmark = pytest.mark.db

_CLEAN = text("TRUNCATE regions, players RESTART IDENTITY CASCADE")


@pytest.fixture
def at_0015() -> Iterator[Config]:
    cfg = Config("alembic.ini")
    with engine.begin() as conn:
        conn.execute(_CLEAN)
    command.downgrade(cfg, "0015")
    try:
        yield cfg
    finally:
        with engine.begin() as conn:
            conn.execute(_CLEAN)
        command.upgrade(cfg, "head")


def _region(conn, code: str, name: str) -> int:
    return conn.scalar(
        text("INSERT INTO regions (name, code) VALUES (:n, :c) RETURNING id"),
        {"n": name, "c": code},
    )


def _children(conn, region_id: int, league: str, team: str, handle: str) -> None:
    p = {"r": region_id, "l": league, "t": team, "h": handle}
    conn.execute(text("INSERT INTO leagues (region_id, name) VALUES (:r, :l)"), p)
    conn.execute(
        text("INSERT INTO teams (name, short_code, region_id) VALUES (:t, :t, :r)"), p
    )
    conn.execute(text("INSERT INTO players (handle, home_region_id) VALUES (:h, :r)"), p)


def test_renames_seed_codes(at_0015):
    with engine.begin() as conn:
        for code in ("LCK", "LPL", "LEC", "LTA-N", "CBLOL"):
            _region(conn, code, code)

    command.upgrade(at_0015, "head")

    with engine.connect() as conn:
        rows = conn.execute(text("SELECT code, name FROM regions ORDER BY id")).all()
    assert rows == [(c, c) for c in ("KR", "CN", "EU", "NA", "SA")]


def test_merges_duplicate_region_without_losing_rows(at_0015):
    with engine.begin() as conn:
        old = _region(conn, "LCK", "LCK")
        new = _region(conn, "KR", "Korea")
        _children(conn, old, "LCK", "T1", "SeedFaker")
        _children(conn, new, "LCK", "T1", "Faker")
        conn.execute(
            text("INSERT INTO teams (name, short_code, region_id) VALUES ('GEN', 'GEN', :r)"),
            {"r": old},
        )

    command.upgrade(at_0015, "head")

    with engine.connect() as conn:
        assert conn.execute(text("SELECT id, code FROM regions")).all() == [(new, "KR")]
        # a linha do ETL mantém nome/sigla (é por eles que o ETL a reencontra)
        assert conn.execute(
            text("SELECT region_id, name FROM leagues ORDER BY id")
        ).all() == [(new, "LCK (seed)"), (new, "LCK")]
        assert conn.execute(
            text("SELECT region_id, short_code FROM teams ORDER BY id")
        ).all() == [(new, "T1-seed"), (new, "T1"), (new, "GEN")]
        assert conn.execute(
            text("SELECT handle, home_region_id FROM players ORDER BY id")
        ).all() == [("SeedFaker", new), ("Faker", new)]
