"""Bootstrap do mapa championId -> nome via Data Dragon (CDN estático, sem
rate limit). Cacheado em disco pra não rebaixar toda hora; `force_refresh`
força."""
from __future__ import annotations

import json
from pathlib import Path

import httpx

_VERSIONS_URL = "https://ddragon.leagueoflegends.com/api/versions.json"
_CHAMPION_URL_TEMPLATE = (
    "https://ddragon.leagueoflegends.com/cdn/{version}/data/en_US/champion.json"
)


def ensure_champion_map(
    data_dir: Path,
    *,
    transport: httpx.BaseTransport | None = None,
    force_refresh: bool = False,
) -> dict[int, str]:
    cache_path = data_dir / "champion_map.json"
    if cache_path.exists() and not force_refresh:
        raw: dict[str, str] = json.loads(cache_path.read_text(encoding="utf-8"))
        return {int(k): v for k, v in raw.items()}

    with httpx.Client(transport=transport) as client:
        versions = client.get(_VERSIONS_URL).raise_for_status().json()
        version = versions[0]  # a Data Dragon lista da mais recente pra mais antiga
        champion_data = (
            client.get(_CHAMPION_URL_TEMPLATE.format(version=version))
            .raise_for_status()
            .json()["data"]
        )

    champion_map = {int(entry["key"]): entry["name"] for entry in champion_data.values()}

    data_dir.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(
        json.dumps({str(k): v for k, v in champion_map.items()}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return champion_map
