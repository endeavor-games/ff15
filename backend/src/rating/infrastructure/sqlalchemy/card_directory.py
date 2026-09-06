"""Implementação SQLAlchemy de CardDirectory."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.performance.domain.entities import PlayerSeasonProfile
from src.rating.application.ports import CardRef
from src.rating.domain.value_objects import AccoladeType
from src.roster.domain.entities import Award, PlayerAward, Region, Team, TeamSeason

AWARD_CODE_TO_ACCOLADE: dict[str, AccoladeType] = {
    "SPLIT_MVP": AccoladeType.SPLIT_MVP,
    "FINALS_MVP": AccoladeType.FINALS_MVP,
    "ALL_PRO_1ST": AccoladeType.ALL_PRO_1,
    "ALL_PRO_1": AccoladeType.ALL_PRO_1,
    "ALL_PRO_2ND": AccoladeType.ALL_PRO_2,
    "ALL_PRO_2": AccoladeType.ALL_PRO_2,
    "ALL_PRO_3RD": AccoladeType.ALL_PRO_3,
    "ALL_PRO_3": AccoladeType.ALL_PRO_3,
    "ROOKIE_OF_SPLIT": AccoladeType.ROOKIE,
    "ROOKIE": AccoladeType.ROOKIE,
}


class SqlAlchemyCardDirectory:
    def __init__(self, session: Session) -> None:
        self._session = session

    def _base(self):
        return (
            select(
                PlayerSeasonProfile.id,
                PlayerSeasonProfile.role,
                TeamSeason.season_id,
                Team.region_id,
                Region.code,
            )
            .join(TeamSeason, TeamSeason.id == PlayerSeasonProfile.team_season_id)
            .join(Team, Team.id == TeamSeason.team_id)
            .join(Region, Region.id == Team.region_id)
        )

    def resolve(self, player_season_id: int) -> CardRef | None:
        row = self._session.execute(
            self._base().where(PlayerSeasonProfile.id == player_season_id)
        ).first()
        if row is None:
            return None
        return CardRef(
            role=row[1], season_id=row[2], region_id=row[3], region_code=row[4]
        )

    def card_refs(self, season_id: int | None) -> list[tuple[int, CardRef]]:
        stmt = self._base().order_by(PlayerSeasonProfile.id)
        if season_id is not None:
            stmt = stmt.where(TeamSeason.season_id == season_id)
        return [
            (
                row[0],
                CardRef(
                    role=row[1],
                    season_id=row[2],
                    region_id=row[3],
                    region_code=row[4],
                ),
            )
            for row in self._session.execute(stmt)
        ]

    def source_watermark(self, season_id: int) -> datetime | None:
        return self._session.scalar(
            select(func.max(PlayerSeasonProfile.created_at))
            .join(TeamSeason, TeamSeason.id == PlayerSeasonProfile.team_season_id)
            .where(TeamSeason.season_id == season_id)
        )

    def accolades_for_cards(
        self, player_season_ids: list[int]
    ) -> dict[int, list[AccoladeType]]:
        if not player_season_ids:
            return {}

        result: dict[int, list[AccoladeType]] = {pid: [] for pid in player_season_ids}

        # 1. Colocações finais de playoff
        standing_stmt = (
            select(PlayerSeasonProfile.id, TeamSeason.final_standing)
            .join(TeamSeason, TeamSeason.id == PlayerSeasonProfile.team_season_id)
            .where(
                PlayerSeasonProfile.id.in_(player_season_ids),
                TeamSeason.final_standing.is_not(None),
            )
        )
        for ps_id, standing in self._session.execute(standing_stmt):
            if standing == 1:
                result[ps_id].append(AccoladeType.CHAMPION)
            elif standing == 2:
                result[ps_id].append(AccoladeType.RUNNER_UP)
            elif standing in (3, 4):
                result[ps_id].append(AccoladeType.SEMIFINALIST)

        # 2. Premiações individuais (MVP, All-Pro, Rookie)
        award_stmt = (
            select(PlayerSeasonProfile.id, Award.code)
            .join(TeamSeason, TeamSeason.id == PlayerSeasonProfile.team_season_id)
            .join(
                PlayerAward,
                (PlayerAward.player_id == PlayerSeasonProfile.player_id)
                & (PlayerAward.season_id == TeamSeason.season_id),
            )
            .join(Award, Award.id == PlayerAward.award_id)
            .where(PlayerSeasonProfile.id.in_(player_season_ids))
        )
        for ps_id, code in self._session.execute(award_stmt):
            acc = AWARD_CODE_TO_ACCOLADE.get(code)
            if acc and acc not in result[ps_id]:
                result[ps_id].append(acc)

        return result
