"""Resolve id-externo -> id interno via a tabela external_identity, criando a
entidade no miss. Uma instância por execução do ETL (uma Session).
"""
from __future__ import annotations

from collections.abc import Callable

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.shared_kernel.identity import ExternalIdentity
from src.shared_kernel.value_objects import DataSource


class ExternalIdentityResolver:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._cache: dict[tuple[DataSource, str, str], int] = {}

    def resolve(
        self,
        source: DataSource,
        external_id: str,
        entity_type: str,
        create_fn: Callable[[], int],
    ) -> int:
        key = (source, external_id, entity_type)
        if key in self._cache:
            return self._cache[key]

        existing = self._session.scalar(
            select(ExternalIdentity.entity_id).where(
                ExternalIdentity.source == source,
                ExternalIdentity.external_id == external_id,
                ExternalIdentity.entity_type == entity_type,
            )
        )
        if existing is not None:
            self._cache[key] = existing
            return existing

        entity_id = create_fn()
        self._session.add(
            ExternalIdentity(
                source=source,
                external_id=external_id,
                entity_type=entity_type,
                entity_id=entity_id,
            )
        )
        self._session.flush()
        self._cache[key] = entity_id
        return entity_id
