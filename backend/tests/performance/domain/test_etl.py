from __future__ import annotations

from datetime import date

import pytest

from src.performance.domain.etl import GameRow, aggregate, consistency_score
from src.shared_kernel.value_objects import Role


@pytest.mark.parametrize(
    "kdas, expected",
    [
        ([3.0], 50.0),                      # N<2 -> neutro
        ([], 50.0),                         # vazio -> neutro
        ([2.0, 2.0, 2.0], 100.0),           # cv=0 -> perfeito
        ([0.0, 0.0], 0.0),                  # mean=0 -> 0
    ],
)
def test_consistency_score_edge_cases(kdas, expected):
    assert consistency_score(kdas) == expected


def test_consistency_score_volatile_below_stable():
    stable = consistency_score([4.0, 4.2, 3.8, 4.1])
    volatile = consistency_score([1.0, 9.0, 0.5, 8.0])
    assert stable > volatile
    assert 0.0 <= volatile <= 100.0
    assert 0.0 <= stable <= 100.0


def _row(**kw) -> GameRow:
    base = dict(
        gameid="g1", league="LCK", year=2024, split="Spring",
        date=date(2024, 1, 17), patch="14.01",
        playerid="oe:player:faker", playername="Faker",
        teamid="oe:team:t1", teamname="T1",
        role=Role.MID, champion="Azir", result=1,
        kills=4, deaths=1, assists=6, teamkills=15, gamelength=1800,
        minionkills=280, monsterkills=20, visionscore=45,
        earnedgoldshare=0.25, damageshare=0.30,
    )
    base.update(kw)
    return GameRow(**base)


def test_aggregate_one_player_two_games():
    rows = [
        _row(gameid="g1", champion="Azir", result=1, kills=4, deaths=1, assists=6,
             teamkills=15, gamelength=1800, minionkills=280, monsterkills=20,
             visionscore=45, earnedgoldshare=0.25, damageshare=0.30, patch="14.01"),
        _row(gameid="g2", champion="Orianna", result=0, kills=2, deaths=3, assists=4,
             teamkills=10, gamelength=1200, minionkills=180, monsterkills=10,
             visionscore=30, earnedgoldshare=0.23, damageshare=0.28, patch="14.03"),
    ]
    res = aggregate(rows)

    assert len(res.player_seasons) == 1
    ps = res.player_seasons[0]
    assert ps.playerid == "oe:player:faker"
    assert ps.role == Role.MID
    assert ps.games_played == 2
    # kda = (4+2 + 6+4) / max(1+3, 1) = 16 / 4 = 4.0
    assert ps.kda == pytest.approx(4.0)
    # cs_per_min = (280+20 + 180+10) / ((1800+1200)/60) = 490 / 50 = 9.8
    assert ps.cs_per_min == pytest.approx(9.8)
    # gold_share = mean(0.25, 0.23) = 0.24
    assert ps.gold_share == pytest.approx(0.24)
    # damage_share = mean(0.30, 0.28) = 0.29
    assert ps.damage_share == pytest.approx(0.29)
    # kill_participation = (10 + 6) / max(15+10, 1) = 16 / 25 = 0.64
    assert ps.kill_participation == pytest.approx(0.64)
    # vspm = (45+30) / ((1800+1200)/60) = 75 / 50 = 1.5
    assert ps.vision_score_per_min == pytest.approx(1.5)
    assert 0.0 <= ps.consistency_score <= 100.0

    pool = {c.champion: c for c in ps.champ_pool}
    assert pool["Azir"].games == 1 and pool["Azir"].wins == 1
    assert pool["Orianna"].games == 1 and pool["Orianna"].wins == 0


def test_aggregate_role_is_modal_with_tiebreak():
    rows = [
        _row(gameid="g1", role=Role.MID),
        _row(gameid="g2", role=Role.ADC),
    ]
    # empate 1-1 -> menor _ROLE_ORDER (MID=2 < ADC=3)
    assert aggregate(rows).player_seasons[0].role == Role.MID


def test_aggregate_season_bounds():
    rows = [
        _row(gameid="g1", date=date(2024, 1, 17), patch="14.01"),
        _row(gameid="g2", date=date(2024, 3, 30), patch="14.06"),
    ]
    res = aggregate(rows)
    assert len(res.seasons) == 1
    sb = res.seasons[0]
    assert (sb.league, sb.year, sb.split) == ("LCK", 2024, "Spring")
    assert sb.patch_start == "14.01" and sb.patch_end == "14.06"
    assert sb.start_date == date(2024, 1, 17) and sb.end_date == date(2024, 3, 30)


def test_aggregate_champ_pool_patch_range():
    rows = [
        _row(gameid="g1", champion="Azir", patch="14.01", result=1),
        _row(gameid="g2", champion="Azir", patch="14.05", result=0),
    ]
    cp = aggregate(rows).player_seasons[0].champ_pool[0]
    assert cp.champion == "Azir" and cp.games == 2 and cp.wins == 1
    assert cp.patch_min == "14.01" and cp.patch_max == "14.05"


def test_aggregate_playername_from_latest_row():
    rows = [
        _row(gameid="g1", date=date(2024, 1, 1), playername="OldName"),
        _row(gameid="g2", date=date(2024, 6, 1), playername="NewName"),
    ]
    assert aggregate(rows).player_seasons[0].playername == "NewName"
