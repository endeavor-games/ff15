"""Implementação SQLAlchemy de OverallCacheRepo (upsert via ON CONFLICT)."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from src.rating.domain.entities import TeamSeasonOverall


class SqlAlchemyOverallCacheRepo:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get(self, team_season_id: int) -> TeamSeasonOverall | None:
        return self._session.get(TeamSeasonOverall, team_season_id)

    def upsert(
        self,
        team_season_id: int,
        geral: float,
        role_overalls: dict[str, float],
        source_watermark: datetime,
        computed_at: datetime,
    ) -> None:
        stmt = pg_insert(TeamSeasonOverall).values(
            team_season_id=team_season_id,
            geral=geral,
            role_overalls=role_overalls,
            source_watermark=source_watermark,
            computed_at=computed_at,
        )
        stmt = stmt.on_conflict_do_update(
            index_elements=["team_season_id"],
            set_={
                "geral": stmt.excluded.geral,
                "role_overalls": stmt.excluded.role_overalls,
                "source_watermark": stmt.excluded.source_watermark,
                "computed_at": stmt.excluded.computed_at,
            },
        )
        self._session.execute(stmt)
