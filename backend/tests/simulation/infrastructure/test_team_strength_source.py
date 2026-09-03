import datetime as dt

import pytest

from src.performance.domain.entities import PlayerSeasonProfile
from src.rating.application.rating_service import EmptyCohort, TeamSeasonNotFound
from src.rating.domain.services import IncompleteRoster
from src.roster.domain.entities import League, Player, Region, Season, Team, TeamSeason
from src.shared_kernel.value_objects import Role
from src.simulation.application.ports import TeamStrengthSource
from src.simulation.infrastructure.sqlalchemy.team_strength_source import (
    SqlAlchemyTeamStrengthSource,
)

pytestmark = pytest.mark.db

_ROLES = (Role.TOP, Role.JUNGLE, Role.MID, Role.ADC, Role.SUPPORT)
_UTC = dt.timezone.utc


def _metrics(i):
    return dict(
        kda=3.0 + i * 0.1, cs_per_min=8.0, gold_share=0.2, kill_participation=0.6,
        damage_share=0.2, vision_score_per_min=1.0, consistency_score=70.0,
    )


@pytest.fixture
def full_team(db_session):
    kr = Region(name="Korea", code="KR")
    db_session.add(kr)
    db_session.flush()
    league = League(region_id=kr.id, name="LCK", tier=1)
    db_session.add(league)
    db_session.flush()
    season = Season(league_id=league.id, year=2024, split_name="Spring",
                    patch_start="14.1", patch_end="14.8", start_date=dt.date(2024, 1, 15))
    team = Team(name="T1", short_code="T1", region_id=kr.id)
    db_session.add_all([season, team])
    db_session.flush()
    ts = TeamSeason(team_id=team.id, season_id=season.id)
    db_session.add(ts)
    db_session.flush()
    for i, role in enumerate(_ROLES):
        p = Player(handle=f"T1-{role.value}", home_region_id=kr.id)
        db_session.add(p)
        db_session.flush()
        db_session.add(PlayerSeasonProfile(
            player_id=p.id, team_season_id=ts.id, role=role, games_played=18,
            created_at=dt.datetime(2024, 1, 20, tzinfo=_UTC), **_metrics(i)))
    db_session.flush()
    return {"ts_id": ts.id, "season_id": season.id, "region_id": kr.id}


def test_satisfies_protocol(db_session):
    assert isinstance(SqlAlchemyTeamStrengthSource(db_session), TeamStrengthSource)


def test_role_overalls_five_float_roles(db_session, full_team):
    ov = SqlAlchemyTeamStrengthSource(db_session).role_overalls(full_team["ts_id"])
    assert set(ov) == set(_ROLES)
    assert all(isinstance(v, float) and 0.0 <= v <= 100.0 for v in ov.values())


def test_label_and_season_id(db_session, full_team):
    src = SqlAlchemyTeamStrengthSource(db_session)
    assert src.label(full_team["ts_id"]) == "T1"
    assert src.season_id(full_team["ts_id"]) == full_team["season_id"]


def test_unknown_team_season_raises(db_session):
    src = SqlAlchemyTeamStrengthSource(db_session)
    with pytest.raises(TeamSeasonNotFound):
        src.role_overalls(999999)
    with pytest.raises(TeamSeasonNotFound):
        src.label(999999)


def test_incomplete_roster_propagates(db_session, full_team):
    # remove o SUPPORT
    from sqlalchemy import delete
    db_session.execute(
        delete(PlayerSeasonProfile).where(PlayerSeasonProfile.role == Role.SUPPORT)
    )
    db_session.flush()
    with pytest.raises(IncompleteRoster):
        SqlAlchemyTeamStrengthSource(db_session).role_overalls(full_team["ts_id"])


def test_empty_cohort_propagates(db_session, full_team):
    # move o time do team_season pra uma região onde a liga não existe ->
    # list_for_cohort(role, season, região da liga) volta [] -> EmptyCohort
    from sqlalchemy import select, update
    other = Region(name="Europe", code="EU")
    db_session.add(other)
    db_session.flush()
    team_id = db_session.scalar(
        select(TeamSeason.team_id).where(TeamSeason.id == full_team["ts_id"])
    )
    db_session.execute(update(Team).where(Team.id == team_id).values(region_id=other.id))
    db_session.flush()
    with pytest.raises(EmptyCohort):
        SqlAlchemyTeamStrengthSource(db_session).role_overalls(full_team["ts_id"])
