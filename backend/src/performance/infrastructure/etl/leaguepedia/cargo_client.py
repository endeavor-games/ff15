"""Cliente HTTP pra Cargo API do Leaguepedia (MediaWiki cargoquery).

Sem auth. Paginação interna de 500 linhas. `maxlag=5` em todo request —
MediaWiki devolve 200 + {"error": {"code": "maxlag"}} + Retry-After quando o
banco está atrás; a gente espera e re-tenta. 503/429 idem. Erro de API
(tabela/campo inválido) vira CargoApiError e propaga — insistir não ajuda.

Fonte não-comercial, CC BY-SA 3.0. Projeto não endossado pela Riot/Leaguepedia."""
from __future__ import annotations

import time
from collections.abc import Callable

import httpx

from src.performance.infrastructure.etl.rate_limiter import RateLimiter

_API_URL = "https://lol.fandom.com/api.php"
_PAGE_SIZE = 500
_MAX_PAGES = 20
_MAX_RETRIES = 3
_BACKOFF_SECONDS = 3.0
_RATELIMIT_WAIT = 60.0  # o Leaguepedia não diz quanto esperar
_USER_AGENT = "FF15-ETL/1.0 (github.com/endeavor-games/ff15; non-commercial, fan project)"


class CargoApiError(Exception):
    """Erro reportado pela API do Cargo (tabela/campo inválido, sintaxe de where)."""


def _retry_after(resp: httpx.Response, default: float) -> float:
    raw = resp.headers.get("Retry-After")
    if raw is None:
        return default
    try:
        return float(raw)
    except ValueError:
        return default


class CargoClient:
    def __init__(
        self,
        *,
        transport: httpx.BaseTransport | None = None,
        rate_limiter: RateLimiter | None = None,
        timeout: float = 10.0,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._client = httpx.Client(
            transport=transport, timeout=timeout, headers={"User-Agent": _USER_AGENT}
        )
        self._rate_limiter = rate_limiter or RateLimiter(2.0)
        self._sleep = sleep

    def close(self) -> None:
        self._client.close()

    def _get(self, params: dict[str, str]) -> dict:
        attempts = 0
        while True:
            self._rate_limiter.wait()
            resp = self._client.get(_API_URL, params=params)
            if resp.status_code == 429 or resp.status_code >= 500:
                attempts += 1
                if attempts > _MAX_RETRIES:
                    resp.raise_for_status()
                self._sleep(_retry_after(resp, _BACKOFF_SECONDS))
                continue
            resp.raise_for_status()
            data = resp.json()
            err = data.get("error")
            if err:
                if err.get("code") == "maxlag" and attempts < _MAX_RETRIES:
                    attempts += 1
                    self._sleep(_retry_after(resp, 5.0))
                    continue
                if err.get("code") == "ratelimited" and attempts < _MAX_RETRIES:
                    attempts += 1
                    self._sleep(_RATELIMIT_WAIT * attempts)
                    continue
                raise CargoApiError(err.get("info") or str(err))
            return data

    def query(
        self,
        tables: str,
        fields: str,
        *,
        where: str | None = None,
        order_by: str | None = None,
        join_on: str | None = None,
    ) -> list[dict]:
        rows: list[dict] = []
        offset = 0
        for _page in range(_MAX_PAGES):
            params: dict[str, str] = {
                "action": "cargoquery",
                "format": "json",
                "maxlag": "5",
                "tables": tables,
                "fields": fields,
                "limit": str(_PAGE_SIZE),
                "offset": str(offset),
            }
            if where:
                params["where"] = where
            if order_by:
                params["order_by"] = order_by
            if join_on:
                params["join_on"] = join_on

            data = self._get(params)
            batch = [item["title"] for item in data.get("cargoquery", [])]
            rows.extend(batch)
            if len(batch) < _PAGE_SIZE:
                return rows
            offset += _PAGE_SIZE

        raise CargoApiError(
            f"query excedeu {_MAX_PAGES} páginas ({_MAX_PAGES * _PAGE_SIZE} linhas) — "
            f"where suspeito: {where!r}"
        )

    def file_pages(self, titles: list[str]) -> dict[str, dict]:
        """URL, SHA-1, largura x altura e texto da página de cada arquivo ("File:X.png" -> {url, sha1, text}).
        Arquivo que não existe mais fica de fora."""
        found: dict[str, dict] = {}
        for i in range(0, len(titles), 50):  # limite de títulos por pedido do MediaWiki
            data = self._get({
                "action": "query",
                "format": "json",
                "maxlag": "5",
                "prop": "imageinfo|revisions",
                "iiprop": "url|sha1|size",
                "rvprop": "content",
                "rvslots": "main",
                "titles": "|".join(titles[i : i + 50]),
            })
            # O MediaWiki troca "_" por espaço no título; o mapa devolve como foi pedido.
            asked = {t.replace("_", " "): t for t in titles[i : i + 50]}
            for page in data.get("query", {}).get("pages", {}).values():
                info, revs = page.get("imageinfo"), page.get("revisions")
                if not info or not revs:
                    continue
                title = asked.get(page["title"], page["title"])
                found[title] = {
                    "url": info[0]["url"],
                    "sha1": info[0].get("sha1", ""),
                    "size": (info[0].get("width"), info[0].get("height")),
                    "text": revs[0]["slots"]["main"]["*"],
                }
        return found

    def download(self, url: str) -> bytes:
        self._rate_limiter.wait()
        resp = self._client.get(url, follow_redirects=True)
        resp.raise_for_status()
        return resp.content
