from __future__ import annotations

import json

import httpx

from src.performance.infrastructure.etl.riot.champion_map import ensure_champion_map

_VERSIONS_BODY = ["14.18.1", "14.17.1"]
_CHAMPION_BODY = {
    "data": {
        "Ahri": {"key": "103", "name": "Ahri"},
        "Zed": {"key": "238", "name": "Zed"},
    }
}


def _handler(request: httpx.Request) -> httpx.Response:
    if "versions.json" in str(request.url):
        return httpx.Response(200, json=_VERSIONS_BODY)
    assert "14.18.1" in str(request.url)  # usa sempre a versão mais recente (índice 0)
    return httpx.Response(200, json=_CHAMPION_BODY)


def test_downloads_and_caches_when_no_cache_exists(tmp_path):
    result = ensure_champion_map(tmp_path, transport=httpx.MockTransport(_handler))

    assert result == {103: "Ahri", 238: "Zed"}
    cache_file = tmp_path / "champion_map.json"
    assert cache_file.exists()
    assert json.loads(cache_file.read_text(encoding="utf-8")) == {"103": "Ahri", "238": "Zed"}


def test_reads_from_cache_without_touching_network(tmp_path):
    cache_file = tmp_path / "champion_map.json"
    tmp_path.mkdir(parents=True, exist_ok=True)
    cache_file.write_text(json.dumps({"1": "Annie"}), encoding="utf-8")

    def failing_handler(request: httpx.Request) -> httpx.Response:
        raise AssertionError("não deveria bater na rede com cache presente")

    result = ensure_champion_map(tmp_path, transport=httpx.MockTransport(failing_handler))

    assert result == {1: "Annie"}


def test_force_refresh_ignores_existing_cache(tmp_path):
    cache_file = tmp_path / "champion_map.json"
    cache_file.write_text(json.dumps({"1": "Stale"}), encoding="utf-8")

    result = ensure_champion_map(
        tmp_path, transport=httpx.MockTransport(_handler), force_refresh=True
    )

    assert result == {103: "Ahri", 238: "Zed"}
