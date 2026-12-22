from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy import delete, func, select

from src.performance.domain.entities import (
    Champion,
    PlayerChampionPoolPro,
    PlayerSeasonProfile,
)
from src.performance.domain.etl import aggregate
from src.performance.infrastructure.etl.identity import ExternalIdentityResolver
from src.performance.infrastructure.etl.oracles_elixir.config import OEConfig
from src.performance.infrastructure.etl.oracles_elixir.loader import OracleElixirLoader
from src.performance.infrastructure.etl.oracles_elixir.reader import read
from src.roster.domain.entities import League, Player, Region, Season, Team, TeamSeason
from src.shared_kernel.identity import ExternalIdentity
from src.shared_kernel.value_objects import DataSource, Role

_ALL_MODELS = (
    Region, League, Season, Team, TeamSeason, Player, Champion,
    PlayerSeasonProfile, PlayerChampionPoolPro,
)

pytestmark = pytest.mark.db

FIXTURE_YEARS = (2024,)


def _load_fixture(db_session, tmp_path, leagues=("LCK",)):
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


def test_load_adopts_entities_when_external_identity_lost(db_session, tmp_path):
    # simula `alembic downgrade 0004 && upgrade head`: external_identity some,
    # mas players/teams/champions continuam. O 2º load tem que readotá-los por
    # chave natural, não crashar num IntegrityError nem duplicar.
    _load_fixture(db_session, tmp_path)
    before = {m.__name__: _count(db_session, m) for m in _ALL_MODELS}

    db_session.execute(delete(ExternalIdentity))
    db_session.flush()

    _load_fixture(db_session, tmp_path)
    after = {m.__name__: _count(db_session, m) for m in _ALL_MODELS}

    assert before == after
    # e o mapeamento se auto-curou
    assert _count(db_session, ExternalIdentity) == 9


def test_load_reflects_updated_metric(db_session, tmp_path):
    _load_fixture(db_session, tmp_path)

    # muda a visionscore da 1ª linha da Faker no CSV e re-roda
    path = tmp_path / "oe" / "2024_LoL_esports_match_data_from_OraclesElixir.csv"
    text = path.read_text().replace(
        "Azir,1,4,1,6,15,1800,280,20,45,0.25,0.30",
        "Azir,1,4,1,6,15,1800,280,20,90,0.25,0.30",
    )
    path.write_text(text)

    before = {
        m.__name__: _count(db_session, m)
        for m in (Player, Team, Champion, PlayerSeasonProfile, PlayerChampionPoolPro)
    }
    _load_fixture(db_session, tmp_path)

    after = {
        m.__name__: _count(db_session, m)
        for m in (Player, Team, Champion, PlayerSeasonProfile, PlayerChampionPoolPro)
    }
    assert before == after  # métrica reescrita in-place, 0 linha nova
    faker_ps = db_session.scalar(
        select(PlayerSeasonProfile)
        .join(Player, Player.id == PlayerSeasonProfile.player_id)
        .where(Player.handle == "Faker")
    )
    # vspm subiu (visionscore 45 -> 90 no game 1)
    assert float(faker_ps.vision_score_per_min) > 1.5


def test_lck_team_from_etl_gets_lck_factor_and_ceiling(db_session, tmp_path):
    from src.rating.domain.calculator_v2 import OverallCalculatorV2
    from src.rating.domain.services import GLOBAL_BASELINE
    from src.rating.domain.value_objects import AccoladeType
    from src.rating.infrastructure.sqlalchemy.team_season_directory import (
        SqlAlchemyTeamSeasonDirectory,
    )

    _load_fixture(db_session, tmp_path)
    ts_id = db_session.scalar(select(TeamSeason.id))
    ref = SqlAlchemyTeamSeasonDirectory(db_session).resolve(ts_id)

    dominant = {m: mean + 5 * std for m, (mean, std) in GLOBAL_BASELINE.items()}
    res = OverallCalculatorV2().compute(
        Role.MID, dominant, {}, region_code=ref.region_code,
        accolades=[AccoladeType.SPLIT_MVP],
    )

    assert res.league_factor == 1.05
    assert res.overall == 99.0


def test_rerun_keeps_the_player_season_id(db_session, tmp_path):
    """Run do Manager e cache de overall apontam para o id da temporada: a 2ª passada não pode trocá-lo."""
    _load_fixture(db_session, tmp_path)
    ids = set(db_session.scalars(select(PlayerSeasonProfile.id)))

    _load_fixture(db_session, tmp_path)
    assert set(db_session.scalars(select(PlayerSeasonProfile.id))) == ids
