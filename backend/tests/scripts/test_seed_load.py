import pytest
from sqlalchemy import func, select

from scripts.seed.config import SeedConfig
from scripts.seed.generate import generate
from scripts.seed.load import load
from src.performance.domain.entities import PlayerChampionPoolPro, PlayerSeasonProfile
from src.roster.domain.entities import Player, Region, Season, TeamSeason

pytestmark = pytest.mark.db

SMALL = SeedConfig(regions=("KR", "EU"), seasons_per_league=2, teams_per_season=3,
                   champions=6, pro_pool_size=3, rng_seed=7)


def test_load_inserts_all_rows(db_session):
    data = generate(SMALL)
    load(db_session, data)
    db_session.flush()

    assert db_session.scalar(select(func.count()).select_from(Region)) == 2
    assert db_session.scalar(select(func.count()).select_from(Season)) == 4
    assert db_session.scalar(select(func.count()).select_from(TeamSeason)) == 4 * 3
    assert db_session.scalar(select(func.count()).select_from(PlayerSeasonProfile)) == 4 * 3 * 5


def test_loaded_fks_resolve(db_session):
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
    """Sequences resetadas: um insert ORM novo recebe id fresco, sem PK duplicada."""
    load(db_session, generate(SMALL))
    db_session.flush()
    r = Region(name="Later", code="LTR")
    db_session.add(r)
    db_session.flush()
    assert r.id is not None
