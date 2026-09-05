"""Cliente HTTP pra Riot API — roteamento platform/regional, rate limit,
resiliência.

Nunca lança em 404 (retorna None/lista vazia — jogador sem conta/sem rank
não deve abortar a rodada inteira). Lança RiotApiAuthError em 401/403 (key
inválida ou expirada — insistir não ajuda, quem chama decide abortar).
Retry em 429 respeitando o header Retry-After, no máx 3 tentativas."""
from __future__ import annotations

import time
from collections.abc import Callable

import httpx

from src.performance.infrastructure.etl.riot.rate_limiter import RateLimiter

# platform (Summoner-v4/League-v4/Champion-Mastery-v4) -> regional (Account-v1)
REGIONAL_BY_PLATFORM: dict[str, str] = {
    "na1": "americas", "br1": "americas", "la1": "americas", "la2": "americas",
    "oc1": "americas",  # TODO: pós-fusão OCE→NA o roteamento americas/asia é ambíguo
    "euw1": "europe", "eun1": "europe", "tr1": "europe", "ru": "europe",
    "kr": "asia", "jp1": "asia",
    # Account-v1 (regional) não tem rota "sea" — 404aria e viraria falso "conta
    # não encontrada". SEA usa o cluster "asia" no roteamento regional.
    "sg2": "asia", "th2": "asia", "tw2": "asia", "vn2": "asia",
}

_MAX_429_RETRIES = 3


class RiotApiAuthError(Exception):
    """401/403 — key inválida ou expirada. Quem chama decide abortar a rodada."""


class RiotApiClient:
    def __init__(
        self,
        api_key: str,
        *,
        transport: httpx.BaseTransport | None = None,
        rate_limiter: RateLimiter | None = None,
        timeout: float = 5.0,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._api_key = api_key
        self._client = httpx.Client(transport=transport, timeout=timeout)
        self._rate_limiter = rate_limiter or RateLimiter(1.2)
        self._sleep = sleep

    def close(self) -> None:
        self._client.close()

    def _get(self, url: str) -> httpx.Response | None:
        headers = {"X-Riot-Token": self._api_key}
        attempts = 0
        while True:
            self._rate_limiter.wait()
            resp = self._client.get(url, headers=headers)
            if resp.status_code == 404:
                return None
            if resp.status_code in (401, 403):
                raise RiotApiAuthError(
                    f"{resp.status_code} em {url} — key inválida ou expirada"
                )
            if resp.status_code == 429:
                attempts += 1
                if attempts > _MAX_429_RETRIES:
                    resp.raise_for_status()
                retry_after = float(resp.headers.get("Retry-After", "1"))
                self._sleep(retry_after)
                continue
            resp.raise_for_status()
            return resp

    def get_puuid(self, riot_id: str, platform: str) -> str | None:
        regional = REGIONAL_BY_PLATFORM.get(platform)
        if regional is None:
            raise ValueError(f"platform sem regional mapeado: {platform}")
        game_name, _, tag_line = riot_id.partition("#")
        url = (
            f"https://{regional}.api.riotgames.com/riot/account/v1/accounts/"
            f"by-riot-id/{game_name}/{tag_line}"
        )
        resp = self._get(url)
        return None if resp is None else resp.json()["puuid"]

    def get_league_entries(self, puuid: str, platform: str) -> list[dict]:
        url = f"https://{platform}.api.riotgames.com/lol/league/v4/entries/by-puuid/{puuid}"
        resp = self._get(url)
        return [] if resp is None else resp.json()

    def get_champion_mastery(self, puuid: str, platform: str) -> list[dict]:
        url = (
            f"https://{platform}.api.riotgames.com/lol/champion-mastery/v4/"
            f"champion-masteries/by-puuid/{puuid}"
        )
        resp = self._get(url)
        return [] if resp is None else resp.json()
