"""Implementação SQLAlchemy de TournamentRepo."""
from __future__ import annotations

import random

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.manager.domain.entities import ManagerRunTournament
from src.performance.domain.entities import PlayerSeasonProfile
from src.roster.domain.entities import Player, Team, TeamSeason


class SqlAlchemyTournamentRepo:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_run_id(self, run_id: int) -> ManagerRunTournament | None:
        return self._session.scalar(
            select(ManagerRunTournament).where(ManagerRunTournament.run_id == run_id)
        )

    def create(
        self, run_id: int, current_phase: str, current_round: int, state_data: dict
    ) -> ManagerRunTournament:
        tournament = ManagerRunTournament(
            run_id=run_id,
            current_phase=current_phase,
            current_round=current_round,
            state_data=state_data,
        )
        self._session.add(tournament)
        self._session.flush()
        return tournament

    def save(self, tournament: ManagerRunTournament) -> None:
        self._session.flush()

    def sample_opponent_team_seasons(
        self, count: int = 7, seed: int | None = None
    ) -> list[int]:
        from src.rating.domain.entities import TeamSeasonOverall

        stmt = (
            select(TeamSeason.id, TeamSeason.team_id, Team.name, Team.short_code)
            .join(Team, Team.id == TeamSeason.team_id)
            .join(
                PlayerSeasonProfile, PlayerSeasonProfile.team_season_id == TeamSeason.id
            )
            .outerjoin(
                TeamSeasonOverall, TeamSeasonOverall.team_season_id == TeamSeason.id
            )
            .group_by(
                TeamSeason.id,
                TeamSeason.team_id,
                Team.name,
                Team.short_code,
                TeamSeasonOverall.geral,
            )
            .having(func.count(func.distinct(PlayerSeasonProfile.role)) == 5)
            .order_by(TeamSeasonOverall.geral.desc().nullslast(), TeamSeason.id)
        )
        raw_candidates = list(self._session.execute(stmt).all())

        # Deduplica por franquia (team_id, nome e short_code): apenas a melhor temporada de cada organização entra no pool
        seen_team_ids: set[int] = set()
        seen_team_names: set[str] = set()
        seen_team_codes: set[str] = set()
        candidates: list[int] = []
        for ts_id, team_id, team_name, team_code in raw_candidates:
            norm_name = (team_name or "").strip().upper()
            norm_code = (team_code or "").strip().upper()
            if (
                team_id not in seen_team_ids
                and (not norm_name or norm_name not in seen_team_names)
                and (not norm_code or norm_code not in seen_team_codes)
            ):
                seen_team_ids.add(team_id)
                if norm_name:
                    seen_team_names.add(norm_name)
                if norm_code:
                    seen_team_codes.add(norm_code)
                candidates.append(ts_id)

        if not candidates:
            fallback_stmt = (
                select(TeamSeason.id, TeamSeason.team_id, Team.name, Team.short_code)
                .join(Team, Team.id == TeamSeason.team_id)
                .distinct()
                .order_by(TeamSeason.id)
            )
            for ts_id, team_id, team_name, team_code in self._session.execute(
                fallback_stmt
            ).all():
                norm_name = (team_name or "").strip().upper()
                norm_code = (team_code or "").strip().upper()
                if (
                    team_id not in seen_team_ids
                    and (not norm_name or norm_name not in seen_team_names)
                    and (not norm_code or norm_code not in seen_team_codes)
                ):
                    seen_team_ids.add(team_id)
                    if norm_name:
                        seen_team_names.add(norm_name)
                    if norm_code:
                        seen_team_codes.add(norm_code)
                    candidates.append(ts_id)

        if not candidates:
            return list(range(101, 101 + count))

        rng = random.Random(seed)
        # Amostra a partir do pelotão de elite (top 20-25 melhores times distintos do mundo)
        elite_pool_size = max(count * 3, 20)
        pool = candidates[:elite_pool_size] if len(candidates) >= elite_pool_size else candidates

        if len(pool) >= count:
            return rng.sample(pool, count)
        return pool

    def get_player_roster_data(self, player_season_ids: list[int]) -> list[dict]:
        if not player_season_ids:
            return []
        stmt = (
            select(
                PlayerSeasonProfile.id,
                TeamSeason.team_id,
                Player.country,
                Player.home_region_id,
            )
            .join(Player, Player.id == PlayerSeasonProfile.player_id)
            .join(TeamSeason, TeamSeason.id == PlayerSeasonProfile.team_season_id)
            .where(PlayerSeasonProfile.id.in_(player_season_ids))
        )
        results = self._session.execute(stmt).all()
        by_psid = {
            r[0]: {
                "team_id": r[1] or 0,
                "country": r[2] or "",
                "home_region_id": r[3] or 0,
                "splits_together": 1,
            }
            for r in results
        }
        return [
            by_psid.get(
                pid,
                {
                    "team_id": 0,
                    "country": "BR",
                    "home_region_id": 1,
                    "splits_together": 1,
                },
            )
            for pid in player_season_ids
        ]
