from __future__ import annotations

from datetime import date

import pytest

from src.performance.infrastructure.etl.riot.client import RiotApiAuthError
from src.performance.infrastructure.etl.riot.identity import RiotIdentity
from src.performance.infrastructure.etl.riot.puuid_cache import PuuidCache
from src.performance.infrastructure.etl.riot.service import (
    RiotSoloQService,
    SyncStatus,
)
from src.roster.domain.entities import Player

pytestmark = pytest.mark.db


def _make_player(db_session, handle: str) -> int:
    p = Player(handle=handle, real_name=None, country=None, home_region_id=None,
               birth_year=None, primary_role=None, debut_year=None)
    db_session.add(p)
    db_session.flush()
    return p.id


class _FakeIdentity:
    def __init__(self, mapping: dict[int, RiotIdentity]) -> None:
        self._mapping = mapping

    def resolve(self, player_id: int) -> RiotIdentity | None:
        return self._mapping.get(player_id)

    def all_known_player_ids(self) -> list[int]:
        return list(self._mapping.keys())


class _FakeClient:
    def __init__(self, puuid="puuid-1", league=None, mastery=None, raise_auth_error=False):
        self._puuid = puuid
        self._league = league if league is not None else []
        self._mastery = mastery if mastery is not None else []
        self._raise_auth_error = raise_auth_error
        self.get_puuid_calls = 0

    def get_puuid(self, riot_id: str, platform: str) -> str | None:
        self.get_puuid_calls += 1
        return self._puuid

    def get_league_entries(self, puuid: str, platform: str) -> list[dict]:
        if self._raise_auth_error:
            raise RiotApiAuthError("401")
        return self._league

    def get_champion_mastery(self, puuid: str, platform: str) -> list[dict]:
        return self._mastery


class _FakeLoader:
    def __init__(self) -> None:
        self.calls = []

    def upsert(self, snapshot, pool) -> None:
        self.calls.append((snapshot, pool))


def test_sync_player_skips_when_no_identity(db_session):
    service = RiotSoloQService(
        _FakeIdentity({}), _FakeClient(), {}, PuuidCache(db_session), _FakeLoader()
    )
    outcome = service.sync_player(999)
    assert outcome.status == SyncStatus.SKIPPED_NO_IDENTITY


def test_sync_player_synced_and_caches_puuid(db_session):
    player_id = _make_player(db_session, "p1")
    identity = _FakeIdentity({player_id: RiotIdentity("Faker#KR1", "kr")})
    client = _FakeClient(league=[{"queueType": "RANKED_SOLO_5x5", "tier": "CHALLENGER", "rank": "I", "leaguePoints": 900}])
    loader = _FakeLoader()

    service = RiotSoloQService(
        identity, client, {}, PuuidCache(db_session), loader, today_fn=lambda: date(2026, 9, 5)
    )
    outcome = service.sync_player(player_id)

    assert outcome.status == SyncStatus.SYNCED
    assert len(loader.calls) == 1
    assert loader.calls[0][0].rank_tier == "CHALLENGER I"
    assert client.get_puuid_calls == 1

    # segunda sincronização não bate no Account-v1 de novo — PUUID já cacheado
    service.sync_player(player_id)
    assert client.get_puuid_calls == 1


def test_sync_player_skipped_not_found_when_puuid_missing(db_session):
    player_id = _make_player(db_session, "p2")
    identity = _FakeIdentity({player_id: RiotIdentity("Ghost#000", "kr")})
    client = _FakeClient(puuid=None)

    service = RiotSoloQService(identity, client, {}, PuuidCache(db_session), _FakeLoader())
    outcome = service.sync_player(player_id)

    assert outcome.status == SyncStatus.SKIPPED_NOT_FOUND


def test_sync_player_propagates_auth_error(db_session):
    player_id = _make_player(db_session, "p3")
    identity = _FakeIdentity({player_id: RiotIdentity("Faker#KR1", "kr")})
    client = _FakeClient(raise_auth_error=True)

    service = RiotSoloQService(identity, client, {}, PuuidCache(db_session), _FakeLoader())
    with pytest.raises(RiotApiAuthError):
        service.sync_player(player_id)


def test_sync_many_stops_and_reports_partial_progress_on_auth_error(db_session):
    p1 = _make_player(db_session, "ok1")
    p2 = _make_player(db_session, "boom")
    p3 = _make_player(db_session, "never-reached")
    identity = _FakeIdentity({
        p1: RiotIdentity("A#1", "kr"), p2: RiotIdentity("B#2", "kr"), p3: RiotIdentity("C#3", "kr"),
    })

    calls = {"n": 0}

    class _SequencedClient(_FakeClient):
        def get_puuid(self, riot_id, platform):
            return f"puuid-{riot_id}"

        def get_league_entries(self, puuid, platform):
            calls["n"] += 1
            if calls["n"] == 2:
                raise RiotApiAuthError("403")
            return []

    service = RiotSoloQService(identity, _SequencedClient(), {}, PuuidCache(db_session), _FakeLoader())
    report = service.sync_many([p1, p2, p3])

    assert len(report.outcomes) == 1
    assert report.outcomes[0].status == SyncStatus.SYNCED
    assert report.aborted_reason is not None
    assert report.synced_count() == 1


def test_sync_many_isolates_non_auth_error_and_continues(db_session):
    p1 = _make_player(db_session, "keep1")
    p2 = _make_player(db_session, "explodes")
    p3 = _make_player(db_session, "keep2")
    identity = _FakeIdentity({
        p1: RiotIdentity("A#1", "kr"), p2: RiotIdentity("B#2", "kr"), p3: RiotIdentity("C#3", "kr"),
    })

    class _BoomForOneClient(_FakeClient):
        def get_puuid(self, riot_id, platform):
            return f"puuid-{riot_id}"

        def get_league_entries(self, puuid, platform):
            if puuid == "puuid-B#2":
                raise RuntimeError("boom")
            return []

    service = RiotSoloQService(
        identity, _BoomForOneClient(), {}, PuuidCache(db_session), _FakeLoader()
    )
    report = service.sync_many([p1, p2, p3])

    by_id = {o.player_id: o for o in report.outcomes}
    assert by_id[p2].status == SyncStatus.SKIPPED_ERROR
    assert by_id[p2].detail == "boom"
    assert by_id[p1].status == SyncStatus.SYNCED
    assert by_id[p3].status == SyncStatus.SYNCED
    assert report.aborted_reason is None
    assert report.synced_count() == 2
