"""Cache de PUUID sobre a tabela external_identity (E1) — reuso direto, sem
tabela nova. Sentido inverso de ExternalIdentityResolver (que resolve
id-externo -> interno criando no miss): aqui o player_id interno já é
conhecido (vem da fonte de identidade) e o que se cacheia é o PUUID
(external_id) associado a ele.

TD-E2-2: não detecta rebrand de Riot ID — se a fonte de identidade trocar o
riot_id de um player_id, o PUUID cacheado antigo continua sendo usado até a
linha ser apagada manualmente."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.shared_kernel.identity import ExternalIdentity
from src.shared_kernel.value_objects import DataSource


class PuuidCache:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get(self, player_id: int) -> str | None:
        return self._session.scalar(
            select(ExternalIdentity.external_id).where(
                ExternalIdentity.source == DataSource.RIOT_API,
                ExternalIdentity.entity_type == "player",
                ExternalIdentity.entity_id == player_id,
            )
        )

    def put(self, player_id: int, puuid: str) -> None:
        self._session.add(
            ExternalIdentity(
                source=DataSource.RIOT_API,
                external_id=puuid,
                entity_type="player",
                entity_id=player_id,
            )
        )
        self._session.flush()
