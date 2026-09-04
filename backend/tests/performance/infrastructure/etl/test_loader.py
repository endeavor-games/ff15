from __future__ import annotations

from datetime import date

import pytest
from sqlalchemy import func, select

from src.performance.domain.etl import aggregate
from src.performance.domain.entities import (
    Champion,
    PlayerChampionPoolPro,
    PlayerSeasonProfile,
)
from src.performance.infrastructure.etl.identity import ExternalIdentityResolver
from src.performance.infrastructure.etl.oracles_elixir.config import OEConfig
from src.performance.infrastructure.etl.oracles_elixir.loader import OracleElixirLoader
from src.performance.infrastructure.etl.oracles_elixir.reader import read
from src.roster.domain.entities import League, Player, Region, Season, Team, TeamSeason
from src.shared_kernel.value_objects import DataSource, Role

pytestmark = pytest.mark.db

FIXTURE_YEARS = (2024,)


def _load_fixture(db_session, tmp_path, leagues=("LCK",)):
    from pathlib import Path

    src = Path(__file__).parents[3] / "fixtures" / "oe_sample.csv"
    data_dir = tmp_path / "oe"
    data_dir.mkdir(exist_ok=True)
    csv_path = data_dir / "2024_LoL_esports_match_data_from_OraclesElixir.csv"
    if not csv_path.exists():  # preserva edições feitas entre passadas (test 3)
        csv_path.write_bytes(src.read_bytes())
    cfg = OEConfig(data_dir=data_dir, leagues=leagues, years=FIXTURE_YEARS)
    agg = aggregate(read(cfg).rows)
    loader = OracleElixirLoader(db_session, ExternalIdentityResolver(db_session))
    report = loader.load(agg)
    db_session.flush()
    return agg, report


def _count(db_session, model) -> int:
    return db_session.scalar(select(func.count()).select_from(model))


def test_load_populates_all_tables(db_session, tmp_path):
    agg, report = _load_fixture(db_session, tmp_path)

    assert _count(db_session, Region) == 1
    assert _count(db_session, League) == 1
    assert _count(db_session, Season) == 1
    assert _count(db_session, Team) == 1
    assert _count(db_session, TeamSeason) == 1
    assert _count(db_session, Player) == 3           # Faker, Zeus, Oner
    assert _count(db_session, PlayerSeasonProfile) == 3
    assert _count(db_session, Champion) >= 4         # Azir, Gnar, Orianna, Jax, Viego
    assert _count(db_session, PlayerChampionPoolPro) >= 5

    region = db_session.scalar(select(Region))
    assert region.code == "KR"
    season = db_session.scalar(select(Season))
    assert season.year == 2024 and season.split_name == "Spring"
    assert season.patch_start == "14.01" and season.patch_end == "14.05"

    faker_ps = db_session.scalar(
        select(PlayerSeasonProfile)
        .join(Player, Player.id == PlayerSeasonProfile.player_id)
        .where(Player.handle == "Faker")
    )
    assert faker_ps.role == Role.MID
    assert faker_ps.games_played == 2
    assert faker_ps.source == DataSource.ORACLES_ELIXIR
    assert float(faker_ps.kda) == pytest.approx(4.0, abs=0.01)


def test_load_is_idempotent(db_session, tmp_path):
    _load_fixture(db_session, tmp_path)
    before = {
        m.__name__: _count(db_session, m)
        for m in (Region, League, Season, Team, TeamSeason, Player, Champion,
                  PlayerSeasonProfile, PlayerChampionPoolPro)
    }

    # segunda passada, mesmo CSV
    _load_fixture(db_session, tmp_path)
    after = {
        m.__name__: _count(db_session, m)
        for m in (Region, League, Season, Team, TeamSeason, Player, Champion,
                  PlayerSeasonProfile, PlayerChampionPoolPro)
    }
    assert before == after  # zero linha nova


def test_load_reflects_updated_metric(db_session, tmp_path):
    from pathlib import Path

    _load_fixture(db_session, tmp_path)

    # muda a visionscore da 1ª linha da Faker no CSV e re-roda
    path = tmp_path / "oe" / "2024_LoL_esports_match_data_from_OraclesElixir.csv"
    text = path.read_text().replace(
        "Azir,1,4,1,6,15,1800,280,20,45,0.25,0.30",
        "Azir,1,4,1,6,15,1800,280,20,90,0.25,0.30",
    )
    path.write_text(text)

    players_before = _count(db_session, Player)
    _load_fixture(db_session, tmp_path)

    assert _count(db_session, Player) == players_before  # sem linha nova
    faker_ps = db_session.scalar(
        select(PlayerSeasonProfile)
        .join(Player, Player.id == PlayerSeasonProfile.player_id)
        .where(Player.handle == "Faker")
    )
    # vspm subiu (visionscore 45 -> 90 no game 1)
    assert float(faker_ps.vision_score_per_min) > 1.5
