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


def load(session: Session, data: SeedData) -> None:
    for table_name, rows in data.tables_in_fk_order():
        if rows:
            session.execute(insert(_MODEL_BY_TABLE[table_name]), rows)
    for table_name in _SEQUENCED:
        session.execute(
            text(
                f"SELECT setval(pg_get_serial_sequence('{table_name}', 'id'), "
                f"(SELECT COALESCE(MAX(id), 1) FROM {table_name}))"
            )
        )
