"""Porta de identidade jogador -> conta Riot.

Hoje implementada por um fixture curado à mão (fixture_identity.py). Riot
ID não é estável (muda por rebrand/smurf), então nenhuma tabela de mapa
próprio é criada aqui — quando a fonte real existir (Leaguepedia/Cargo,
sub-projeto E3), ela vira a única implementação trocada; nada mais no ETL
Riot muda.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class RiotIdentity:
    """riot_id no formato "gameName#tagLine". platform é o código de
    roteamento da Riot (kr, na1, euw1, br1, la1, la2, ...) — vem sempre da
    fonte de identidade, nunca derivado da nossa Region (uma region nossa
    pode conter mais de um platform Riot: ex. LTA S = CBLOL(br1) + LLA(la1/la2))."""

    riot_id: str
    platform: str


class PlayerRiotIdentityRepo(Protocol):
    def resolve(self, player_id: int) -> RiotIdentity | None: ...

    def all_known_player_ids(self) -> list[int]: ...
