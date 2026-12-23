"""Textos de uma partida simulada, tirados dos lances de cada jogo.

Puro e determinístico. Nada aqui é sorteado: placar, duração e frases contam o
que está em `GameResult.timeline`, e só isso.
"""
from __future__ import annotations

from src.simulation.domain.entities import (
    GameActNarrative,
    GameNarrative,
    GameResult,
    TimelineEvent,
)

#: Até onde vai a fase de rotas, em minutos.
EARLY_END = 13.5
#: Vantagem de ouro que conta como "saiu na frente".
EARLY_LEAD = 500
#: Desvantagem a partir da qual vencer conta como virada.
COMEBACK = 1500


def _count(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def _kills(events: list[TimelineEvent], side: str) -> int:
    return sum(k.side == side for e in events for k in e.kills)


def _early(events: list[TimelineEvent], names: dict[str, str]) -> str:
    early = [e for e in events if e.minute <= EARLY_END]
    ka, kb = _kills(early, "a"), _kills(early, "b")
    gold = early[-1].gold if early else 0
    if abs(gold) < EARLY_LEAD:
        return (
            f"Rotas equilibradas, com {_count(ka, 'abate', 'abates')} para {names['a']} "
            f"e {kb} para {names['b']}."
        )
    lead = "a" if gold > 0 else "b"
    mine, theirs = (ka, kb) if lead == "a" else (kb, ka)
    if mine <= theirs:  # a frente é no ouro, não nos abates
        return f"{names[lead]} saiu na frente no ouro nas rotas, e os abates ficaram em {mine} a {theirs}."
    return f"{names[lead]} saiu na frente nas rotas, com {_count(mine, 'abate', 'abates')} a {theirs}."


def _objectives(events: list[TimelineEvent], names: dict[str, str]) -> str:
    da = sum(e.kind == "dragon" and e.side == "a" for e in events)
    db = sum(e.kind == "dragon" and e.side == "b" for e in events)
    if da and db:
        text = f"Dragões: {da} para {names['a']} e {db} para {names['b']}."
    elif da or db:
        none, some, n = ("b", "a", da) if da else ("a", "b", db)
        text = f"{names[none]} ficou sem dragões e {names[some]} fez {n}."
    else:
        text = "Nenhum time fez dragão."
    big = {"herald": "o Arauto", "baron": "o Barão", "elder": "o Dragão Ancião"}
    for e in events:
        if e.kind in big:
            verb = "roubou" if e.stolen else "fez"
            text += f" {names[e.side]} {verb} {big[e.kind]} aos {round(e.minute)} min."
    return text


def _ending(events: list[TimelineEvent], names: dict[str, str], winner: str) -> str:
    fight = next(e for e in reversed(events) if e.kind == "fight")
    loser = "b" if winner == "a" else "a"
    sign = 1 if winner == "a" else -1
    mine, theirs = _kills([fight], winner), _kills([fight], loser)
    nexus = f"derrubou o Nexus aos {round(events[-1].minute)} min."
    if mine > theirs:
        text = f"venceu a última luta por {mine} a {theirs} e {nexus}"
    elif mine < theirs:
        text = f"perdeu a última luta por {mine} a {theirs}, mas {nexus}"
    else:
        text = f"empatou a última luta em {mine} a {theirs} e {nexus}"
    if min(sign * e.gold for e in events) <= -COMEBACK:
        return f"{names[winner]} estava atrás no ouro e virou: {text}"
    return f"{names[winner]} {text}"


def build_games_narrative(
    games: list[GameResult], label_a: str, label_b: str
) -> list[GameNarrative]:
    names = {"a": label_a, "b": label_b}
    out: list[GameNarrative] = []
    for g in games:
        winner, loser = ("a", "b") if g.winner_is_a else ("b", "a")
        events = g.timeline
        out.append(
            GameNarrative(
                game_number=g.game_number,
                winner_name=names[winner],
                loser_name=names[loser],
                duration_min=round(events[-1].minute),
                kills_winner=_kills(events, winner),
                kills_loser=_kills(events, loser),
                acts=[
                    GameActNarrative("early", "Rotas", _early(events, names)),
                    GameActNarrative("mid", "Objetivos", _objectives(events, names)),
                    GameActNarrative("late", "Luta final", _ending(events, names, winner)),
                ],
                timeline=list(events),
            )
        )
    return out


def summarize_series(wins_a: int, wins_b: int, label_a: str, label_b: str) -> str:
    if wins_a >= wins_b:
        w, l, hi, lo = label_a, label_b, wins_a, wins_b
    else:
        w, l, hi, lo = label_b, label_a, wins_b, wins_a
    return f"Série: {w} {hi}-{lo} {l}."


def build_narrative_log(
    games: list[GameResult], wins_a: int, wins_b: int, label_a: str, label_b: str
) -> list[str]:
    lines = [
        f"Jogo {g.game_number}: {g.winner_name} venceu em {g.duration_min} min, "
        f"com {g.kills_winner} abates a {g.kills_loser}."
        for g in build_games_narrative(games, label_a, label_b)
    ]
    return [*lines, summarize_series(wins_a, wins_b, label_a, label_b)]
