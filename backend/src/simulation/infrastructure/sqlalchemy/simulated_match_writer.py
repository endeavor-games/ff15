"""Persiste um SimulatedMatch em matches + games. Não commita."""
from __future__ import annotations

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.competition.domain.entities import Game, Match, MatchStage
from src.roster.domain.entities import Season, TeamSeason
from src.simulation.application.ports import TeamStrengthSource
from src.simulation.domain.entities import SimulatedMatch


class SqlAlchemySimulatedMatchWriter:
    def __init__(self, session: Session, strength: TeamStrengthSource) -> None:
        self._session = session
        self._strength = strength

    def persist(
        self,
        sim: SimulatedMatch,
        *,
        stage: str | None = None,
        round: int | None = None,
    ) -> int:
        sid_a = self._strength.season_id(sim.team_season_a_id)
        sid_b = self._strength.season_id(sim.team_season_b_id)
        match_season_id = sid_a if sid_a == sid_b else None

        a, b = sim.team_season_a_id, sim.team_season_b_id
        match = Match(
            season_id=match_season_id,
            team_season_home_id=a,
            team_season_away_id=b,
            match_date=date.today(),
            format=sim.match_format,
            winner_team_season_id=(a if sim.winner_is_a else b),
            is_simulated=True,
            narrative_log=list(sim.narrative_log),
            stage=(MatchStage(stage) if stage is not None else None),
            round=round,
        )
        self._session.add(match)
        self._session.flush()

        patch_cache: dict[int, str] = {}
        for g in sim.games:
            blue_ts = a if g.blue_side_is_a else b
            self._session.add(
                Game(
                    match_id=match.id,
                    game_number=g.game_number,
                    patch=self._patch_for(blue_ts, patch_cache),
                    blue_side_team_season_id=blue_ts,
                    winner_team_season_id=(a if g.winner_is_a else b),
                    duration_seconds=None,
                )
            )
        return match.id

    def _patch_for(self, team_season_id: int, cache: dict[int, str]) -> str:
        if team_season_id not in cache:
            patch = self._session.scalar(
                select(Season.patch_start)
                .join(TeamSeason, TeamSeason.season_id == Season.id)
                .where(TeamSeason.id == team_season_id)
            )
            cache[team_season_id] = patch or ""
        return cache[team_season_id]
