from src.shared_kernel.value_objects import Phase
from src.simulation.domain.entities import GameResult, PhaseResult
from src.simulation.domain.narrative import (
    build_narrative_log,
    describe_game,
    summarize_series,
)

_PHASES = (Phase.LANING, Phase.OBJECTIVES, Phase.TEAMFIGHT)


def _pr(win_prob_a: float, phase: Phase) -> PhaseResult:
    return PhaseResult(
        phase=phase, raw_margin=0.0, state_entering=0.0,
        effective_diff=0.0, win_probability_a=win_prob_a,
    )


def _game(n: int, probs: tuple[float, float, float], winner_is_a: bool) -> GameResult:
    return GameResult(
        game_number=n, blue_side_is_a=(n % 2 == 1), winner_is_a=winner_is_a,
        phase_results=[_pr(p, ph) for p, ph in zip(probs, _PHASES)],
    )


def test_dominant_win():
    line = describe_game(_game(1, (0.8, 0.8, 0.8), winner_is_a=True), "T1", "GEN")
    assert line.startswith("Game 1: T1 controlou do início ao fim")
    assert "80%" in line


def test_comeback_from_behind():
    # A perdeu laning+obj, virou no teamfight
    line = describe_game(_game(2, (0.3, 0.35, 0.62), winner_is_a=True), "T1", "GEN")
    assert "GEN dominou o early" in line
    assert "T1 virou no teamfight decisivo" in line


def test_won_objectives_then_closed():
    # A perdeu laning, ganhou obj + teamfight
    line = describe_game(_game(1, (0.4, 0.6, 0.7), winner_is_a=True), "T1", "GEN")
    assert "GEN venceu as rotas" in line
    assert "T1 respondeu nos objetivos e fechou" in line


def test_close_teamfight():
    line = describe_game(_game(1, (0.6, 0.4, 0.52), winner_is_a=True), "T1", "GEN")
    assert "decidiu no detalhe" in line


def test_minute_mark_decided_is_earlier_than_close():
    decided = describe_game(_game(1, (0.2, 0.2, 0.9), winner_is_a=True), "T1", "GEN")
    close = describe_game(_game(1, (0.2, 0.2, 0.55), winner_is_a=True), "T1", "GEN")
    # ambos têm "~Nmin"; o decidido fecha antes
    import re
    m_decided = int(re.search(r"~(\d+)min", decided).group(1))
    m_close = int(re.search(r"~(\d+)min", close).group(1))
    assert m_decided < m_close


def test_summarize_series():
    assert summarize_series(3, 1, "T1", "GEN") == "Série: T1 3-1 GEN."
    assert summarize_series(1, 2, "T1", "GEN") == "Série: GEN 2-1 T1."


def test_build_log_has_game_lines_plus_summary():
    games = [
        _game(1, (0.7, 0.7, 0.7), winner_is_a=True),
        _game(2, (0.4, 0.4, 0.4), winner_is_a=False),
        _game(3, (0.6, 0.6, 0.6), winner_is_a=True),
    ]
    log = build_narrative_log(games, 2, 1, "T1", "GEN")
    assert len(log) == 4
    assert log[-1] == "Série: T1 2-1 GEN."


def test_build_games_narrative_generates_3_acts_per_game():
    from src.simulation.domain.narrative import (
        GameActNarrative,
        GameNarrative,
        build_games_narrative,
    )

    g1 = _game(1, (0.65, 0.70, 0.75), winner_is_a=True)
    g2 = _game(2, (0.40, 0.45, 0.35), winner_is_a=False)

    narratives = build_games_narrative([g1, g2], label_a="T1", label_b="Gen.G")

    assert len(narratives) == 2

    # Game 1
    gn1 = narratives[0]
    assert isinstance(gn1, GameNarrative)
    assert gn1.game_number == 1
    assert gn1.winner_name == "T1"
    assert gn1.loser_name == "Gen.G"
    assert 20 <= gn1.duration_min <= 45
    assert gn1.kills_winner > gn1.kills_loser
    assert len(gn1.acts) == 3
    assert gn1.acts[0].phase == "early"
    assert gn1.acts[1].phase == "mid"
    assert gn1.acts[2].phase == "late"
    assert "T1" in gn1.acts[0].description or "T1" in gn1.acts[2].description

    # Game 2
    gn2 = narratives[1]
    assert gn2.game_number == 2
    assert gn2.winner_name == "Gen.G"
    assert gn2.loser_name == "T1"
    assert len(gn2.acts) == 3

