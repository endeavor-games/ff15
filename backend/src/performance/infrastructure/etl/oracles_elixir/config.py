"""Parâmetros do ingest da Oracle's Elixir. CLI sobrescreve."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class OEConfig:
    data_dir: Path = Path("data/oracles_elixir")
    csv_pattern: str = "{year}_LoL_esports_match_data_from_OraclesElixir.csv"
    leagues: tuple[str, ...] = ("LCK",)          # nomes canônicos (allowlist)
    years: tuple[int, ...] = (2024, 2025)
    min_data_completeness: str = "complete"
