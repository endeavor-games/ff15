"""Loader do banco de dados para prêmios e colocações finais de temporada."""
from __future__ import annotations

from sqlalchemy import or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from src.roster.domain.entities import Award, PlayerAward, TeamSeason


class LeaguepediaAwardsLoader:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._awards_cache: dict[str, int] = {}

    def _get_award_id(self, code: str) -> int | None:
        if not self._awards_cache:
            rows = self._session.execute(select(Award.code, Award.id)).all()
            self._awards_cache = {code: aid for code, aid in rows}
        return self._awards_cache.get(code)

    def record_player_award(
        self, player_id: int, season_id: int, award_code: str
    ) -> bool:
        award_id = self._get_award_id(award_code)
        if not award_id:
            return False

        stmt = (
            insert(PlayerAward)
            .values(player_id=player_id, season_id=season_id, award_id=award_id)
            .on_conflict_do_nothing(
                index_elements=["player_id", "season_id", "award_id"]
            )
            # RETURNING, not rowcount: psycopg 3 reports rowcount -1 here.
            .returning(PlayerAward.player_id)
        )
        return self._session.execute(stmt).first() is not None

    def update_team_standing(
        self, team_id: int, season_id: int, place_number: int
    ) -> bool:
        # A temporada anual junta vários playoffs: fica a melhor colocação.
        stmt = (
            update(TeamSeason)
            .where(
                TeamSeason.team_id == team_id,
                TeamSeason.season_id == season_id,
                or_(
                    TeamSeason.final_standing.is_(None),
                    TeamSeason.final_standing > place_number,
                ),
            )
            .values(final_standing=place_number)
        )
        res = self._session.execute(stmt)
        return res.rowcount > 0
