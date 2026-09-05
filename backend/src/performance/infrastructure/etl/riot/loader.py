"""Upsert de um SnapshotDraft + pool de campeões, respeitando o
UniqueConstraint(player_id, snapshot_date). Não commita.

Rodar de novo no mesmo dia: ON CONFLICT atualiza o snapshot; o pool antigo
daquele snapshot é apagado e reinserido — mesmo padrão de DELETE do
recorte + re-INSERT usado por OracleElixirLoader."""
from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from src.performance.domain.entities import Champion, PlayerChampionPoolSoloq, SoloQSnapshot
from src.performance.infrastructure.etl.oracles_elixir.champion_class import get_class
from src.performance.infrastructure.etl.riot.service import PoolEntryDraft, SnapshotDraft


class RiotSoloQLoader:
    def __init__(self, session: Session) -> None:
        self._session = session

    def _get_or_create_champion_id(self, name: str) -> int:
        existing = self._session.scalar(select(Champion.id).where(Champion.name == name))
        if existing is not None:
            return existing
        champion = Champion(name=name, primary_class=get_class(name), release_year=None)
        self._session.add(champion)
        self._session.flush()
        return champion.id

    def upsert(self, snapshot: SnapshotDraft, pool: list[PoolEntryDraft]) -> None:
        stmt = pg_insert(SoloQSnapshot).values(
            player_id=snapshot.player_id,
            snapshot_date=snapshot.snapshot_date,
            server_region=snapshot.server_region,
            rank_tier=snapshot.rank_tier,
            lp=snapshot.lp,
        )
        stmt = stmt.on_conflict_do_update(
            index_elements=["player_id", "snapshot_date"],
            set_={
                "server_region": stmt.excluded.server_region,
                "rank_tier": stmt.excluded.rank_tier,
                "lp": stmt.excluded.lp,
            },
        ).returning(SoloQSnapshot.id)
        snapshot_id = self._session.execute(stmt).scalar_one()

        self._session.execute(
            delete(PlayerChampionPoolSoloq).where(
                PlayerChampionPoolSoloq.player_soloq_snapshot_id == snapshot_id
            )
        )
        for entry in pool:
            champion_id = self._get_or_create_champion_id(entry.champion_name)
            self._session.add(
                PlayerChampionPoolSoloq(
                    player_soloq_snapshot_id=snapshot_id,
                    champion_id=champion_id,
                    mastery_points=entry.mastery_points,
                )
            )
        self._session.flush()
