"""Narrative log de uma partida simulada — templating puro e determinístico.

Sem I/O, sem RNG: o `~Nmin` é função determinística do win_probability_a do
teamfight, não sorteado.
"""
from __future__ import annotations

from src.simulation.domain.entities import GameResult, PhaseResult


def _close(pr: PhaseResult) -> bool:
    return 0.45 <= pr.win_probability_a <= 0.55


def _minute_mark(pr: PhaseResult) -> int:
    """Jogo mais decidido (prob longe de 0.5) fecha mais cedo (~25min);
    jogo apertado ~38min."""
    decisiveness = min(abs(2 * pr.win_probability_a - 1), 1.0)
    return round(38 - 13 * decisiveness)


def describe_game(game: GameResult, label_a: str, label_b: str) -> str:
    w, l = (label_a, label_b) if game.winner_is_a else (label_b, label_a)
    tf = game.phase_results[-1]
    # perspectiva do vencedor do game
    led = [
        (pr.win_probability_a > 0.5) == game.winner_is_a
        for pr in game.phase_results
    ]
    laning_led, obj_led, tf_led = led
    p = round(
        (tf.win_probability_a if game.winner_is_a else 1 - tf.win_probability_a) * 100
    )
    mins = _minute_mark(tf)
    n = game.game_number

    if laning_led and obj_led and tf_led:
        return f"Game {n}: {w} controlou do início ao fim (teamfight {p}%)."
    if laning_led and obj_led and _close(tf):
        return f"Game {n}: {w} construiu a vantagem cedo e segurou no fio ({p}%)."
    if not laning_led and obj_led and tf_led:
        return (
            f"Game {n}: {l} venceu as rotas, mas {w} respondeu nos objetivos "
            f"e fechou aos ~{mins}min."
        )
    if not laning_led and not obj_led and tf_led:
        return (
            f"Game {n}: {l} dominou o early, {w} virou no teamfight decisivo "
            f"aos ~{mins}min ({p}%)."
        )
    if _close(tf):
        return f"Game {n}: jogo equilibrado, {w} decidiu no detalhe ({p}%)."
    return f"Game {n}: {w} venceu ({p}%)."


def summarize_series(wins_a: int, wins_b: int, label_a: str, label_b: str) -> str:
    if wins_a >= wins_b:
        w, l, hi, lo = label_a, label_b, wins_a, wins_b
    else:
        w, l, hi, lo = label_b, label_a, wins_b, wins_a
    return f"Série: {w} {hi}-{lo} {l}."


def build_narrative_log(
    games: list[GameResult], wins_a: int, wins_b: int, label_a: str, label_b: str
) -> list[str]:
    return [describe_game(g, label_a, label_b) for g in games] + [
        summarize_series(wins_a, wins_b, label_a, label_b)
    ]
