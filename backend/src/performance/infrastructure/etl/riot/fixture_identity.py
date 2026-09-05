"""Fonte de identidade curada à mão — implementação MVP de
PlayerRiotIdentityRepo. Troca por E3 (Leaguepedia/Cargo) quando existir; a
porta não muda.

Chave é o nosso players.id (do dataset carregado por scripts.seed ou pela
ETL da Oracle's Elixir) — edite _FIXTURE pra apontar pros jogadores que
você quer sincronizar. Fica vazio por padrão: sem isso, `--all` na CLI
não sincroniza ninguém (comportamento esperado, não é bug).
"""
from __future__ import annotations

from src.performance.infrastructure.etl.riot.identity import (
    PlayerRiotIdentityRepo,
    RiotIdentity,
)

_FIXTURE: dict[int, RiotIdentity] = {
    # player_id: RiotIdentity(riot_id="gameName#tagLine", platform="kr"),
}


class FixtureIdentityRepo(PlayerRiotIdentityRepo):
    def __init__(self, fixture: dict[int, RiotIdentity] | None = None) -> None:
        self._fixture = fixture if fixture is not None else _FIXTURE

    def resolve(self, player_id: int) -> RiotIdentity | None:
        return self._fixture.get(player_id)

    def all_known_player_ids(self) -> list[int]:
        return list(self._fixture.keys())
