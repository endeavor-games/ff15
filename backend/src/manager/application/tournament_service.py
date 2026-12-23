"""TournamentService — orquestra o ciclo de vida do Mundial dos Campeões do Manager."""
from __future__ import annotations

import zlib
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from src.manager.application.ports import CardPoolRepo, RunRepo, TournamentRepo
from src.manager.application.tournament_simulator import (
    CHALLENGER_OPPONENT_BOOST,
    TournamentSimulator,
)
from src.manager.domain.entities import ManagerRunTournament
from src.manager.domain.tournament import (
    TournamentMatch,
    TournamentState,
    TournamentTeam,
    advance_playoffs,
    calculate_group_standings,
    create_initial_tournament_state,
    create_playoff_bracket,
    from_dict,
    to_dict,
)
from src.shared_kernel.value_objects import Role
from src.simulation.application.ports import ChemistryRosterSource, TeamStrengthSource
from src.simulation.domain.services import ChemistryCalculator


class RunNotFound(Exception):
    def __init__(self, run_id: int) -> None:
        super().__init__(f"run {run_id} não existe")


class TournamentNotFound(Exception):
    def __init__(self, run_id: int) -> None:
        super().__init__(f"torneio para a run {run_id} não encontrado")


class TournamentAlreadyExists(Exception):
    def __init__(self, run_id: int) -> None:
        super().__init__(f"torneio para a run {run_id} já existe")


class TournamentStartInvalidStatus(Exception):
    def __init__(self, run_id: int, status: str) -> None:
        super().__init__(
            f"run {run_id} com status {status} não pode iniciar torneio (deve ser ROSTER_LOCKED)"
        )


class TournamentAlreadyCompleted(Exception):
    def __init__(self, run_id: int) -> None:
        super().__init__(f"torneio para a run {run_id} já foi finalizado")


class NotEnoughOpponents(Exception):
    def __init__(self, available: int, needed: int) -> None:
        self.available = available
        self.needed = needed
        super().__init__(
            f"apenas {available} adversários elegíveis no banco, precisa de {needed} "
            f"(rode scripts.seed / scripts.recompute_card_overalls)"
        )


_MASK63 = 0x7FFFFFFFFFFFFFFF


def _derive_match_seed(root: int, match_id: str) -> int:
    """Deriva um seed independente por partida a partir de um seed-raiz de
    rodada — mesmo padrão de `competition.application.league_orchestrator`.
    Sem isso, todas as partidas de uma rodada rodavam com o MESMO seed
    (correlacionadas: dois confrontos parelhos resolviam sempre igual)."""
    h = zlib.crc32(f"match:{match_id}".encode())
    state = np.random.SeedSequence([root & _MASK63, h]).generate_state(1, dtype=np.uint64)[0]
    return int(state) & _MASK63


@dataclass(frozen=True)
class RoundPlayResult:
    tournament: ManagerRunTournament
    state: TournamentState
    last_user_match: TournamentMatch | None


@dataclass(frozen=True)
class TeamSummary:
    overall: float
    chemistry: float


def _calculate_team_overall(role_overalls: dict[Role, float]) -> float:
    vals = sorted(role_overalls.values(), reverse=True)
    if len(vals) == 5:
        return round(vals[0] * 0.25 + vals[1] * 0.25 + sum(vals[2:]) * (0.5 / 3.0), 1)
    if vals:
        return round(sum(vals) / len(vals), 1)
    return 0.0


def _opponent_boost_for(difficulty: str) -> float:
    return CHALLENGER_OPPONENT_BOOST if difficulty == "challenger" else 1.0


def _boosted(role_overalls: dict[Role, float], boost: float) -> dict[Role, float]:
    if boost == 1.0:
        return role_overalls
    return {role: value * boost for role, value in role_overalls.items()}


class TournamentService:
    def __init__(
        self,
        runs: RunRepo,
        tournaments: TournamentRepo,
        cards: CardPoolRepo,
        strength_source: TeamStrengthSource,
        chemistry_source: ChemistryRosterSource,
        simulator_factory: Callable[..., TournamentSimulator] | None = None,
    ) -> None:
        self._runs = runs
        self._tournaments = tournaments
        self._cards = cards
        self._strength_source = strength_source
        self._chemistry_source = chemistry_source
        self._simulator_factory = simulator_factory

    def team_summary(self, picked_ids: list[int]) -> TeamSummary:
        """Nota e entrosamento do elenco do jogador: os mesmos números que o Mundial usa."""
        cards_map = self._cards.cards_by_ids(picked_ids)
        overalls = {c.role: c.overall for c in cards_map.values()}
        overall = _calculate_team_overall(overalls)

        roster = self._tournaments.get_player_roster_data(picked_ids)
        if not roster:
            roster = [
                {"team_id": 0, "country": "BR", "home_region_id": 1, "splits_together": 1}
                for _ in range(5)
            ]
        chemistry = round(ChemistryCalculator().calculate_synergy_score(roster), 1)
        return TeamSummary(overall=overall, chemistry=chemistry)

    def _opponent_overall(self, team_season_id: int, boost: float) -> float:
        return _calculate_team_overall(
            _boosted(self._strength_source.role_overalls(team_season_id), boost)
        )

    def start_tournament(self, run_id: int, seed: int | None = None) -> ManagerRunTournament:
        run = self._runs.get(run_id, for_update=True)
        if run is None:
            raise RunNotFound(run_id)
        if self._tournaments.get_by_run_id(run_id) is not None:
            raise TournamentAlreadyExists(run_id)
        if run.status != "ROSTER_LOCKED":
            raise TournamentStartInvalidStatus(run_id, run.status)

        picked_ids = [
            s.picked_player_season_id
            for s in run.slots
            if s.picked_player_season_id is not None
        ]
        user = self.team_summary(picked_ids)

        user_team = TournamentTeam(
            id=0,
            name="Seu time",
            is_user=True,
            overall=user.overall,
            chemistry=user.chemistry,
            team_season_id=None,
        )

        opp_ids = self._tournaments.sample_opponent_team_seasons(count=7, seed=seed)
        if len(opp_ids) != 7:
            raise NotEnoughOpponents(len(opp_ids), 7)
        opponent_boost = _opponent_boost_for(run.difficulty)
        opponents: list[TournamentTeam] = []
        for opp_id in opp_ids:
            label = self._strength_source.label(opp_id)
            roster = self._chemistry_source.roster(opp_id)
            chem = round(ChemistryCalculator().calculate_synergy_score(roster), 1)
            opponents.append(
                TournamentTeam(
                    id=opp_id,
                    name=label,
                    is_user=False,
                    overall=self._opponent_overall(opp_id, opponent_boost),
                    chemistry=chem,
                    team_season_id=opp_id,
                )
            )

        initial_state = create_initial_tournament_state(user_team, opponents)

        run.status = "TOURNAMENT_GROUPS"
        self._runs.save(run)

        record = self._tournaments.create(
            run_id=run.id,
            current_phase="GROUPS",
            current_round=1,
            state_data=to_dict(initial_state),
        )
        return record

    def get_tournament(self, run_id: int) -> ManagerRunTournament:
        if self._runs.get(run_id) is None:
            raise RunNotFound(run_id)
        record = self._tournaments.get_by_run_id(run_id)
        if record is None:
            raise TournamentNotFound(run_id)
        return record

    def play_next_round(self, run_id: int, seed: int | None = None) -> RoundPlayResult:
        run = self._runs.get(run_id, for_update=True)
        if run is None:
            raise RunNotFound(run_id)
        record = self._tournaments.get_by_run_id(run_id)
        if record is None:
            raise TournamentNotFound(run_id)

        state = from_dict(record.state_data)
        if state.phase == "COMPLETED":
            raise TournamentAlreadyCompleted(run_id)

        picked_ids = [
            s.picked_player_season_id
            for s in run.slots
            if s.picked_player_season_id is not None
        ]
        cards_map = self._cards.cards_by_ids(picked_ids)
        user_overalls = {c.role: c.overall for c in cards_map.values()}
        user_roster = self._tournaments.get_player_roster_data(picked_ids)
        if not user_roster:
            user_roster = [
                {"team_id": 0, "country": "BR", "home_region_id": 1, "splits_together": 1}
                for _ in range(5)
            ]
        # As duas listas seguem a ordem de picked_ids.
        user_roster = [
            {
                **entry,
                "role": cards_map[pid].role.value,
                "handle": cards_map[pid].handle,
                "team": cards_map[pid].team_name,
                "year": cards_map[pid].season_year,
            }
            for entry, pid in zip(user_roster, picked_ids, strict=True)
        ]

        opponent_boost = _opponent_boost_for(run.difficulty)
        if self._simulator_factory is not None:
            simulator = self._simulator_factory(
                user_overalls=user_overalls,
                user_roster=user_roster,
                base_strength=self._strength_source,
                base_chemistry=self._chemistry_source,
                opponent_boost=opponent_boost,
            )
        else:
            simulator = TournamentSimulator(
                user_overalls=user_overalls,
                user_roster=user_roster,
                base_strength=self._strength_source,
                base_chemistry=self._chemistry_source,
                opponent_boost=opponent_boost,
            )

        # A nota gravada desempata o grupo; se o reforço ou as cartas mudaram desde
        # a última rodada, ela tem que acompanhar a força usada na simulação.
        for team in state.teams:
            if not team.is_user:
                team.overall = self._opponent_overall(team.id, opponent_boost)

        last_user_match: TournamentMatch | None = None
        # Raiz da rodada: se o caller não passou um seed, sorteia uma raiz nova
        # (reprodutível a partir dela); cada partida deriva o SEU PRÓPRIO seed
        # a partir dessa raiz — nunca reusa o mesmo seed em 2+ partidas.
        round_seed_root = (
            seed if seed is not None else int(np.random.SeedSequence().entropy) & _MASK63
        )

        if state.phase == "GROUPS":
            cur_round = state.current_round
            round_matches = [
                m
                for m in state.matches
                if m.phase == "GROUPS" and m.round_num == cur_round and not m.played
            ]
            for m in round_matches:
                simulator.simulate_match(m, seed=_derive_match_seed(round_seed_root, m.id))
                if m.team_a_id == 0 or m.team_b_id == 0:
                    last_user_match = m

            # Atualizar standings
            group_a_ids = {
                m.team_a_id for m in state.matches if m.group_name == "A"
            } | {m.team_b_id for m in state.matches if m.group_name == "A"}
            group_b_ids = {
                m.team_a_id for m in state.matches if m.group_name == "B"
            } | {m.team_b_id for m in state.matches if m.group_name == "B"}
            group_a_teams = [t for t in state.teams if t.id in group_a_ids]
            group_b_teams = [t for t in state.teams if t.id in group_b_ids]

            state.standings["A"] = calculate_group_standings(
                group_a_teams, state.matches, "A"
            )
            state.standings["B"] = calculate_group_standings(
                group_b_teams, state.matches, "B"
            )

            if cur_round < 3:
                state.current_round = cur_round + 1
                record.current_round = state.current_round
            else:
                playoffs = create_playoff_bracket(
                    state.standings["A"], state.standings["B"]
                )
                state.matches.extend(playoffs)
                state.phase = "QUARTERS"
                state.current_round = 1
                record.current_phase = "QUARTERS"
                record.current_round = 1
                run.status = "TOURNAMENT_PLAYOFFS"
                self._runs.save(run)

        elif state.phase in ("QUARTERS", "SEMIS", "FINALS"):
            cur_phase = state.phase
            phase_matches = [
                m for m in state.matches if m.phase == cur_phase and not m.played
            ]
            for m in phase_matches:
                simulator.simulate_match(m, seed=_derive_match_seed(round_seed_root, m.id))
                if m.team_a_id == 0 or m.team_b_id == 0:
                    last_user_match = m

            next_phase, next_matches, champ_id = advance_playoffs(
                phase_matches, cur_phase
            )
            if next_phase == "SEMIS":
                state.phase = "SEMIS"
                record.current_phase = "SEMIS"
                state.matches.extend(next_matches)
            elif next_phase == "FINALS":
                state.phase = "FINALS"
                record.current_phase = "FINALS"
                state.matches.extend(next_matches)
            else:  # "COMPLETED"
                state.phase = "COMPLETED"
                record.current_phase = "COMPLETED"
                state.champion_id = champ_id
                run.status = "COMPLETED"
                self._runs.save(run)

                if champ_id == 0:
                    state.user_final_rank = "CAMPEÃO"
                else:
                    finals_match = next(
                        (m for m in state.matches if m.phase == "FINALS"), None
                    )
                    if finals_match and (
                        finals_match.team_a_id == 0 or finals_match.team_b_id == 0
                    ):
                        state.user_final_rank = "VICE-CAMPEÃO"
                    else:
                        semis_matches = [
                            m for m in state.matches if m.phase == "SEMIS"
                        ]
                        if any(
                            m.team_a_id == 0 or m.team_b_id == 0
                            for m in semis_matches
                        ):
                            state.user_final_rank = "SEMIFINALISTA"
                        else:
                            state.user_final_rank = "QUARTAS DE FINAL"

        record.state_data = to_dict(state)
        self._tournaments.save(record)

        return RoundPlayResult(
            tournament=record, state=state, last_user_match=last_user_match
        )
