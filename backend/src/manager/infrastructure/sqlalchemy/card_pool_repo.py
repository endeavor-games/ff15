"""Implementação SQLAlchemy de CardPoolRepo — só player_seasons com overall."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.manager.application.ports import Card
from src.manager.domain.draft import (
    CHALLENGER_DRAFT_RARITY,
    DEFAULT_DRAFT_RARITY,
    DraftRarityConfig,
    PoolCard,
)
from src.manager.domain.entities import DraftRarityConfigModel
from src.performance.domain.entities import PlayerSeasonProfile
from src.rating.domain.entities import PlayerSeasonOverall
from src.roster.domain.entities import League, Player, Region, Season, Team, TeamSeason
from src.shared_kernel.value_objects import Role


class SqlAlchemyCardPoolRepo:
    def __init__(self, session: Session) -> None:
        self._session = session

    def pool_for_role(self, role: Role, exclude_synthetic: bool = False) -> list[PoolCard]:
        base_stmt = (
            select(
                PlayerSeasonProfile.id,
                PlayerSeasonProfile.player_id,
                PlayerSeasonOverall.overall,
            )
            .join(
                PlayerSeasonOverall,
                PlayerSeasonOverall.player_season_id == PlayerSeasonProfile.id,
            )
            .join(
                Player,
                Player.id == PlayerSeasonProfile.player_id,
            )
            .where(
                PlayerSeasonProfile.role == role,
                Player.handle != "",
                Player.handle.is_not(None),
            )
            .order_by(PlayerSeasonProfile.id)
        )
        if exclude_synthetic:
            real_cards = [
                PoolCard(player_season_id=r[0], player_id=r[1], overall=float(r[2]), role=role)
                for r in self._session.execute(
                    base_stmt.where(Player.real_name.is_not(None))
                )
            ]
            if len(real_cards) >= 5:
                return real_cards

        return [
            PoolCard(player_season_id=r[0], player_id=r[1], overall=float(r[2]), role=role)
            for r in self._session.execute(base_stmt)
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
                League.name,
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
            .join(League, League.id == Season.league_id)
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
                league=r[10],
            )
        return out

    def get_rarity_config(self, difficulty: str = "normal") -> DraftRarityConfig:
        try:
            row = self._session.get(DraftRarityConfigModel, difficulty)
            if row is not None:
                return DraftRarityConfig(
                    weight_horrivel=float(row.weight_horrivel),
                    weight_ruim=float(row.weight_ruim),
                    weight_mediano=float(row.weight_mediano),
                    weight_bom=float(row.weight_bom),
                    weight_muito_bom=float(row.weight_muito_bom),
                    weight_lendario=float(row.weight_lendario),
                )
        except Exception:
            pass
        return (
            CHALLENGER_DRAFT_RARITY
            if difficulty == "challenger"
            else DEFAULT_DRAFT_RARITY
        )

    def save_rarity_config(self, difficulty: str, config: DraftRarityConfig) -> None:
        row = self._session.get(DraftRarityConfigModel, difficulty)
        if row is None:
            row = DraftRarityConfigModel(difficulty=difficulty)
            self._session.add(row)

        row.weight_horrivel = config.weight_horrivel
        row.weight_ruim = config.weight_ruim
        row.weight_mediano = config.weight_mediano
        row.weight_bom = config.weight_bom
        row.weight_muito_bom = config.weight_muito_bom
        row.weight_lendario = config.weight_lendario
        self._session.flush()

