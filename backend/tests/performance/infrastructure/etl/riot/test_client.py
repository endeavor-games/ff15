from __future__ import annotations

import httpx
import pytest

from src.performance.infrastructure.etl.riot.client import RiotApiAuthError, RiotApiClient
from src.performance.infrastructure.etl.riot.rate_limiter import RateLimiter


def _no_wait_limiter() -> RateLimiter:
    return RateLimiter(0.0, now=lambda: 0.0, sleep=lambda s: None)


def test_get_puuid_returns_puuid_on_200():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.host == "americas.api.riotgames.com"
        assert "by-riot-id/Faker/KR1" in str(request.url)
        assert request.headers["X-Riot-Token"] == "test-key"
        return httpx.Response(200, json={"puuid": "abc123"})

    client = RiotApiClient(
        "test-key", transport=httpx.MockTransport(handler), rate_limiter=_no_wait_limiter()
    )
    assert client.get_puuid("Faker#KR1", "na1") == "abc123"


def test_get_puuid_returns_none_on_404():
    handler = lambda request: httpx.Response(404)
    client = RiotApiClient(
        "test-key", transport=httpx.MockTransport(handler), rate_limiter=_no_wait_limiter()
    )
    assert client.get_puuid("Ghost#000", "kr") is None


def test_get_league_entries_returns_list_on_200():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.host == "kr.api.riotgames.com"
        assert "/lol/league/v4/entries/by-puuid/puuid-x" in str(request.url)
        return httpx.Response(200, json=[{"queueType": "RANKED_SOLO_5x5", "tier": "CHALLENGER"}])

    client = RiotApiClient(
        "test-key", transport=httpx.MockTransport(handler), rate_limiter=_no_wait_limiter()
    )
    entries = client.get_league_entries("puuid-x", "kr")
    assert entries[0]["tier"] == "CHALLENGER"


def test_get_league_entries_returns_empty_list_on_404():
    handler = lambda request: httpx.Response(404)
    client = RiotApiClient(
        "test-key", transport=httpx.MockTransport(handler), rate_limiter=_no_wait_limiter()
    )
    assert client.get_league_entries("puuid-x", "kr") == []


def test_get_champion_mastery_returns_list_on_200():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.host == "kr.api.riotgames.com"
        assert (
            "/lol/champion-mastery/v4/champion-masteries/by-puuid/puuid-x"
            in str(request.url)
        )
        return httpx.Response(200, json=[{"championId": 1, "championPoints": 99999}])

    client = RiotApiClient(
        "test-key", transport=httpx.MockTransport(handler), rate_limiter=_no_wait_limiter()
    )
    assert client.get_champion_mastery("puuid-x", "kr")[0]["championPoints"] == 99999


def test_get_puuid_routes_sea_platform_to_asia_regional():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.host == "asia.api.riotgames.com"
        return httpx.Response(200, json={"puuid": "vn-puuid"})

    client = RiotApiClient(
        "test-key", transport=httpx.MockTransport(handler), rate_limiter=_no_wait_limiter()
    )
    assert client.get_puuid("Someone#VN2", "vn2") == "vn-puuid"


def test_raises_auth_error_on_401():
    handler = lambda request: httpx.Response(401)
    client = RiotApiClient(
        "test-key", transport=httpx.MockTransport(handler), rate_limiter=_no_wait_limiter()
    )
    with pytest.raises(RiotApiAuthError):
        client.get_league_entries("puuid-x", "kr")


def test_raises_auth_error_on_403():
    handler = lambda request: httpx.Response(403)
    client = RiotApiClient(
        "test-key", transport=httpx.MockTransport(handler), rate_limiter=_no_wait_limiter()
    )
    with pytest.raises(RiotApiAuthError):
        client.get_champion_mastery("puuid-x", "kr")


def test_retries_on_429_then_succeeds_respecting_retry_after():
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] == 1:
            return httpx.Response(429, headers={"Retry-After": "3"})
        return httpx.Response(200, json=[])

    slept = []
    client = RiotApiClient(
        "test-key",
        transport=httpx.MockTransport(handler),
        rate_limiter=_no_wait_limiter(),
        sleep=slept.append,
    )
    result = client.get_league_entries("puuid-x", "kr")

    assert result == []
    assert calls["n"] == 2
    assert slept == [3.0]


def test_gives_up_after_three_retries_on_429():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, headers={"Retry-After": "1"})

    client = RiotApiClient(
        "test-key",
        transport=httpx.MockTransport(handler),
        rate_limiter=_no_wait_limiter(),
        sleep=lambda s: None,
    )
    with pytest.raises(httpx.HTTPStatusError):
        client.get_league_entries("puuid-x", "kr")


def test_unmapped_platform_raises_value_error_on_get_puuid():
    client = RiotApiClient("test-key", rate_limiter=_no_wait_limiter())
    with pytest.raises(ValueError):
        client.get_puuid("Someone#1", "unknown-platform")
