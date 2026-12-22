from __future__ import annotations

import httpx
import pytest

from src.performance.infrastructure.etl.leaguepedia.cargo_client import (
    CargoApiError,
    CargoClient,
)
from src.performance.infrastructure.etl.rate_limiter import RateLimiter


def _no_wait() -> RateLimiter:
    return RateLimiter(0.0, now=lambda: 0.0, sleep=lambda s: None)


def _rows(n: int) -> list[dict]:
    return [{"title": {"OverviewPage": f"P{i}"}} for i in range(n)]


def test_query_returns_flattened_titles():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.host == "lol.fandom.com"
        assert request.url.params["action"] == "cargoquery"
        assert request.url.params["maxlag"] == "5"
        assert request.url.params["tables"] == "Players"
        return httpx.Response(200, json={"cargoquery": [
            {"title": {"OverviewPage": "Faker", "Country": "South Korea"}},
        ]})

    client = CargoClient(transport=httpx.MockTransport(handler), rate_limiter=_no_wait())
    rows = client.query("Players", "Players.OverviewPage, Players.Country")
    assert rows == [{"OverviewPage": "Faker", "Country": "South Korea"}]


def test_query_paginates_until_short_page():
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        offset = int(request.url.params["offset"])
        if offset == 0:
            return httpx.Response(200, json={"cargoquery": _rows(500)})
        return httpx.Response(200, json={"cargoquery": _rows(3)})

    client = CargoClient(transport=httpx.MockTransport(handler), rate_limiter=_no_wait())
    rows = client.query("PlayerRedirects", "PlayerRedirects.AllName")
    assert len(rows) == 503
    assert calls["n"] == 2


def test_query_raises_on_api_error():
    handler = lambda r: httpx.Response(200, json={"error": {"info": "tabela inexistente"}})
    client = CargoClient(transport=httpx.MockTransport(handler), rate_limiter=_no_wait())
    with pytest.raises(CargoApiError, match="tabela inexistente"):
        client.query("Nope", "Nope.x")


def test_query_retries_on_maxlag_error_then_succeeds():
    calls = {"n": 0}
    slept: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] == 1:
            return httpx.Response(
                200, headers={"Retry-After": "2"},
                json={"error": {"code": "maxlag", "info": "waiting for a database"}},
            )
        return httpx.Response(200, json={"cargoquery": []})

    client = CargoClient(
        transport=httpx.MockTransport(handler), rate_limiter=_no_wait(), sleep=slept.append
    )
    assert client.query("Players", "Players.OverviewPage") == []
    assert calls["n"] == 2
    assert slept == [2.0]


def test_query_retries_on_503_then_succeeds():
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] == 1:
            return httpx.Response(503, headers={"Retry-After": "1"})
        return httpx.Response(200, json={"cargoquery": []})

    client = CargoClient(
        transport=httpx.MockTransport(handler), rate_limiter=_no_wait(), sleep=lambda s: None
    )
    assert client.query("Players", "Players.OverviewPage") == []
    assert calls["n"] == 2


def test_query_gives_up_after_retries_on_persistent_503():
    handler = lambda r: httpx.Response(503, headers={"Retry-After": "1"})
    client = CargoClient(
        transport=httpx.MockTransport(handler), rate_limiter=_no_wait(), sleep=lambda s: None
    )
    with pytest.raises(httpx.HTTPStatusError):
        client.query("Players", "Players.OverviewPage")


def test_query_aborts_when_exceeding_max_pages():
    handler = lambda r: httpx.Response(200, json={"cargoquery": _rows(500)})
    client = CargoClient(transport=httpx.MockTransport(handler), rate_limiter=_no_wait())
    with pytest.raises(CargoApiError, match="páginas"):
        client.query("Players", "Players.OverviewPage")


def test_where_and_order_by_are_passed_through():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.params["where"] == 'Players.OverviewPage IN ("Faker")'
        assert request.url.params["order_by"] == "Players.OverviewPage"
        return httpx.Response(200, json={"cargoquery": []})

    client = CargoClient(transport=httpx.MockTransport(handler), rate_limiter=_no_wait())
    client.query(
        "Players", "Players.OverviewPage",
        where='Players.OverviewPage IN ("Faker")', order_by="Players.OverviewPage",
    )


def test_ratelimited_waits_and_retries():
    calls, waits = {"n": 0}, []

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] == 1:
            return httpx.Response(200, json={"error": {"code": "ratelimited", "info": "slow down"}})
        return httpx.Response(200, json={"cargoquery": []})

    client = CargoClient(
        transport=httpx.MockTransport(handler), rate_limiter=_no_wait(), sleep=waits.append
    )
    assert client.query("Players", "Players.Name") == []
    assert calls["n"] == 2 and waits and waits[0] > 0
