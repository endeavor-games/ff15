from __future__ import annotations

from collections.abc import Iterator

import pytest
from sqlalchemy import select, text

import scripts.etl_riot_soloq.__main__ as cli
from src.performance.domain.entities import SoloQSnapshot
from src.performance.infrastructure.etl.riot.identity import RiotIdentity
from src.roster.domain.entities import Player
from src.shared_kernel.config import Settings
from src.shared_kernel.database import SessionLocal, engine

pytestmark = pytest.mark.db

# A CLI abre a própria Session (via SessionLocal()) e COMMITa de verdade — o
# rollback do fixture db_session não alcança essa conexão. Mesmo padrão de
# test_etl_oracles_elixir: TRUNCATE real (ordem segura de FK, CASCADE) antes e
# depois de cada teste, e o Player-semente é persistido por uma Session própria.
_TOUCHED_TABLES = (
    "external_identity, player_champion_pool_soloq, player_soloq_snapshots, "
    "champions, players"
)


@pytest.fixture
def clean_soloq_tables() -> Iterator[None]:
    stmt = text(f"TRUNCATE {_TOUCHED_TABLES} RESTART IDENTITY CASCADE")
    with engine.begin() as conn:
        conn.execute(stmt)
    yield
    with engine.begin() as conn:
        conn.execute(stmt)


class _FakeClient:
    def __init__(self, api_key: str) -> None:
        pass

    def close(self) -> None:
        pass

    def get_puuid(self, riot_id: str, platform: str) -> str | None:
        return "puuid-cli-test"

    def get_league_entries(self, puuid: str, platform: str) -> list[dict]:
        return [{"queueType": "RANKED_SOLO_5x5", "tier": "GOLD", "rank": "III", "leaguePoints": 15}]

    def get_champion_mastery(self, puuid: str, platform: str) -> list[dict]:
        return [{"championId": 103, "championPoints": 1000}]


def test_main_all_syncs_every_fixture_player(clean_soloq_tables, monkeypatch, capsys):
    seed = SessionLocal()
    try:
        player = Player(handle="cli-p1", real_name=None, country=None, home_region_id=None,
                        birth_year=None, primary_role=None, debut_year=None)
        seed.add(player)
        seed.commit()  # a CLI abre sua própria Session; precisa estar commitado
        player_id = player.id
    finally:
        seed.close()

    monkeypatch.setattr(
        "src.performance.infrastructure.etl.riot.fixture_identity._FIXTURE",
        {player_id: RiotIdentity("Faker#KR1", "kr")},
    )
    monkeypatch.setattr(cli, "get_settings", lambda: Settings(riot_api_key="fake-key"))
    monkeypatch.setattr(cli, "ensure_champion_map", lambda *a, **k: {103: "Ahri"})
    monkeypatch.setattr(cli, "RiotApiClient", _FakeClient)

    cli.main(["--all"])

    out = capsys.readouterr().out
    assert "SYNCED" in out
    assert "sincronizados: 1/1" in out

    check = SessionLocal()
    try:
        assert check.scalar(
            select(SoloQSnapshot).where(SoloQSnapshot.player_id == player_id)
        ) is not None
    finally:
        check.close()


def test_main_raises_when_riot_api_key_missing(monkeypatch):
    monkeypatch.setattr(cli, "get_settings", lambda: Settings(riot_api_key=None))
    with pytest.raises(SystemExit, match="RIOT_API_KEY"):
        cli.main(["--all"])
