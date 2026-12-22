from __future__ import annotations

from collections.abc import Iterator

import pytest
from sqlalchemy import select, text

import scripts.etl_leaguepedia_bio.__main__ as cli
from scripts.seed.generate import generate
from scripts.seed.load import load
from src.roster.domain.entities import Player, Region
from src.shared_kernel.database import SessionLocal, engine
from src.shared_kernel.identity import ExternalIdentity
from src.shared_kernel.value_objects import DataSource

pytestmark = pytest.mark.db

# A CLI abre a própria Session e COMMITa — o rollback do db_session não
# alcança. Mesmo padrão de test_etl_riot_soloq: TRUNCATE real antes/depois.
_TOUCHED = "external_identity, players, regions, champions"


@pytest.fixture
def clean_tables() -> Iterator[None]:
    stmt = text(f"TRUNCATE {_TOUCHED} RESTART IDENTITY CASCADE")
    with engine.begin() as conn:
        conn.execute(stmt)
    yield
    with engine.begin() as conn:
        conn.execute(stmt)


class _FakeCargoClient:
    def __init__(self, *a, **k) -> None:
        pass

    def close(self) -> None:
        pass

    def query(self, tables, fields, *, where=None, order_by=None):
        if tables == "PlayerRedirects":
            return [{"AllName": "Faker", "OverviewPage": "Faker"}]
        return [{
            "OverviewPage": "Faker", "Name": "Lee Sang-hyeok",
            "Country": "South Korea", "Birthdate": "1996-05-07",
        }]


def test_main_all_backfills_bio(clean_tables, monkeypatch, capsys):
    seed = SessionLocal()
    try:
        seed.add(Region(name="Korea", code="KR"))
        p = Player(handle="Faker", real_name=None, country=None, home_region_id=None,
                   birth_year=None, primary_role=None, debut_year=None)
        seed.add(p)
        seed.commit()
        pid = p.id
    finally:
        seed.close()

    monkeypatch.setattr(cli, "CargoClient", _FakeCargoClient)

    cli.main(["--all"])

    out = capsys.readouterr().out
    assert "matched: 1/1" in out

    check = SessionLocal()
    try:
        p = check.get(Player, pid)
        assert p.country == "South Korea"
        assert p.birth_year == 1996
        assert p.real_name == "Lee Sang-hyeok"
        assert p.home_region_id is not None
    finally:
        check.close()


def test_main_reports_unmatched_and_exits_zero(clean_tables, monkeypatch, capsys):
    seed = SessionLocal()
    try:
        p = Player(handle="NobodyKnows", real_name=None, country=None, home_region_id=None,
                   birth_year=None, primary_role=None, debut_year=None)
        seed.add(p)
        seed.commit()
    finally:
        seed.close()

    class _EmptyClient(_FakeCargoClient):
        def query(self, tables, fields, *, where=None, order_by=None):
            return []

    monkeypatch.setattr(cli, "CargoClient", _EmptyClient)

    cli.main(["--all"])  # não levanta

    out = capsys.readouterr().out
    assert "matched: 0/1" in out
    assert "unmatched: 1" in out


def test_main_runs_on_seeded_database(clean_tables, monkeypatch, capsys):
    """O seed só cria 5 regiões: KR resolve; AP (Japan) não existe e vira
    `sem região` em vez de derrubar o sync."""
    with SessionLocal() as s:
        load(s, generate())
        s.commit()

    class _Client(_FakeCargoClient):
        def query(self, tables, fields, *, where=None, order_by=None):
            if tables == "PlayerRedirects":
                return [{"AllName": h, "OverviewPage": h} for h in ("Faker", "Chovy")]
            return [
                {"OverviewPage": "Faker", "Country": "South Korea"},
                {"OverviewPage": "Chovy", "Country": "Japan"},
            ]

    monkeypatch.setattr(cli, "CargoClient", _Client)

    cli.main(["--handle", "Faker", "--handle", "Chovy"])

    out = capsys.readouterr().out
    assert "matched: 2/2" in out
    assert "sem região (completar COUNTRY_TO_REGION): 1" in out
    with SessionLocal() as s:
        home = dict(s.execute(
            select(Player.handle, Region.code)
            .outerjoin(Region, Region.id == Player.home_region_id)
            .where(Player.handle.in_(["Faker", "Chovy"]))
        ).all())
    assert home == {"Faker": "KR", "Chovy": None}


def test_main_uses_saved_page_and_asks_redirects_only_for_the_rest(clean_tables, monkeypatch, capsys):
    with SessionLocal() as s:
        envy, other = Player(handle="Envy"), Player(handle="Faker")
        s.add_all([envy, other])
        s.flush()
        s.add(ExternalIdentity(
            source=DataSource.LEAGUEPEDIA, external_id="Envy (Bruno Farias)",
            entity_type="player", entity_id=envy.id,
        ))
        s.commit()

    wheres: dict[str, str] = {}

    class _Client(_FakeCargoClient):
        def query(self, tables, fields, *, where=None, order_by=None):
            wheres[tables] = where
            if tables == "PlayerRedirects":
                return [{"AllName": "Faker", "OverviewPage": "Faker"}]
            return [{"OverviewPage": p} for p in ("Faker", "Envy (Bruno Farias)")]

    monkeypatch.setattr(cli, "CargoClient", _Client)

    cli.main(["--all"])

    assert "matched: 2/2" in capsys.readouterr().out
    assert wheres["PlayerRedirects"] == 'PlayerRedirects.AllName IN ("Faker")'
