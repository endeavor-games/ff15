"""Entidades do bounded context 'performance' — estatísticas brutas e
agregadas. Captura a tensão entre perfil PRO e perfil SOLO QUEUE do mesmo
jogador como dois sinais distintos (ver player_seasons vs
player_soloq_snapshots no schema)."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from src.shared_kernel.value_objects import Role, DataSource


@dataclass(frozen=True)
class PlayerSeasonProfile:
    """Perfil PRO — uma linha por jogador por passagem em um time numa season."""
    id: int
    player_id: int
    team_season_id: int
    role: Role
    games_played: int
    kda: float
    cs_per_min: float
    gold_share: float
    kill_participation: float
    damage_share: float
    vision_score_per_min: float
    consistency_score: float
    source: DataSource = DataSource.LEAGUEPEDIA

    def as_metrics_dict(self) -> dict[str, float]:
        """Formato esperado pelo OverallCalculator.compute()."""
        return {
            "kda": self.kda,
            "cs_per_min": self.cs_per_min,
            "gold_share": self.gold_share,
            "kill_participation": self.kill_participation,
            "damage_share": self.damage_share,
            "vision_score_per_min": self.vision_score_per_min,
            "consistency_score": self.consistency_score,
        }


@dataclass(frozen=True)
class SoloQSnapshot:
    """Perfil SOLO QUEUE — snapshot datado, granularidade diferente do perfil pro."""
    id: int
    player_id: int
    snapshot_date: date
    server_region: str
    rank_tier: str | None = None
    lp: int | None = None
    season_id: int | None = None
    source: DataSource = DataSource.RIOT_API


@dataclass(frozen=True)
class ChampionPoolEntry:
    """Uma linha do champion pool (pro ou soloq) — usada pra derivar
    profundidade de pool, especialização vs generalismo, e arquétipo dominante."""
    champion_id: int
    games: int
    wins: int

    @property
    def winrate(self) -> float:
        return self.wins / self.games if self.games else 0.0
