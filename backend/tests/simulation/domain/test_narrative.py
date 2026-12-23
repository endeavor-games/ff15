from dataclasses import replace

from src.simulation.domain.entities import GameResult, Kill, TimelineEvent
from src.simulation.domain.narrative import (
    build_games_narrative,
    build_narrative_log,
    summarize_series,
)


def _kills(*sides: str) -> list[Kill]:
    return [Kill(s, "MID", "TOP", []) for s in sides]


game = GameResult(
    game_number=1, blue_side_is_a=True, winner_is_a=True, phase_results=[],
    timeline=[
        TimelineEvent(4, "fight", "a", "top", _kills("a"), gold=300),
        TimelineEvent(9, "dragon", "b", "river", gold=0),
        TimelineEvent(16, "fight", "b", "mid", _kills("b", "b"), gold=-700),
        TimelineEvent(22, "baron", "b", "river", gold=-2500),
        TimelineEvent(28, "fight", "a", "mid", _kills("a", "b", "a", "a", "a"), gold=200),
        TimelineEvent(30.4, "nexus", "a", "base", gold=1000),
    ],
)


def _with(index: int, **changes) -> GameResult:
    timeline = list(game.timeline)
    timeline[index] = replace(timeline[index], **changes)
    return replace(game, timeline=timeline)


def _acts(g: GameResult) -> list[str]:
    [narrative] = build_games_narrative([g], "T1", "GEN")
    return [a.description for a in narrative.acts]


def test_score_and_length_come_from_the_events():
    [g] = build_games_narrative([game], "T1", "GEN")
    assert (g.winner_name, g.loser_name) == ("T1", "GEN")
    assert (g.kills_winner, g.kills_loser, g.duration_min) == (5, 3, 30)
    assert g.timeline == game.timeline
    assert [a.phase for a in g.acts] == ["early", "mid", "late"]


def test_acts_tell_only_what_happened():
    assert _acts(game) == [
        "Rotas equilibradas, com 1 abate para T1 e 0 para GEN.",
        "T1 ficou sem dragões e GEN fez 1. GEN fez o Barão aos 22 min.",
        "T1 estava atrás no ouro e virou: venceu a última luta por 4 a 1 e derrubou o Nexus aos 30 min.",
    ]


def test_early_lead_and_stolen_baron():
    early, mid, _ = _acts(_with(1, gold=-900))
    assert early == "GEN saiu na frente no ouro nas rotas, e os abates ficaram em 0 a 1."
    assert _acts(_with(3, stolen=True))[1].endswith("GEN roubou o Barão aos 22 min.")


def test_no_comeback_when_the_winner_was_never_far_behind():
    assert _acts(_with(3, gold=-1000))[2] == (
        "T1 venceu a última luta por 4 a 1 e derrubou o Nexus aos 30 min."
    )


def test_early_lead_with_more_kills():
    assert _acts(_with(1, gold=900))[0] == "T1 saiu na frente nas rotas, com 1 abate a 0."


def test_the_winner_is_not_said_to_win_a_fight_it_lost_or_tied():
    lost = _acts(_with(4, kills=_kills("b", "a", "b")))[2]
    assert lost == (
        "T1 estava atrás no ouro e virou: perdeu a última luta por 1 a 2, "
        "mas derrubou o Nexus aos 30 min."
    )
    tied = _acts(_with(4, kills=_kills("a", "b")))[2]
    assert "empatou a última luta em 1 a 1 e derrubou o Nexus aos 30 min." in tied


def test_dragons_on_both_sides():
    assert _acts(_with(3, kind="dragon", side="a"))[1] == "Dragões: 1 para T1 e 1 para GEN."


def test_summarize_series():
    assert summarize_series(3, 1, "T1", "GEN") == "Série: T1 3-1 GEN."
    assert summarize_series(1, 2, "T1", "GEN") == "Série: GEN 2-1 T1."


def test_log_has_one_line_per_game_plus_the_series():
    assert build_narrative_log([game], 1, 0, "T1", "GEN") == [
        "Jogo 1: T1 venceu em 30 min, com 5 abates a 3.",
        "Série: T1 1-0 GEN.",
    ]


def test_objectives_mention_herald_and_elder():
    g = replace(game, timeline=[
        *game.timeline[:2],
        TimelineEvent(15, "herald", "a", "river", gold=0),
        *game.timeline[2:4],
        TimelineEvent(27, "elder", "a", "river", gold=500),
        *game.timeline[4:],
    ])
    assert _acts(g)[1] == (
        "T1 ficou sem dragões e GEN fez 1. T1 fez o Arauto aos 15 min. "
        "GEN fez o Barão aos 22 min. T1 fez o Dragão Ancião aos 27 min."
    )
