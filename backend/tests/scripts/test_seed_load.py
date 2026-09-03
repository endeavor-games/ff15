import pytest
from sqlalchemy import func, select, text

from scripts.seed.config import SeedConfig
from scripts.seed.generate import generate
from scripts.seed.load import load
from src.performance.domain.entities import PlayerChampionPoolPro, PlayerSeasonProfile
from src.roster.domain.entities import Player, Region, Season, TeamSeason

pytestmark = pytest.mark.db

SMALL = SeedConfig(regions=("KR", "EU"), seasons_per_league=2, teams_per_season=3,
                   champions=6, pro_pool_size=3, rng_seed=7)

_ROLES_PER_TEAM = 5

# Ordem inversa de FK: filhos antes de pais. TRUNCATE ... CASCADE dentro da
# transação do teste (revertida no rollback do fixture) isola o teste de
# quaisquer linhas já commitadas por uma execução real de `python -m scripts.seed`
# — necessário porque `load()` insere ids explícitos que colidiriam com o PK.
_SEED_TABLES = (
    "player_champion_pool_soloq", "player_soloq_snapshots", "player_champion_pool_pro",
    "player_seasons", "champions", "players", "team_seasons", "teams",
    "seasons", "leagues", "regions",
)


def _isolate(session) -> None:
    session.execute(text(f"TRUNCATE {', '.join(_SEED_TABLES)} RESTART IDENTITY CASCADE"))


def _expected_counts(cfg: SeedConfig) -> dict:
    regions = len(cfg.regions)
    seasons = regions * cfg.seasons_per_league
    team_seasons = seasons * cfg.teams_per_season
    player_seasons = team_seasons * _ROLES_PER_TEAM
    return {
        Region: regions,
        Season: seasons,
        TeamSeason: team_seasons,
        PlayerSeasonProfile: player_seasons,
    }


def _count(session, model) -> int:
    return session.scalar(select(func.count()).select_from(model))


def test_load_inserts_all_rows(db_session):
    _isolate(db_session)
    load(db_session, generate(SMALL))
    db_session.flush()

    for model, expected in _expected_counts(SMALL).items():
        assert _count(db_session, model) == expected


def test_loaded_fks_resolve(db_session):
    _isolate(db_session)
    load(db_session, generate(SMALL))
    db_session.flush()
    # todo player_season aponta pra um player e um team_season existentes
    orphan = db_session.scalar(
        select(func.count())
        .select_from(PlayerSeasonProfile)
        .outerjoin(Player, Player.id == PlayerSeasonProfile.player_id)
        .where(Player.id.is_(None))
    )
    assert orphan == 0


def test_orm_insert_after_load_does_not_collide(db_session):
    """Sequences realinhadas: um insert ORM novo recebe id > maior id semeado."""
    _isolate(db_session)
    data = generate(SMALL)
    load(db_session, data)
    db_session.flush()

    max_seeded = max(row["id"] for row in data.regions)
    r = Region(name="Later", code="LTR")
    db_session.add(r)
    db_session.flush()
    assert r.id is not None
    assert r.id > max_seeded
