import datetime as dt

import pytest

from src.performance.application.ports import PlayerSeasonRepository
from src.performance.domain.entities import PlayerSeasonProfile
from src.performance.infrastructure.sqlalchemy.player_season_repository import (
    SqlAlchemyPlayerSeasonRepository,
)
from src.roster.domain.entities import League, Player, Region, Season, Team, TeamSeason
from src.shared_kernel.value_objects import Role

pytestmark = pytest.mark.db


def _metrics(**over):
    base = dict(
        kda=3.0, cs_per_min=8.0, gold_share=0.2, kill_participation=0.6,
        damage_share=0.2, vision_score_per_min=1.0, consistency_score=70.0,
    )
    base.update(over)
    return base


@pytest.fixture
def two_regions(db_session):
    """KR e EU, com dados que forçam os 3 filtros de ``list_for_cohort``.

    - KR: 2 seasons. Na 1a season, 2 times (cada um com 1 MID + 1 TOP) ->
      a cohort MID da 1a season deve ter 2 linhas, nunca 4 (role) e nunca
      incluir o time da 2a season (season_id).
    - EU: 1 season, 1 time (1 MID + 1 TOP) -> mesma role/season que KR mas
      região diferente não deve vazar (region_id).
    """
    out = {}

    def build_region(code, split_team_counts):
        region = Region(name=code, code=code)
        db_session.add(region)
        db_session.flush()
        league = League(region_id=region.id, name=f"{code}L", tier=1)
        db_session.add(league)
        db_session.flush()
        seasons = []
        for si, (split, n_teams) in enumerate(split_team_counts):
            season = Season(
                league_id=league.id, year=2024, split_name=split,
                patch_start="14.1", patch_end="14.8",
                start_date=dt.date(2024, 1, 15),
            )
            db_session.add(season)
            db_session.flush()
            team_season_ids = []
            for ti in range(n_teams):
                team = Team(
                    name=f"{code}T{si}{ti}",
                    short_code=f"{code}{si}{ti}",
                    region_id=region.id,
                )
                db_session.add(team)
                db_session.flush()
                ts = TeamSeason(team_id=team.id, season_id=season.id)
                db_session.add(ts)
                db_session.flush()
                for role in (Role.MID, Role.TOP):
                    p = Player(
                        handle=f"{code}_{si}_{ti}_{role.value}",
                        home_region_id=region.id,
                    )
                    db_session.add(p)
                    db_session.flush()
                    db_session.add(PlayerSeasonProfile(
                        player_id=p.id, team_season_id=ts.id, role=role,
                        games_played=18, **_metrics(),
                    ))
                team_season_ids.append(ts.id)
            seasons.append(
                {"season_id": season.id, "team_season_ids": team_season_ids}
            )
        db_session.flush()
        return {"region_id": region.id, "seasons": seasons}

    out["KR"] = build_region("KR", [("Spring", 2), ("Summer", 1)])
    out["EU"] = build_region("EU", [("Spring", 1)])
    return out


def test_satisfies_protocol(db_session):
    assert isinstance(
        SqlAlchemyPlayerSeasonRepository(db_session), PlayerSeasonRepository
    )


def test_list_for_cohort_filters_by_role_season_region(db_session, two_regions):
    repo = SqlAlchemyPlayerSeasonRepository(db_session)
    kr = two_regions["KR"]
    eu = two_regions["EU"]
    kr_spring = kr["seasons"][0]["season_id"]
    kr_summer = kr["seasons"][1]["season_id"]
    kr_spring_ts = set(kr["seasons"][0]["team_season_ids"])
    kr_summer_ts = set(kr["seasons"][1]["team_season_ids"])

    cohort = repo.list_for_cohort(Role.MID, kr_spring, kr["region_id"])
    # 2 times KR na Spring; role filtra os TOP (senão seriam 4)
    assert len(cohort) == 2
    assert all(ps.role == Role.MID for ps in cohort)
    assert all(ps.team_season_id in kr_spring_ts for ps in cohort)

    # filtro de season_id: a Summer (mesma região) não vaza para a Spring
    summer = repo.list_for_cohort(Role.MID, kr_summer, kr["region_id"])
    assert len(summer) == 1
    assert summer[0].team_season_id in kr_summer_ts

    # filtro de region_id: season da KR + região EU => vazio
    assert repo.list_for_cohort(Role.MID, kr_spring, eu["region_id"]) == []

    # a cohort real da EU não traz nada da KR
    eu_cohort = repo.list_for_cohort(
        Role.TOP, eu["seasons"][0]["season_id"], eu["region_id"]
    )
    assert len(eu_cohort) == 1
    assert eu_cohort[0].role == Role.TOP
    assert eu_cohort[0].team_season_id in set(eu["seasons"][0]["team_season_ids"])


def test_list_for_team_season(db_session, two_regions):
    repo = SqlAlchemyPlayerSeasonRepository(db_session)
    eu_ts = two_regions["EU"]["seasons"][0]["team_season_ids"][0]
    kr_ts = two_regions["KR"]["seasons"][0]["team_season_ids"][0]

    rows = repo.list_for_team_season(eu_ts)
    assert {r.role for r in rows} == {Role.MID, Role.TOP}
    assert all(r.team_season_id == eu_ts for r in rows)

    # não vaza outro team_season
    other = repo.list_for_team_season(kr_ts)
    assert all(r.team_season_id == kr_ts for r in other)
    assert {r.id for r in rows}.isdisjoint({r.id for r in other})
