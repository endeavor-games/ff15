"""Implementação SQLAlchemy de CardPoolRepo — só player_seasons com overall."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.manager.application.ports import Card
from src.manager.domain.draft import PoolCard
from src.performance.domain.entities import PlayerSeasonProfile
from src.rating.domain.entities import PlayerSeasonOverall
from src.roster.domain.entities import Player, Region, Season, Team, TeamSeason
from src.shared_kernel.value_objects import Role


class SqlAlchemyCardPoolRepo:
    def __init__(self, session: Session) -> None:
        self._session = session

    def pool_for_role(self, role: Role) -> list[PoolCard]:
        stmt = (
            select(
                PlayerSeasonProfile.id,
                PlayerSeasonProfile.player_id,
                PlayerSeasonOverall.overall,
            )
            .join(
                PlayerSeasonOverall,
                PlayerSeasonOverall.player_season_id == PlayerSeasonProfile.id,
            )
            .where(PlayerSeasonProfile.role == role)
            .order_by(PlayerSeasonProfile.id)
        )
        return [
            PoolCard(player_season_id=r[0], player_id=r[1], overall=float(r[2]), role=role)
            for r in self._session.execute(stmt)
        ]

    def cards_by_ids(self, player_season_ids: list[int]) -> dict[int, Card]:
        if not player_season_ids:
            return {}
        stmt = (
            select(
                PlayerSeasonProfile.id,
                Player.handle,
                PlayerSeasonProfile.role,
                PlayerSeasonOverall.overall,
                PlayerSeasonOverall.cohort_size,
                Team.name,
                Season.year,
                Season.split_name,
                Region.code,
                Player.country,
            )
            .join(Player, Player.id == PlayerSeasonProfile.player_id)
            .join(
                PlayerSeasonOverall,
                PlayerSeasonOverall.player_season_id == PlayerSeasonProfile.id,
            )
            .join(TeamSeason, TeamSeason.id == PlayerSeasonProfile.team_season_id)
            .join(Team, Team.id == TeamSeason.team_id)
            .join(Region, Region.id == Team.region_id)
            .join(Season, Season.id == TeamSeason.season_id)
            .where(PlayerSeasonProfile.id.in_(player_season_ids))
        )
        out: dict[int, Card] = {}
        for r in self._session.execute(stmt):
            out[r[0]] = Card(
                player_season_id=r[0],
                handle=r[1],
                role=r[2],
                overall=float(r[3]),
                cohort_size=r[4],
                team_name=r[5],
                season_year=r[6],
                season_split=r[7],
                region_code=r[8],
                country=r[9],
            )
        return out
