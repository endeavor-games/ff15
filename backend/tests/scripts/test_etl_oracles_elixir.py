from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import func, select, text

from scripts.etl_oracles_elixir.__main__ import main
from src.performance.domain.entities import PlayerSeasonProfile
from src.roster.domain.entities import Player
from src.shared_kernel.database import SessionLocal, engine

pytestmark = pytest.mark.db

FIXTURE = Path(__file__).parents[1] / "fixtures" / "oe_sample.csv"

# RULING P3: os dois smoke tests do entrypoint precisam de um commit real (o
# rollback do db_session desfaria tudo), então a isolação vem deste fixture —
# um único TRUNCATE, em ordem segura de FK (CASCADE), rodado ANTES e DEPOIS de
# cada teste. Substitui a limpeza ad-hoc do brief (que apagava player_seasons
# antes do filho player_champion_pool_pro e violava a FK).
_ETL_TABLES = (
    "external_identity, regions, leagues, seasons, teams, team_seasons, "
    "players, champions, player_seasons, player_champion_pool_pro"
)


@pytest.fixture
def clean_etl_tables() -> Iterator[None]:
    stmt = text(f"TRUNCATE {_ETL_TABLES} RESTART IDENTITY CASCADE")
    with engine.begin() as conn:
        conn.execute(stmt)
    yield
    with engine.begin() as conn:
        conn.execute(stmt)


def _stage_csv(tmp_path: Path) -> Path:
    data_dir = tmp_path / "oe"
    data_dir.mkdir()
    (data_dir / "2024_LoL_esports_match_data_from_OraclesElixir.csv").write_bytes(
        FIXTURE.read_bytes()
    )
    return data_dir


def test_main_ingests_and_commits(clean_etl_tables, tmp_path, capsys):
    data_dir = _stage_csv(tmp_path)
    main(["--league", "LCK", "--years", "2024", "--data-dir", str(data_dir)])

    # nova Session pra confirmar que houve commit
    s = SessionLocal()
    try:
        assert s.scalar(select(func.count()).select_from(Player)) == 3
        assert s.scalar(select(func.count()).select_from(PlayerSeasonProfile)) == 3
    finally:
        s.close()

    out = capsys.readouterr().out
    assert "player_seasons" in out


def test_main_dry_run_persists_nothing(clean_etl_tables, tmp_path):
    data_dir = _stage_csv(tmp_path)
    main(
        ["--league", "LCK", "--years", "2024", "--data-dir", str(data_dir), "--dry-run"]
    )

    s = SessionLocal()
    try:
        assert s.scalar(select(func.count()).select_from(Player)) == 0
    finally:
        s.close()
