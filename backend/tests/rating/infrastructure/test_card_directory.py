from __future__ import annotations

import pytest
from sqlalchemy import func, select

from scripts.seed.config import SeedConfig
from scripts.seed.generate import generate
from scripts.seed.load import load
from src.performance.domain.entities import PlayerSeasonProfile
from src.rating.infrastructure.sqlalchemy.card_directory import SqlAlchemyCardDirectory
from src.roster.domain.entities import Season, Team, TeamSeason

pytestmark = pytest.mark.db

SMALL = SeedConfig(regions=("KR", "EU"), seasons_per_league=2, teams_per_season=3,
                   champions=6, pro_pool_size=3, rng_seed=7)


def test_resolve_returns_role_season_region(db_session):
    load(db_session, generate(SMALL))
    db_session.flush()
    ps = db_session.scalars(select(PlayerSeasonProfile).order_by(PlayerSeasonProfile.id)).first()
    ts = db_session.get(TeamSeason, ps.team_season_id)
    team = db_session.get(Team, ts.team_id)

    ref = SqlAlchemyCardDirectory(db_session).resolve(ps.id)
    assert ref is not None
    assert ref.role == ps.role
    assert ref.season_id == ts.season_id
    assert ref.region_id == team.region_id


def test_resolve_unknown_returns_none(db_session):
    assert SqlAlchemyCardDirectory(db_session).resolve(999_999) is None


def test_card_refs_all_and_filtered(db_session):
    load(db_session, generate(SMALL))
    db_session.flush()
    total = db_session.scalar(select(func.count()).select_from(PlayerSeasonProfile))
    directory = SqlAlchemyCardDirectory(db_session)

    all_refs = directory.card_refs(None)
    assert len(all_refs) == total
    assert all(isinstance(pid, int) for pid, _ in all_refs)

    season_id = db_session.scalar(select(Season.id).order_by(Season.id))
    season_count = db_session.scalar(
        select(func.count()).select_from(PlayerSeasonProfile)
        .join(TeamSeason, TeamSeason.id == PlayerSeasonProfile.team_season_id)
        .where(TeamSeason.season_id == season_id)
    )
    filtered = directory.card_refs(season_id)
    assert len(filtered) == season_count
    assert all(ref.season_id == season_id for _, ref in filtered)


def test_source_watermark_matches_max_created_at(db_session):
    load(db_session, generate(SMALL))
    db_session.flush()
    season_id = db_session.scalar(select(Season.id).order_by(Season.id))
    expected = db_session.scalar(
        select(func.max(PlayerSeasonProfile.created_at))
        .join(TeamSeason, TeamSeason.id == PlayerSeasonProfile.team_season_id)
        .where(TeamSeason.season_id == season_id)
    )
    assert SqlAlchemyCardDirectory(db_session).source_watermark(season_id) == expected


def test_resolve_and_card_refs_include_region_code(db_session):
    load(db_session, generate(SMALL))
    db_session.flush()
    directory = SqlAlchemyCardDirectory(db_session)
    ps = db_session.scalars(select(PlayerSeasonProfile).order_by(PlayerSeasonProfile.id)).first()
    ref = directory.resolve(ps.id)
    assert ref is not None
    assert ref.region_code in ("KR", "EU")

    refs = directory.card_refs(None)
    assert all(r.region_code in ("KR", "EU") for _, r in refs)


def test_accolades_for_cards_resolves_awards_and_standings(db_session):
    from src.rating.domain.value_objects import AccoladeType
    from src.roster.domain.entities import Award, PlayerAward

    load(db_session, generate(SMALL))
    db_session.flush()
    directory = SqlAlchemyCardDirectory(db_session)

    ps = db_session.scalars(select(PlayerSeasonProfile).order_by(PlayerSeasonProfile.id)).first()
    ts = db_session.get(TeamSeason, ps.team_season_id)
    ts.final_standing = 1  # Campeão
    db_session.flush()

    award = db_session.scalars(select(Award).where(Award.code == "SPLIT_MVP")).first()
    if not award:
        award = Award(code="SPLIT_MVP", name="Split MVP")
        db_session.add(award)
        db_session.flush()

    db_session.add(PlayerAward(player_id=ps.player_id, season_id=ts.season_id, award_id=award.id))
    db_session.flush()

    accolades_map = directory.accolades_for_cards([ps.id])
    assert ps.id in accolades_map
    accs = accolades_map[ps.id]
    assert AccoladeType.CHAMPION in accs
    assert AccoladeType.SPLIT_MVP in accs

