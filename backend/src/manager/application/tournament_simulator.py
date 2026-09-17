"""Adapters de força e entrosamento e orquestrador de simulação do torneio Manager."""
from __future__ import annotations

from dataclasses import asdict

from src.manager.domain.tournament import TournamentMatch
from src.shared_kernel.value_objects import MatchFormat, Role
from src.simulation.application.match_simulator import MatchSimulator
from src.simulation.application.ports import ChemistryRosterSource, TeamStrengthSource
from src.simulation.domain.entities import GameResult, SimulatedMatch
from src.simulation.domain.narrative import (
    MINUTE_MARK_BASE,
    MINUTE_MARK_SLOPE,
    build_games_narrative,
)


class ManagerTeamStrengthAdapter:
    """TeamStrengthSource adapter routing team_season_id=0 to user team and others to base_strength.

    `opponent_boost` escala os overalls dos adversários (nunca o do usuário) —
    é o que faz a dificuldade Desafiante render oponentes de fato mais fortes,
    não só um draft mais raro. Mesmo padrão de escala do ChemistryCalculator
    (`adj = overall * (1 + modifier)`), sem clamp adicional — o teto por
    região do rating v2 já limita o quão alto um overall real pode chegar."""

    def __init__(
        self,
        user_overalls: dict[Role, float],
        user_label: str = "Seu Time",
        base_strength: TeamStrengthSource | None = None,
        opponent_boost: float = 1.0,
    ) -> None:
        self._user_overalls = user_overalls
        self._user_label = user_label
        self._base_strength = base_strength
        self._opponent_boost = opponent_boost

    def role_overalls(self, team_season_id: int) -> dict[Role, float]:
        if team_season_id == 0:
            return self._user_overalls
        if self._base_strength is None:
            raise ValueError(f"Base strength source is required for team_season_id={team_season_id}")
        overalls = self._base_strength.role_overalls(team_season_id)
        if self._opponent_boost == 1.0:
            return overalls
        return {role: value * self._opponent_boost for role, value in overalls.items()}

    def label(self, team_season_id: int) -> str:
        if team_season_id == 0:
            return self._user_label
        if self._base_strength is None:
            raise ValueError(f"Base strength source is required for team_season_id={team_season_id}")
        return self._base_strength.label(team_season_id)

    def season_id(self, team_season_id: int) -> int | None:
        if team_season_id == 0:
            return None
        if self._base_strength is None:
            raise ValueError(f"Base strength source is required for team_season_id={team_season_id}")
        return self._base_strength.season_id(team_season_id)


class ManagerChemistryAdapter:
    """ChemistryRosterSource adapter routing team_season_id=0 to user team and others to base_chemistry."""

    def __init__(
        self,
        user_roster: list[dict],
        base_chemistry: ChemistryRosterSource | None = None,
    ) -> None:
        self._user_roster = user_roster
        self._base_chemistry = base_chemistry

    def roster(self, team_season_id: int) -> list[dict]:
        if team_season_id == 0:
            return self._user_roster
        if self._base_chemistry is None:
            raise ValueError(f"Base chemistry source is required for team_season_id={team_season_id}")
        return self._base_chemistry.roster(team_season_id)


def build_manager_narrative_log(
    games: list[GameResult],
    wins_a: int,
    wins_b: int,
    label_a: str,
    label_b: str,
) -> list[str]:
    lines: list[str] = []
    for g in games:
        w = label_a if g.winner_is_a else label_b
        l = label_b if g.winner_is_a else label_a

        tf_res = g.phase_results[-1] if g.phase_results else None
        p_tf_a = tf_res.win_probability_a if tf_res else 0.5
        decisiveness = min(abs(2 * p_tf_a - 1), 1.0)
        mins = round(MINUTE_MARK_BASE - MINUTE_MARK_SLOPE * decisiveness)

        lines.append(f"Game {g.game_number} (~{mins} min): Vitória de {w}!")

        # Fase de Rotas (Laning)
        if len(g.phase_results) >= 1:
            laning = g.phase_results[0]
            a_won_laning = laning.win_probability_a >= 0.52
            b_won_laning = laning.win_probability_a <= 0.48
            if (a_won_laning and g.winner_is_a) or (b_won_laning and not g.winner_is_a):
                lines.append(f"• Rotas: {w} impôs forte pressão nas rotas e abriu vantagem de ouro e barricadas.")
            elif (b_won_laning and g.winner_is_a) or (a_won_laning and not g.winner_is_a):
                lines.append(f"• Rotas: {l} começou melhor o early game com rotações agressivas e pressão de mapa.")
            else:
                lines.append("• Rotas: Fase de rotas muito equilibrada, com trocas de dano calculadas e farm parelho.")

        # Objetivos Neutros
        if len(g.phase_results) >= 2:
            obj = g.phase_results[1]
            a_won_obj = obj.win_probability_a >= 0.52
            b_won_obj = obj.win_probability_a <= 0.48
            if (a_won_obj and g.winner_is_a) or (b_won_obj and not g.winner_is_a):
                lines.append(f"• Objetivos: {w} dominou o controle de visão no rio e garantiu os Dragões elementais.")
            elif (b_won_obj and g.winner_is_a) or (a_won_obj and not g.winner_is_a):
                lines.append(f"• Objetivos: {l} contestou o mapa e garantiu o bônus do Barão Na'Shor.")
            else:
                lines.append("• Objetivos: Disputa acirrada pelo controle do rio e visão nas entradas da selva.")

        # Luta Final (Teamfight)
        if len(g.phase_results) >= 3:
            laning_lead = (g.phase_results[0].win_probability_a > 0.5) == g.winner_is_a
            obj_lead = (g.phase_results[1].win_probability_a > 0.5) == g.winner_is_a
            if not laning_lead and not obj_lead:
                lines.append(f"• Desfecho: Virada espetacular! Mesmo atrás no mapa, {w} acertou uma luta milagrosa no late game e marchou até o Nexus.")
            elif laning_lead and obj_lead:
                lines.append(f"• Desfecho: Com controle absoluto, {w} executou um ACE impecável pelo mid lane e destruiu o Nexus adversário.")
            else:
                lines.append(f"• Desfecho: Luta decisiva e eletrizante deu a vitória para {w} aos {mins} minutos.")

    # Resumo da série
    winner_team = label_a if wins_a > wins_b else label_b
    max_wins = max(wins_a, wins_b)
    min_wins = min(wins_a, wins_b)
    lines.append(f"🏆 Resultado da Série: {winner_team} venceu por {max_wins}x{min_wins}!")
    return lines


#: Dificuldade Desafiante reforça os adversários do torneio — não só o draft
#: fica mais raro (rarity config), a IA em si joga "mais forte". Mesma ordem
#: de grandeza do modificador de chemistry (±5%).
CHALLENGER_OPPONENT_BOOST: float = 1.08


class TournamentSimulator:
    """Orquestrador de simulação de partidas para o torneio do modo Manager."""

    def __init__(
        self,
        user_overalls: dict[Role, float],
        user_roster: list[dict],
        user_label: str = "Seu Time",
        base_strength: TeamStrengthSource | None = None,
        base_chemistry: ChemistryRosterSource | None = None,
        match_simulator: MatchSimulator | None = None,
        opponent_boost: float = 1.0,
    ) -> None:
        self._strength = ManagerTeamStrengthAdapter(
            user_overalls=user_overalls,
            user_label=user_label,
            base_strength=base_strength,
            opponent_boost=opponent_boost,
        )
        self._chemistry = ManagerChemistryAdapter(
            user_roster=user_roster,
            base_chemistry=base_chemistry,
        )
        if match_simulator is not None:
            self._match_simulator = match_simulator
        else:
            self._match_simulator = MatchSimulator(
                strength=self._strength,
                chemistry_roster=self._chemistry,
            )

    def simulate_match(
        self, match: TournamentMatch, seed: int | None = None
    ) -> SimulatedMatch:
        fmt = (
            match.match_format
            if isinstance(match.match_format, MatchFormat)
            else MatchFormat(match.match_format)
        )
        sim = self._match_simulator.simulate(
            match.team_a_id, match.team_b_id, fmt, seed=seed
        )
        label_a = self._strength.label(match.team_a_id)
        label_b = self._strength.label(match.team_b_id)
        match.played = True
        match.winner_id = match.team_a_id if sim.winner_is_a else match.team_b_id
        match.score_a = sim.wins_a
        match.score_b = sim.wins_b
        match.narrative_log = build_manager_narrative_log(
            sim.games, sim.wins_a, sim.wins_b, label_a, label_b
        )
        games_narr = build_games_narrative(sim.games, label_a, label_b)
        match.games_narrative = [asdict(gn) for gn in games_narr]
        return sim

