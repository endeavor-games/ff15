from __future__ import annotations

import pytest
from sqlalchemy import func, select

from scripts.etl_leaguepedia_stats.__main__ import TooManyDropped, _parse_args, run
from src.performance.domain.entities import PlayerSeasonProfile
from src.roster.domain.entities import Season
from tests.performance.infrastructure.etl.leaguepedia.test_stats import _FakeCargo, _games


def _count(session):
    return session.scalar(select(func.count()).select_from(PlayerSeasonProfile))


@pytest.mark.db
def test_run_loads_one_annual_season_per_league(db_session, tmp_path):
    report = run(db_session, _FakeCargo(rows=_games(6)), tmp_path, ["LPL"], [2024])
    assert db_session.scalars(select(Season.split_name)).all() == ["Ano"]
    assert report.rows[("LPL", 2024)] == 60
    assert report.dropped[("LPL", 2024)] == 0 and report.short_seasons == 0
    assert report.load.inserted["player_seasons"] == _count(db_session) == 10


@pytest.mark.db
def test_rerun_changes_nothing_and_keeps_ids(db_session, tmp_path):
    run(db_session, _FakeCargo(rows=_games(6)), tmp_path, ["LPL"], [2024])
    ids = set(db_session.scalars(select(PlayerSeasonProfile.id)))
    run(db_session, _FakeCargo(rows=_games(6)), tmp_path, ["LPL"], [2024])
    assert set(db_session.scalars(select(PlayerSeasonProfile.id))) == ids


@pytest.mark.db
def test_too_many_dropped_rows_stop_before_writing(db_session, tmp_path):
    rows = _games(6)
    for r in rows[:5]:
        r.update(VisionScore="")
    # LPL 2023 vem boa do cache e LPL 2024 vem ruim: nada é gravado
    good = _FakeCargo(tournaments=["LPL/2023 Season/Spring Season"], rows=_games(6))
    run(db_session, good, tmp_path, ["LPL"], [2023])
    before = _count(db_session)
    with pytest.raises(TooManyDropped) as error:
        run(db_session, _FakeCargo(rows=rows), tmp_path, ["LPL"], [2023, 2024])
    assert (error.value.league, error.value.year) == ("LPL", 2024)
    assert error.value.share == pytest.approx(5 / 60)
    assert _count(db_session) == before
    assert db_session.scalars(select(Season.year)).all() == [2023]


def test_args_all_means_the_five_leagues_and_three_years():
    assert _parse_args(["--all"]) == (["LCK", "LPL", "LEC", "LCS", "CBLOL"], [2023, 2024, 2025])
    assert _parse_args(["--league", "LPL", "--years", "2024"]) == (["LPL"], [2024])
    for bad in ([], ["--league", "LPL"], ["--league", "LDL", "--years", "2024"]):
        with pytest.raises(SystemExit):
            _parse_args(bad)
