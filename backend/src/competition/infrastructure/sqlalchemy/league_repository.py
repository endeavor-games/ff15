"""Implementação SQLAlchemy de LeagueRepository."""
from __future__ import annotations

from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from src.competition.application.ports import (
    LeagueRepository,
    LeagueRunView,
    PersistedSeries,
)
from src.competition.domain.entities import Game, LeagueRun, Match
from src.rating.domain.entities import TeamSeasonOverall
from src.roster.domain.entities import TeamSeason


class SqlAlchemyLeagueRepository(LeagueRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def run_exists(self, season_id: int) -> bool:
        return bool(
            self._session.scalar(
                select(func.count())
                .select_from(LeagueRun)
                .where(LeagueRun.season_id == season_id)
            )
        )

    def team_seasons_ranked(self, season_id: int) -> list[int]:
        return list(
            self._session.scalars(
                select(TeamSeason.id)
                .join(
                    TeamSeasonOverall,
                    TeamSeasonOverall.team_season_id == TeamSeason.id,
                )
                .where(TeamSeason.season_id == season_id)
                .order_by(TeamSeasonOverall.geral.desc(), TeamSeason.id)
            )
        )

    def set_final_standings(self, standings: dict[int, int]) -> None:
        for team_season_id, standing in standings.items():
            self._session.execute(
                update(TeamSeason)
                .where(TeamSeason.id == team_season_id)
                .values(final_standing=standing)
            )

    def record_run(
        self, season_id: int, seed: int, champion_team_season_id: int
    ) -> None:
        self._session.add(
            LeagueRun(
                season_id=season_id,
                seed=seed,
                champion_team_season_id=champion_team_season_id,
            )
        )
        self._session.flush()

    def wipe_league(self, season_id: int) -> None:
        match_ids = list(
            self._session.scalars(
                select(Match.id).where(
                    Match.season_id == season_id, Match.stage.is_not(None)
                )
            )
        )
        if match_ids:
            self._session.execute(delete(Game).where(Game.match_id.in_(match_ids)))
            self._session.execute(delete(Match).where(Match.id.in_(match_ids)))
        self._session.execute(
            delete(LeagueRun).where(LeagueRun.season_id == season_id)
        )
        self._session.execute(
            update(TeamSeason)
            .where(TeamSeason.season_id == season_id)
            .values(final_standing=None)
        )

    def load_run(self, season_id: int) -> LeagueRunView | None:
        row = self._session.execute(
            select(
                LeagueRun.season_id,
                LeagueRun.seed,
                LeagueRun.champion_team_season_id,
                LeagueRun.created_at,
            ).where(LeagueRun.season_id == season_id)
        ).first()
        return LeagueRunView(*row) if row is not None else None

    def load_league_series(self, season_id: int) -> list[PersistedSeries]:
        rows = self._session.execute(
            select(
                Match.id,
                Match.stage,
                Match.round,
                Match.team_season_home_id,
                Match.team_season_away_id,
                Match.winner_team_season_id,
            )
            .where(Match.season_id == season_id, Match.stage.is_not(None))
            .order_by(Match.round, Match.id)
        ).all()
        out: list[PersistedSeries] = []
        for mid, stage, rnd, home, away, winner in rows:
            game_winners = list(
                self._session.scalars(
                    select(Game.winner_team_season_id).where(Game.match_id == mid)
                )
            )
            out.append(
                PersistedSeries(
                    match_id=mid,
                    stage=stage.value,
                    round=rnd,
                    team_a_id=home,
                    team_b_id=away,
                    winner_id=winner,
                    games_a=sum(1 for w in game_winners if w == home),
                    games_b=sum(1 for w in game_winners if w == away),
                )
            )
        return out
