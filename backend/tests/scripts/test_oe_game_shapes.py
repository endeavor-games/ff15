"""Linhas de time da Oracle's Elixir viram o formato de um jogo, do ponto de vista do vencedor."""
import pandas as pd
import pytest

from scripts.etl_oracles_elixir.download import get_download_url
from scripts.oe_game_shapes.__main__ import build_shapes


def _row(gameid, league, result, **kw):
    base = dict(
        gameid=gameid, league=league, position="team", datacompleteness="complete", result=result,
        gamelength=1860, teamkills=10, killsat10=2, killsat15=4, killsat20=6, killsat25=8,
        towers=3, inhibitors=0, dragons=1, elders=0, heralds=0, barons=0, golddiffat15=0,
        firstblood=0, firstdragon=0, firsttower=0, firstbaron=0,
    )
    return {**base, **kw}


def _frame():
    return pd.DataFrame([
        _row("g1", "LCK", 1, teamkills=20, towers=9, inhibitors=2, dragons=3, barons=1, golddiffat15=2500,
             firstblood=1, firstdragon=1, firstbaron=1),
        _row("g1", "LCK", 0, teamkills=7, towers=2, firsttower=1, golddiffat15=-2500),
        _row("g2", "LFL", 1, towers=9),
        _row("g2", "LFL", 0),
    ])


def test_build_shapes_keeps_complete_major_games_from_the_winner_view():
    [s] = build_shapes(_frame())
    assert s["minutes"] == 31.0
    assert s["towers_w"] == 9 and s["towers_l"] == 2
    assert s["kills_w"] == [2, 4, 6, 8, 20] and s["kills_l"] == [2, 4, 6, 8, 7]
    assert s["first"] == {"blood": "w", "dragon": "w", "tower": "l", "baron": "w"}
    assert s["gd15"] == 2500


def test_surrender_is_raised_to_what_reaches_the_nexus():
    f = _frame()
    f.loc[0, ["towers", "inhibitors"]] = [4, 0]
    [s] = build_shapes(f)
    assert s["towers_w"] == 5 and s["inhibitors_w"] == 1


def test_download_url_uses_drive_ids_and_explains_unknown_years():
    assert get_download_url(2024) == (
        "https://drive.usercontent.google.com/download?id=1IjIEhLc9n8eLKeY-yh_YigKVWbhgGBsN&export=download&confirm=t"
    )
    with pytest.raises(ValueError, match="baixe à mão"):
        get_download_url(2019)


def test_short_game_keeps_its_total_for_marks_after_the_end():
    f = _frame()
    f.loc[[0, 1], "gamelength"] = 22 * 60
    f.loc[[0, 1], "killsat25"] = float("nan")
    [s] = build_shapes(f)
    assert s["minutes"] == 22.0
    assert s["kills_w"][3] == 20 and s["kills_l"][3] == 7


def test_game_without_kills_by_twenty_is_broken_data_and_left_out():
    f = _frame()
    f.loc[[0, 1], ["killsat10", "killsat15", "killsat20"]] = 0
    assert build_shapes(f) == []
