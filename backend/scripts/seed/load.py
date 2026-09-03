"""Carrega um SeedData num banco. Não faz commit — quem chama decide."""
from __future__ import annotations

from sqlalchemy import insert, text
from sqlalchemy.orm import Session

from scripts.seed.generate import SeedData
from src.competition.domain import entities as competition  # noqa: F401 (registra tabelas)
from src.performance.domain.entities import (
    Champion,
    PlayerChampionPoolPro,
    PlayerChampionPoolSoloq,
    PlayerSeasonProfile,
    SoloQSnapshot,
)
from src.roster.domain.entities import League, Player, Region, Season, Team, TeamSeason

_MODEL_BY_TABLE = {
    "regions": Region,
    "leagues": League,
    "seasons": Season,
    "teams": Team,
    "team_seasons": TeamSeason,
    "players": Player,
    "champions": Champion,
    "player_seasons": PlayerSeasonProfile,
    "player_champion_pool_pro": PlayerChampionPoolPro,
    "player_soloq_snapshots": SoloQSnapshot,
    "player_champion_pool_soloq": PlayerChampionPoolSoloq,
}

# tabelas com coluna id SERIAL cuja sequence precisa ser realinhada após
# inserts com id explícito
_SEQUENCED = [
    "regions", "leagues", "seasons", "teams", "team_seasons",
    "players", "champions", "player_seasons", "player_soloq_snapshots",
]


def load(session: Session, data: SeedData, realign_sequences: bool = True) -> None:
    for table_name, rows in data.tables_in_fk_order():
        if rows:
            session.execute(insert(_MODEL_BY_TABLE[table_name]), rows)

    if not realign_sequences:
        return

    # ATENÇÃO — acoplamento com TRUNCATE:
    # setval() NÃO participa da transação em curso da forma usual. Se a
    # sequence já existia antes da transação, o valor setado persiste mesmo
    # após um ROLLBACK. Chamar load() dentro de uma transação de teste que
    # será revertida (ver tests/conftest.py) só é seguro porque o fixture de
    # sessão faz `TRUNCATE ... RESTART IDENTITY` antes: RESTART IDENTITY
    # recria o relfilenode da sequence, e a partir daí o setval subsequente
    # passa a ser transacional (é desfeito junto no rollback).
    # Um caller que não realinha sequences (só lê, ou nunca fará insert ORM
    # sem id explícito) pode passar realign_sequences=False.
    for table_name in _SEQUENCED:
        session.execute(
            text(
                f"SELECT setval(pg_get_serial_sequence('{table_name}', 'id'), "
                f"COALESCE((SELECT MAX(id) FROM {table_name}), 1), "
                f"(SELECT MAX(id) FROM {table_name}) IS NOT NULL)"
            )
        )
