"""Mapa id-externo -> id interno, usado pelo ETL de ingestão.

Tabela genérica: liga um id de fonte externa (oe:player:..., PUUID Riot,
página Leaguepedia) ao id da nossa entidade. Sem FK em entity_id — aponta pra
players, teams ou champions conforme entity_type; a invariante é garantida
pelo ETL, não pelo banco (ver TD-28).
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Index, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from src.shared_kernel.database import Base
from src.shared_kernel.sql_types import data_source_enum
from src.shared_kernel.value_objects import DataSource


class ExternalIdentity(Base):
    __tablename__ = "external_identity"
    __table_args__ = (
        UniqueConstraint(
            "source", "external_id", name="uq_external_identity_source_ext"
        ),
        Index("idx_external_identity_entity", "entity_type", "entity_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    source: Mapped[DataSource] = mapped_column(data_source_enum)
    external_id: Mapped[str] = mapped_column(String(128))
    entity_type: Mapped[str] = mapped_column(String(32))  # "player" | "team" | "champion"
    entity_id: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
