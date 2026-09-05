"""Aplica um BioUpdate num player existente — UPDATE dos 4 campos de bio
(Leaguepedia é fonte de verdade, sobrescreve) + upsert da linha
external_identity LEAGUEPEDIA (uma por player, external_id = OverviewPage).
Não commita — a CLI commita."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.performance.infrastructure.etl.leaguepedia.bio import BioUpdate
from src.roster.domain.entities import Player, Region
from src.shared_kernel.identity import ExternalIdentity
from src.shared_kernel.value_objects import DataSource


class LeaguepediaBioLoader:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._region_ids: dict[str, int] = {}

    def region_id_for(self, code: str) -> int:
        if code not in self._region_ids:
            rid = self._session.scalar(select(Region.id).where(Region.code == code))
            if rid is None:
                raise ValueError(
                    f"região '{code}' não existe em regions — bug no COUNTRY_TO_REGION"
                )
            self._region_ids[code] = rid
        return self._region_ids[code]

    def apply(self, player_id: int, bio: BioUpdate, overview_page: str) -> None:
        player = self._session.get(Player, player_id)
        if player is None:
            raise ValueError(f"player {player_id} não existe")

        player.country = bio.country
        player.home_region_id = bio.home_region_id
        player.birth_year = bio.birth_year
        player.real_name = bio.real_name

        row = self._session.scalar(
            select(ExternalIdentity).where(
                ExternalIdentity.source == DataSource.LEAGUEPEDIA,
                ExternalIdentity.entity_type == "player",
                ExternalIdentity.entity_id == player_id,
            )
        )
        if row is None:
            self._session.add(
                ExternalIdentity(
                    source=DataSource.LEAGUEPEDIA,
                    external_id=overview_page,
                    entity_type="player",
                    entity_id=player_id,
                )
            )
        else:
            row.external_id = overview_page

        self._session.flush()
