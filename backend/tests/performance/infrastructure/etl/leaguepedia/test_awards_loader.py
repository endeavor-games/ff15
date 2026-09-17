from __future__ import annotations

import pytest
from sqlalchemy import select

from src.performance.infrastructure.etl.leaguepedia.awards_loader import (
    LeaguepediaAwardsLoader,
)
from src.roster.domain.entities import League, Player, PlayerAward, Region, Season, Team, TeamSeason

pytestmark = pytest.mark.db


def test_loader_records_award_and_is_idempotent(db_session):
    region = Region(name="Korea", code="KR")
    db_session.add(region)
    league = League(region=region, name="LCK")
    db_session.add(league)
    season = Season(league=league, year=2024, split_name="Spring", patch_start="14.1", patch_end="14.8", start_date="2024-01-01")
    db_session.add(season)
    player = Player(handle="Chovy")
    db_session.add(player)
    db_session.flush()

    loader = LeaguepediaAwardsLoader(db_session)
    inserted_1 = loader.record_player_award(player.id, season.id, "SPLIT_MVP")
    db_session.flush()
    assert inserted_1 is True

    # Idempotência: re-executar com a mesma tupla não duplica nem quebra
    inserted_2 = loader.record_player_award(player.id, season.id, "SPLIT_MVP")
    db_session.flush()
    assert inserted_2 is False

    awards = db_session.scalars(select(PlayerAward).where(PlayerAward.player_id == player.id)).all()
    assert len(awards) == 1
    assert awards[0].award.code == "SPLIT_MVP"


def test_loader_updates_team_standing(db_session):
    region = Region(name="Korea", code="KR")
    db_session.add(region)
    league = League(region=region, name="LCK")
    db_session.add(league)
    season = Season(league=league, year=2024, split_name="Spring", patch_start="14.1", patch_end="14.8", start_date="2024-01-01")
    team = Team(name="Gen.G", short_code="GEN", region=region)
    db_session.add_all([season, team])
    db_session.flush()

    team_season = TeamSeason(team_id=team.id, season_id=season.id, final_standing=None)
    db_session.add(team_season)
    db_session.flush()

    loader = LeaguepediaAwardsLoader(db_session)
    updated = loader.update_team_standing(team.id, season.id, place_number=1)
    db_session.flush()
    assert updated is True

    db_session.refresh(team_season)
    assert team_season.final_standing == 1


def test_loader_never_overwrites_an_existing_final_standing(db_session):
    """TD-25 é sobre NULL pós-OE — não licencia sobrescrever um standing real
    já gravado (pelo simulador de liga, ou por uma rodada anterior desta
    mesma ETL)."""
    region = Region(name="Korea", code="KR")
    db_session.add(region)
    league = League(region=region, name="LCK")
    db_session.add(league)
    season = Season(league=league, year=2024, split_name="Spring", patch_start="14.1", patch_end="14.8", start_date="2024-01-01")
    team = Team(name="Gen.G", short_code="GEN", region=region)
    db_session.add_all([season, team])
    db_session.flush()

    team_season = TeamSeason(team_id=team.id, season_id=season.id, final_standing=2)
    db_session.add(team_season)
    db_session.flush()

    loader = LeaguepediaAwardsLoader(db_session)
    updated = loader.update_team_standing(team.id, season.id, place_number=1)
    db_session.flush()
    assert updated is False

    db_session.refresh(team_season)
    assert team_season.final_standing == 2
