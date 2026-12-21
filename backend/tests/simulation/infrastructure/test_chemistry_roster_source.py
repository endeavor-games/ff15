import datetime as dt

import pytest

from src.performance.domain.entities import PlayerSeasonProfile
from src.roster.domain.entities import League, Player, Region, Season, Team, TeamSeason
from src.shared_kernel.value_objects import Role
from src.simulation.application.ports import ChemistryRosterSource
from src.simulation.infrastructure.sqlalchemy.chemistry_roster_source import (
    SqlAlchemyChemistryRosterSource,
)

pytestmark = pytest.mark.db

_ROLES = (Role.TOP, Role.JUNGLE, Role.MID, Role.ADC, Role.SUPPORT)


def _m():
    return dict(kda=3.0, cs_per_min=8.0, gold_share=0.2, kill_participation=0.6,
               damage_share=0.2, vision_score_per_min=1.0, consistency_score=70.0)


@pytest.fixture
def league_ctx(db_session):
    kr = Region(name="Korea", code="KR")
    db_session.add(kr)
    db_session.flush()
    league = League(region_id=kr.id, name="LCK", tier=1)
    db_session.add(league)
    db_session.flush()
    team = Team(name="T1", short_code="T1", region_id=kr.id)
    db_session.add(team)
    db_session.flush()
    return {"league": league, "team": team, "region": kr, "db": db_session}


def _season(ctx, year):
    s = Season(league_id=ctx["league"].id, year=year, split_name="Spring",
               patch_start=f"{year - 2010}.1", patch_end=f"{year - 2010}.8",
               start_date=dt.date(year, 1, 15))
    ctx["db"].add(s)
    ctx["db"].flush()
    ts = TeamSeason(team_id=ctx["team"].id, season_id=s.id)
    ctx["db"].add(ts)
    ctx["db"].flush()
    return s, ts


def _fill_roster(ctx, ts, players_by_role):
    for role in _ROLES:
        ctx["db"].add(PlayerSeasonProfile(
            player_id=players_by_role[role].id, team_season_id=ts.id, role=role,
            games_played=18, **_m()))
    ctx["db"].flush()


def test_roster_returns_five_dicts_with_four_keys(league_ctx):
    ctx = league_ctx
    _, ts = _season(ctx, 2024)
    players = {}
    for role in _ROLES:
        p = Player(handle=f"p-{role.value}", country="KR", home_region_id=ctx["region"].id)
        ctx["db"].add(p)
        ctx["db"].flush()
        players[role] = p
    _fill_roster(ctx, ts, players)

    roster = SqlAlchemyChemistryRosterSource(ctx["db"]).roster(ts.id)
    assert len(roster) == 5
    assert all(
        set(d) == {"team_id", "country", "home_region_id", "splits_together", "role", "handle", "team", "year"}
        for d in roster
    )
    assert [d["role"] for d in roster] == ["TOP", "JUNGLE", "MID", "ADC", "SUPPORT"]
    assert [d["handle"] for d in roster] == [f"p-{r.value}" for r in _ROLES]
    assert all(d["team"] == "T1" and d["year"] == 2024 for d in roster)
    assert isinstance(SqlAlchemyChemistryRosterSource(ctx["db"]), ChemistryRosterSource)


def test_splits_together_new_player_is_zero(league_ctx):
    ctx = league_ctx
    _, ts = _season(ctx, 2024)
    players = {r: Player(handle=f"n-{r.value}", country="KR", home_region_id=ctx["region"].id) for r in _ROLES}
    ctx["db"].add_all(list(players.values()))
    ctx["db"].flush()
    _fill_roster(ctx, ts, players)
    roster = SqlAlchemyChemistryRosterSource(ctx["db"]).roster(ts.id)
    assert all(d["splits_together"] == 0 for d in roster)


def test_splits_together_counts_contiguous_prior_seasons(league_ctx):
    ctx = league_ctx
    # MID fica 4 seasons seguidas (2021..2024); as outras roles são novas a cada ano
    mid = Player(handle="faker", country="KR", home_region_id=ctx["region"].id)
    ctx["db"].add(mid)
    ctx["db"].flush()
    ts_by_year = {}
    for year in (2021, 2022, 2023, 2024):
        _, ts = _season(ctx, year)
        ts_by_year[year] = ts
        others = {r: Player(handle=f"{r.value}-{year}", country="KR", home_region_id=ctx["region"].id)
                  for r in _ROLES if r != Role.MID}
        ctx["db"].add_all(list(others.values()))
        ctx["db"].flush()
        for role in _ROLES:
            player = mid if role == Role.MID else others[role]
            ctx["db"].add(PlayerSeasonProfile(
                player_id=player.id, team_season_id=ts.id, role=role, games_played=18, **_m()))
        ctx["db"].flush()

    roster_2024 = SqlAlchemyChemistryRosterSource(ctx["db"]).roster(ts_by_year[2024].id)
    mid_splits = [d["splits_together"] for d in roster_2024]
    # o MID tem 3 anteriores contíguas -> cap 3; os outros -> 0
    assert 3 in mid_splits
    assert mid_splits.count(0) == 4

    roster_2023 = SqlAlchemyChemistryRosterSource(ctx["db"]).roster(ts_by_year[2023].id)
    assert 2 in [d["splits_together"] for d in roster_2023]  # 2021,2022 anteriores


def test_splits_together_gap_breaks_the_run(league_ctx):
    ctx = league_ctx
    top = Player(handle="zeus", country="KR", home_region_id=ctx["region"].id)
    ctx["db"].add(top)
    ctx["db"].flush()
    ts_by_year = {}
    # jogador em 2021 e 2023-2024, FORA em 2022
    for year in (2021, 2022, 2023, 2024):
        _, ts = _season(ctx, year)
        ts_by_year[year] = ts
        fill = {r: Player(handle=f"{r.value}-{year}", country="KR", home_region_id=ctx["region"].id) for r in _ROLES}
        ctx["db"].add_all(list(fill.values()))
        ctx["db"].flush()
        for role in _ROLES:
            if role == Role.TOP and year != 2022:
                player = top
            else:
                player = fill[role]
            ctx["db"].add(PlayerSeasonProfile(
                player_id=player.id, team_season_id=ts.id, role=role, games_played=18, **_m()))
        ctx["db"].flush()

    roster_2024 = SqlAlchemyChemistryRosterSource(ctx["db"]).roster(ts_by_year[2024].id)
    # 2024 (atual) + 2023 contíguo -> run 2 -> splits 1; 2022 quebra a sequência
    assert sorted(d["splits_together"] for d in roster_2024) == [0, 0, 0, 0, 1]
