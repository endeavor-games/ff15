"""Adapters de força e entrosamento e orquestrador de simulação do torneio Manager."""
from __future__ import annotations

from src.manager.domain.tournament import TournamentMatch
from src.shared_kernel.value_objects import MatchFormat, Role
from src.simulation.application.match_simulator import MatchSimulator
from src.simulation.application.ports import ChemistryRosterSource, TeamStrengthSource
from src.simulation.domain.entities import SimulatedMatch


class ManagerTeamStrengthAdapter:
    """TeamStrengthSource adapter routing team_season_id=0 to user team and others to base_strength."""

    def __init__(
        self,
        user_overalls: dict[Role, float],
        user_label: str = "Seu Time",
        base_strength: TeamStrengthSource | None = None,
    ) -> None:
        self._user_overalls = user_overalls
        self._user_label = user_label
        self._base_strength = base_strength

    def role_overalls(self, team_season_id: int) -> dict[Role, float]:
        if team_season_id == 0:
            return self._user_overalls
        if self._base_strength is None:
            raise ValueError(f"Base strength source is required for team_season_id={team_season_id}")
        return self._base_strength.role_overalls(team_season_id)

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
    ) -> None:
        self._strength = ManagerTeamStrengthAdapter(
            user_overalls=user_overalls,
            user_label=user_label,
            base_strength=base_strength,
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
        match.played = True
        match.winner_id = match.team_a_id if sim.winner_is_a else match.team_b_id
        match.score_a = sim.wins_a
        match.score_b = sim.wins_b
        match.narrative_log = sim.narrative_log
        return sim
