"""Parâmetros do dataset sintético."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SeedConfig:
    regions: tuple[str, ...] = ("LCK", "LEC", "LPL", "LTA-N", "CBLOL")  # 1 liga tier 1 por região
    seasons_per_league: int = 3          # anos 2023, 2024, 2025
    teams_per_season: int = 10           # ~= número real numa liga tier 1
    roster_churn: float = 0.20           # fração do roster que troca entre seasons
    import_rate: float = 0.15            # fração de jogadores com home_region != região de competição
    champions: int = 50
    pro_pool_size: int = 4               # campeões no pool pro por player_season
    soloq_pool_extra: int = 3            # pool soloq = pro_pool_size + este extra
    rng_seed: int = 15


DEFAULT_CONFIG = SeedConfig()
