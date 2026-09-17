"""Narrative log de uma partida simulada — templating puro e determinístico.

Sem I/O, sem RNG: o `~Nmin` é função determinística do win_probability_a do
teamfight, não sorteado.
"""
from __future__ import annotations

from src.simulation.domain.entities import (
    GameActNarrative,
    GameNarrative,
    GameResult,
    PhaseResult,
)


def _close(pr: PhaseResult) -> bool:
    return 0.45 <= pr.win_probability_a <= 0.55


#: Minuto-base (jogo mais apertado possível) e quanto ele antecipa por ponto
#: de decisividade — a MESMA constante usada em build_games_narrative()
#: (duration_min) e em tournament_simulator.build_manager_narrative_log().
#: Precisam bater: o mesmo game aparece com os dois textos/campos ao mesmo
#: tempo (match_simulator chama build_narrative_log + build_games_narrative
#: sobre os mesmos `games`) — divergir aqui faz o resumo e o duration_min
#: contarem minutos diferentes pro mesmo jogo.
MINUTE_MARK_BASE = 38
MINUTE_MARK_SLOPE = 12


def _minute_mark(pr: PhaseResult) -> int:
    """Jogo mais decidido (prob longe de 0.5) fecha mais cedo (~26min);
    jogo apertado ~38min."""
    decisiveness = min(abs(2 * pr.win_probability_a - 1), 1.0)
    return round(MINUTE_MARK_BASE - MINUTE_MARK_SLOPE * decisiveness)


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


def build_games_narrative(
    games: list[GameResult], label_a: str, label_b: str
) -> list[GameNarrative]:
    res: list[GameNarrative] = []
    for g in games:
        w, l = (label_a, label_b) if g.winner_is_a else (label_b, label_a)
        tf = g.phase_results[-1] if g.phase_results else None
        p_tf_a = tf.win_probability_a if tf else 0.5
        p_win = p_tf_a if g.winner_is_a else 1.0 - p_tf_a

        # Duração determinística baseada na disparidade — mesma constante de _minute_mark
        decisiveness = min(abs(2 * p_win - 1), 1.0)
        mins = round(MINUTE_MARK_BASE - MINUTE_MARK_SLOPE * decisiveness)

        # Placar de kills determinístico
        base_kills = 14 + round(6 * (1.0 - decisiveness))
        win_kills = base_kills + round(8 * decisiveness)
        lose_kills = max(3, base_kills - round(8 * decisiveness))

        # 3 Atos
        acts: list[GameActNarrative] = []
        laning = g.phase_results[0] if len(g.phase_results) >= 1 else None
        obj = g.phase_results[1] if len(g.phase_results) >= 2 else None

        a_won_laning = (laning.win_probability_a >= 0.52) if laning else False
        b_won_laning = (laning.win_probability_a <= 0.48) if laning else False
        winner_won_laning = (a_won_laning and g.winner_is_a) or (b_won_laning and not g.winner_is_a)
        loser_won_laning = (b_won_laning and g.winner_is_a) or (a_won_laning and not g.winner_is_a)

        if winner_won_laning:
            early_desc = f"{w} abriu vantagem com First Blood rápido e controle das rotas laterais."
        elif loser_won_laning:
            early_desc = f"{l} começou pressionando forte as lanes, abrindo vantagem de barricadas."
        else:
            early_desc = "Fase de rotas estudada e parelha, com trocas calculadas e farm equilibrado."
        acts.append(GameActNarrative(phase="early", title="Fase de Rotas & Early Game", description=early_desc))

        a_won_obj = (obj.win_probability_a >= 0.52) if obj else False
        b_won_obj = (obj.win_probability_a <= 0.48) if obj else False
        winner_won_obj = (a_won_obj and g.winner_is_a) or (b_won_obj and not g.winner_is_a)
        loser_won_obj = (b_won_obj and g.winner_is_a) or (a_won_obj and not g.winner_is_a)

        if winner_won_obj:
            mid_desc = f"{w} dominou a visão no rio e converteu Dragões elementais em sequência."
        elif loser_won_obj:
            mid_desc = f"{l} contestou a selva com agressividade e garantiu o Arauto do Vale."
        else:
            mid_desc = "Lutas caóticas em torno dos bônus de dragão sem vantagem clara para nenhum lado."
        acts.append(GameActNarrative(phase="mid", title="Controle de Objetivos Neutros", description=mid_desc))

        if not winner_won_laning and not winner_won_obj:
            late_desc = f"Virada épica! Mesmo em desvantagem, {w} encaixou uma luta perfeita na rota do meio e fechou o jogo aos {mins}min."
        elif winner_won_laning and winner_won_obj:
            late_desc = f"Controle absoluto! {w} garantiu o Barão Na'Shor e empurrou até o Nexus sem dar chances ao adversário."
        else:
            late_desc = f"Em teamfight tensa no covil do Barão, {w} levou a melhor e marchou para a vitória aos {mins}min."
        acts.append(GameActNarrative(phase="late", title="Luta Decisiva & Queda do Nexus", description=late_desc))

        res.append(
            GameNarrative(
                game_number=g.game_number,
                winner_name=w,
                loser_name=l,
                duration_min=mins,
                kills_winner=win_kills,
                kills_loser=lose_kills,
                acts=acts,
            )
        )
    return res

