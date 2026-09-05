from __future__ import annotations

from src.performance.infrastructure.etl.riot.fixture_identity import FixtureIdentityRepo
from src.performance.infrastructure.etl.riot.identity import RiotIdentity


def test_resolve_returns_none_for_unknown_player():
    repo = FixtureIdentityRepo(fixture={})
    assert repo.resolve(999) is None


def test_resolve_returns_identity_for_known_player():
    ident = RiotIdentity(riot_id="Hide on bush#KR1", platform="kr")
    repo = FixtureIdentityRepo(fixture={7: ident})
    assert repo.resolve(7) == ident


def test_all_known_player_ids_lists_fixture_keys():
    repo = FixtureIdentityRepo(fixture={7: RiotIdentity("A#1", "kr"), 12: RiotIdentity("B#2", "na1")})
    assert sorted(repo.all_known_player_ids()) == [7, 12]


def test_default_constructor_uses_empty_module_fixture_when_unset():
    # A fixture padrão do módulo começa vazia — cada projeto edita
    # fixture_identity._FIXTURE (ou injeta a sua) pra apontar pros
    # jogadores reais que quer sincronizar.
    repo = FixtureIdentityRepo()
    assert repo.all_known_player_ids() == []
