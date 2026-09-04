"""Implementação SQLAlchemy de CardOverallCacheRepo (upsert via ON CONFLICT)."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from src.rating.domain.entities import PlayerSeasonOverall


class SqlAlchemyCardOverallCacheRepo:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get(self, player_season_id: int) -> PlayerSeasonOverall | None:
        return self._session.get(PlayerSeasonOverall, player_season_id)

    def upsert(
        self,
        player_season_id: int,
        overall: float,
        cohort_size: int,
        source_watermark: datetime,
        computed_at: datetime,
    ) -> None:
        stmt = pg_insert(PlayerSeasonOverall).values(
            player_season_id=player_season_id,
            overall=overall,
            cohort_size=cohort_size,
            source_watermark=source_watermark,
            computed_at=computed_at,
        )
        stmt = stmt.on_conflict_do_update(
            index_elements=["player_season_id"],
            set_={
                "overall": stmt.excluded.overall,
                "cohort_size": stmt.excluded.cohort_size,
                "source_watermark": stmt.excluded.source_watermark,
                "computed_at": stmt.excluded.computed_at,
            },
        )
        self._session.execute(stmt)
