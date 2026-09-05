# E3a — ETL Leaguepedia/Cargo (bio de jogador) — Plano de Implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development para executar tarefa a tarefa. Steps usam checkbox (`- [ ]`).

**Goal:** Preencher `country`, `home_region_id`, `birth_year`, `real_name` dos `players` criados pelo E1, a partir da tabela Cargo `Players` do Leaguepedia. Só `UPDATE`. Idempotente.

**Architecture:** Contexto `performance`, `src/performance/infrastructure/etl/leaguepedia/`. `CargoClient` (HTTP + paginação + resiliência, reusa `RateLimiter` promovido pra `etl/`) → `fetch_redirect_map` (aliases → página canônica) → `LeaguepediaBioService` (resolve página por player via override/redirect, batch-fetch `Players`, deriva região, chama loader) → `LeaguepediaBioLoader` (`UPDATE players` + upsert `external_identity`). CLI commita. Funções puras (`parse_birth_year`, `build_bio_update`, `derive_region`) sem I/O.

**Tech Stack:** Python 3.12, SQLAlchemy 2.0, httpx, pytest. Cargo API (MediaWiki, sem auth).

**Spec:** `docs/superpowers/specs/2026-09-05-etl-leaguepedia-bio-design.md`

## Global Constraints

- Python 3.12, `from __future__ import annotations` em todo arquivo novo.
- `ruff check .` limpo (config em `backend/pyproject.toml`; escopo F/E4/E7/E9/I/UP).
- `CargoClient` e as funções puras de `bio.py`/`region_map.py` nunca importam SQLAlchemy; `RateLimiter` e as funções puras nunca importam httpx.
- `service.py` e `loader.py` **nunca** commitam — a CLI commita.
- `external_identity` reusada. Sem tabela nova, sem migration.
- Nenhum teste faz chamada de rede real — todo request Cargo via `httpx.MockTransport`.
- Cargo: sem chave, sem `Settings` novo. `maxlag=5` em todo request.
- Nenhuma mudança em M1/M2/M3/E1/E2 além de: mover `rate_limiter.py` (Task 1), o fix de 1 linha do `ChemistryCalculator` (Task 9), e os docs (Task 8).
- Atribuição Leaguepedia CC BY-SA 3.0 na docstring da CLI e no README.
- `python -m pytest` / `python -m alembic` (binários não estão no PATH). Postgres `ff15-db-1` de pé pros testes `@pytest.mark.db`.

---

## File Structure

**Refactor (Task 1):**
- Move `backend/src/performance/infrastructure/etl/riot/rate_limiter.py` → `backend/src/performance/infrastructure/etl/rate_limiter.py`
- Move `backend/tests/performance/infrastructure/etl/riot/test_rate_limiter.py` → `backend/tests/performance/infrastructure/etl/test_rate_limiter.py`
- Edita imports: `riot/client.py`, `tests/.../riot/test_client.py`

**Novos — `backend/src/performance/infrastructure/etl/leaguepedia/`:**
- `__init__.py` (vazio)
- `cargo_client.py` — `CargoClient`, `CargoApiError`
- `redirects.py` — `fetch_redirect_map`
- `region_map.py` — `COUNTRY_TO_REGION`, `derive_region`
- `overrides.py` — `load_overrides`
- `overrides.json` — `{}` (commitado)
- `bio.py` — `BioUpdate`, `parse_birth_year`, `build_bio_update`
- `loader.py` — `LeaguepediaBioLoader`
- `service.py` — `LeaguepediaBioService`, `BioSyncReport`

**Novos — `backend/scripts/etl_leaguepedia_bio/`:**
- `__init__.py` (vazio)
- `__main__.py` — `main(argv)`

**Testes — `backend/tests/performance/infrastructure/etl/leaguepedia/`:**
- `__init__.py`, `test_cargo_client.py`, `test_redirects.py`, `test_region_map.py`, `test_overrides.py`, `test_bio.py`, `test_loader.py`, `test_service.py`
- `backend/tests/scripts/test_etl_leaguepedia_bio_argparse.py`, `backend/tests/scripts/test_etl_leaguepedia_bio.py`
- `backend/tests/simulation/test_chemistry.py` (Task 9 adiciona 1 teste)

**Docs (Task 8):** `docs/TECH_DEBT.md`, `CLAUDE.md`, `README.md`

---

## Task 1: Promove `RateLimiter` pra `etl/` compartilhado

**Files:**
- Move: `backend/src/performance/infrastructure/etl/riot/rate_limiter.py` → `backend/src/performance/infrastructure/etl/rate_limiter.py`
- Move: `backend/tests/performance/infrastructure/etl/riot/test_rate_limiter.py` → `backend/tests/performance/infrastructure/etl/test_rate_limiter.py`
- Modify: `backend/src/performance/infrastructure/etl/riot/client.py` (1 import)
- Modify: `backend/tests/performance/infrastructure/etl/riot/test_client.py` (1 import)

**Interfaces:**
- Produces: `from src.performance.infrastructure.etl.rate_limiter import RateLimiter` — `RateLimiter(min_interval_seconds: float, *, now=time.monotonic, sleep=time.sleep)` com `wait() -> None`. Consumido pela Task 2 (`CargoClient`) e pelo `riot/client.py` já existente.

- [ ] **Step 1: Mover os dois arquivos**

```bash
cd backend
git mv src/performance/infrastructure/etl/riot/rate_limiter.py src/performance/infrastructure/etl/rate_limiter.py
git mv tests/performance/infrastructure/etl/riot/test_rate_limiter.py tests/performance/infrastructure/etl/test_rate_limiter.py
```

O conteúdo dos dois arquivos não muda.

- [ ] **Step 2: Corrigir o import no test movido**

Em `backend/tests/performance/infrastructure/etl/test_rate_limiter.py`, linha ~5:

```python
from src.performance.infrastructure.etl.rate_limiter import RateLimiter
```

(era `...etl.riot.rate_limiter`)

- [ ] **Step 3: Corrigir o import em `riot/client.py`**

Em `backend/src/performance/infrastructure/etl/riot/client.py`, linha ~16:

```python
from src.performance.infrastructure.etl.rate_limiter import RateLimiter
```

- [ ] **Step 4: Corrigir o import em `riot/test_client.py`**

Em `backend/tests/performance/infrastructure/etl/riot/test_client.py`, linha ~7:

```python
from src.performance.infrastructure.etl.rate_limiter import RateLimiter
```

- [ ] **Step 5: Rodar os testes afetados + ruff**

```bash
cd backend
python -m pytest tests/performance/infrastructure/etl/test_rate_limiter.py tests/performance/infrastructure/etl/riot/test_client.py -v
python -m ruff check .
```

Expected: todos passam (3 + 10), ruff limpo.

- [ ] **Step 6: Commit**

```bash
git add -A
git commit -m "refactor(performance): promove RateLimiter pra etl/ compartilhado (E3a, resolve parte do TD-E2-6)"
```

---

## Task 2: `CargoClient`

**Files:**
- Create: `backend/src/performance/infrastructure/etl/leaguepedia/__init__.py` (vazio)
- Create: `backend/src/performance/infrastructure/etl/leaguepedia/cargo_client.py`
- Create: `backend/tests/performance/infrastructure/etl/leaguepedia/__init__.py` (vazio)
- Create: `backend/tests/performance/infrastructure/etl/leaguepedia/test_cargo_client.py`

**Interfaces:**
- Consumes: `RateLimiter` (Task 1).
- Produces: `CargoApiError(Exception)`; `CargoClient(*, transport=None, rate_limiter=None, timeout=10.0, sleep=time.sleep)` com `query(tables: str, fields: str, *, where: str | None = None, order_by: str | None = None) -> list[dict]` e `close() -> None`. Consumido por `fetch_redirect_map` (Task 3) e `LeaguepediaBioService` (Task 7).

- [ ] **Step 1: Escrever os testes**

Crie `backend/tests/performance/infrastructure/etl/leaguepedia/__init__.py` (vazio) e `backend/tests/performance/infrastructure/etl/leaguepedia/test_cargo_client.py`:

```python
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
```

- [ ] **Step 2: Rodar e confirmar falha**

```bash
cd backend
python -m pytest tests/performance/infrastructure/etl/leaguepedia/test_cargo_client.py -v
```

Expected: FAIL com `ModuleNotFoundError`.

- [ ] **Step 3: Implementar**

Crie `backend/src/performance/infrastructure/etl/leaguepedia/__init__.py` (vazio) e `backend/src/performance/infrastructure/etl/leaguepedia/cargo_client.py`:

```python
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
        self._client = httpx.Client(transport=transport, timeout=timeout)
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
                raise CargoApiError(err.get("info") or str(err))
            return data

    def query(
        self,
        tables: str,
        fields: str,
        *,
        where: str | None = None,
        order_by: str | None = None,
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
```

- [ ] **Step 4: Rodar e confirmar sucesso**

```bash
cd backend
python -m pytest tests/performance/infrastructure/etl/leaguepedia/test_cargo_client.py -v
```

Expected: 8 PASS.

- [ ] **Step 5: Commit**

```bash
git add src/performance/infrastructure/etl/leaguepedia/ tests/performance/infrastructure/etl/leaguepedia/
git commit -m "feat(performance): CargoClient — HTTP pro Leaguepedia Cargo API (E3a)"
```

---

## Task 3: `fetch_redirect_map`

**Files:**
- Create: `backend/src/performance/infrastructure/etl/leaguepedia/redirects.py`
- Create: `backend/tests/performance/infrastructure/etl/leaguepedia/test_redirects.py`

**Interfaces:**
- Consumes: `CargoClient.query` (Task 2).
- Produces: `fetch_redirect_map(client) -> dict[str, str]` — `{AllName.lower(): OverviewPage}`. Aliases que resolvem pra >1 página são omitidos. Consumido por `LeaguepediaBioService` (Task 7) e pela CLI (Task 8).

- [ ] **Step 1: Escrever os testes**

Crie `backend/tests/performance/infrastructure/etl/leaguepedia/test_redirects.py`:

```python
from __future__ import annotations

from src.performance.infrastructure.etl.leaguepedia.redirects import fetch_redirect_map


class _FakeClient:
    def __init__(self, rows: list[dict]) -> None:
        self._rows = rows
        self.calls: list[tuple] = []

    def query(self, tables, fields, *, where=None, order_by=None):
        self.calls.append((tables, fields, where))
        return self._rows


def test_builds_lowercased_alias_to_page_map():
    client = _FakeClient([
        {"AllName": "Faker", "OverviewPage": "Faker"},
        {"AllName": "GoraeG4", "OverviewPage": "Faker"},
        {"AllName": "ShowMaker", "OverviewPage": "ShowMaker"},
    ])
    result = fetch_redirect_map(client)
    assert result == {"faker": "Faker", "goraeg4": "Faker", "showmaker": "ShowMaker"}


def test_drops_ambiguous_alias_pointing_to_two_pages():
    client = _FakeClient([
        {"AllName": "Bao", "OverviewPage": "Bao (Wang Liu-Yi)"},
        {"AllName": "Bao", "OverviewPage": "Bao (Zhang Zhuo)"},
        {"AllName": "Corejj", "OverviewPage": "CoreJJ"},
    ])
    result = fetch_redirect_map(client)
    assert "bao" not in result
    assert result == {"corejj": "CoreJJ"}


def test_skips_rows_with_empty_fields():
    client = _FakeClient([
        {"AllName": "", "OverviewPage": "X"},
        {"AllName": "Y", "OverviewPage": ""},
        {"AllName": "  Zeus  ", "OverviewPage": " Zeus (Choi Woo-je) "},
    ])
    result = fetch_redirect_map(client)
    assert result == {"zeus": "Zeus (Choi Woo-je)"}


def test_queries_playerredirects_table():
    client = _FakeClient([])
    fetch_redirect_map(client)
    assert client.calls[0][0] == "PlayerRedirects"
```

- [ ] **Step 2: Rodar e confirmar falha**

```bash
cd backend
python -m pytest tests/performance/infrastructure/etl/leaguepedia/test_redirects.py -v
```

Expected: FAIL com `ModuleNotFoundError`.

- [ ] **Step 3: Implementar**

Crie `backend/src/performance/infrastructure/etl/leaguepedia/redirects.py`:

```python
"""Mapa alias -> página canônica do Leaguepedia, via a tabela Cargo
PlayerRedirects (todo nome/handle que já foi usado -> OverviewPage atual).
Aliases ambíguos (mesmo texto, 2 jogadores diferentes — ex: "Bao") são
omitidos; esses casos precisam de override manual."""
from __future__ import annotations

from typing import Protocol


class _Client(Protocol):
    def query(
        self, tables: str, fields: str, *, where: str | None = None, order_by: str | None = None
    ) -> list[dict]: ...


def fetch_redirect_map(client: _Client) -> dict[str, str]:
    rows = client.query(
        "PlayerRedirects",
        "PlayerRedirects.AllName, PlayerRedirects.OverviewPage",
    )
    resolved: dict[str, str] = {}
    ambiguous: set[str] = set()
    for row in rows:
        alias = (row.get("AllName") or "").strip().lower()
        page = (row.get("OverviewPage") or "").strip()
        if not alias or not page:
            continue
        if alias in resolved and resolved[alias] != page:
            ambiguous.add(alias)
        else:
            resolved[alias] = page
    for alias in ambiguous:
        resolved.pop(alias, None)
    return resolved
```

- [ ] **Step 4: Rodar e confirmar sucesso**

```bash
cd backend
python -m pytest tests/performance/infrastructure/etl/leaguepedia/test_redirects.py -v
```

Expected: 4 PASS.

- [ ] **Step 5: Commit**

```bash
git add src/performance/infrastructure/etl/leaguepedia/redirects.py tests/performance/infrastructure/etl/leaguepedia/test_redirects.py
git commit -m "feat(performance): fetch_redirect_map — aliases Leaguepedia -> página canônica (E3a)"
```

---

## Task 4: `region_map` + `overrides`

**Files:**
- Create: `backend/src/performance/infrastructure/etl/leaguepedia/region_map.py`
- Create: `backend/src/performance/infrastructure/etl/leaguepedia/overrides.py`
- Create: `backend/src/performance/infrastructure/etl/leaguepedia/overrides.json`
- Create: `backend/tests/performance/infrastructure/etl/leaguepedia/test_region_map.py`
- Create: `backend/tests/performance/infrastructure/etl/leaguepedia/test_overrides.py`

**Interfaces:**
- Produces: `COUNTRY_TO_REGION: dict[str, str]`; `derive_region(country: str | None) -> str | None` (devolve um dos códigos KR/CN/EU/NA/SA/AP/VN ou None). `load_overrides(path: Path | None = None) -> dict[str, str]` (chaves lower-case: `str(player_id)` ou `handle`). Consumido por `LeaguepediaBioService` (Task 7) e CLI (Task 8).

- [ ] **Step 1: Escrever os testes**

Crie `backend/tests/performance/infrastructure/etl/leaguepedia/test_region_map.py`:

```python
from __future__ import annotations

import pytest

from src.performance.infrastructure.etl.leaguepedia.region_map import (
    COUNTRY_TO_REGION,
    derive_region,
)


@pytest.mark.parametrize("country,code", [
    ("South Korea", "KR"),
    ("China", "CN"),
    ("Denmark", "EU"),
    ("United States", "NA"),
    ("Brazil", "SA"),
    ("Vietnam", "VN"),
    ("Japan", "AP"),
])
def test_known_countries_map_to_region(country, code):
    assert derive_region(country) == code


def test_unknown_country_returns_none():
    assert derive_region("Kazakhstan") is None


def test_none_and_empty_return_none():
    assert derive_region(None) is None
    assert derive_region("") is None
    assert derive_region("   ") is None


def test_whitespace_is_trimmed():
    assert derive_region("  South Korea  ") == "KR"


def test_every_mapped_code_is_one_of_the_seven_seeded_regions():
    assert set(COUNTRY_TO_REGION.values()) <= {"KR", "CN", "EU", "NA", "SA", "AP", "VN"}
```

Crie `backend/tests/performance/infrastructure/etl/leaguepedia/test_overrides.py`:

```python
from __future__ import annotations

import json

from src.performance.infrastructure.etl.leaguepedia.overrides import load_overrides


def test_loads_default_overrides_json_as_dict():
    result = load_overrides()
    assert isinstance(result, dict)


def test_loads_from_given_path_and_lowercases_keys(tmp_path):
    p = tmp_path / "ov.json"
    p.write_text(json.dumps({"42": "Faker", "ShowMaker": "ShowMaker"}), encoding="utf-8")
    result = load_overrides(p)
    assert result == {"42": "Faker", "showmaker": "ShowMaker"}


def test_missing_file_returns_empty_dict(tmp_path):
    assert load_overrides(tmp_path / "nope.json") == {}
```

- [ ] **Step 2: Rodar e confirmar falha**

```bash
cd backend
python -m pytest tests/performance/infrastructure/etl/leaguepedia/test_region_map.py tests/performance/infrastructure/etl/leaguepedia/test_overrides.py -v
```

Expected: FAIL com `ModuleNotFoundError`.

- [ ] **Step 3: Implementar `region_map.py`**

Crie `backend/src/performance/infrastructure/etl/leaguepedia/region_map.py`:

```python
"""Nacionalidade (Cargo Players.Country) -> código de região de origem.
Só produz os 7 códigos que já existem em `regions` (KR/CN/EU/NA/SA/AP/VN);
país fora do mapa -> None (o loader deixa home_region_id NULL e reporta).

Curado à mão (TD-E3a-1). Buckets seguem o mapa de liga do E1
(league_map.py): LLA/Mexico caem em SA; TR/EU-nordic em EU; PCS/LJL em AP."""
from __future__ import annotations

COUNTRY_TO_REGION: dict[str, str] = {
    "South Korea": "KR",
    "China": "CN",
    "Hong Kong": "CN",
    "Taiwan": "CN",
    "Macau": "CN",
    "Denmark": "EU",
    "Sweden": "EU",
    "Norway": "EU",
    "Finland": "EU",
    "Germany": "EU",
    "France": "EU",
    "Spain": "EU",
    "Portugal": "EU",
    "Italy": "EU",
    "Netherlands": "EU",
    "Belgium": "EU",
    "United Kingdom": "EU",
    "Poland": "EU",
    "Czech Republic": "EU",
    "Slovakia": "EU",
    "Slovenia": "EU",
    "Croatia": "EU",
    "Serbia": "EU",
    "Bulgaria": "EU",
    "Romania": "EU",
    "Greece": "EU",
    "Turkey": "EU",
    "Russia": "EU",
    "Ukraine": "EU",
    "United States": "NA",
    "Canada": "NA",
    "Brazil": "SA",
    "Argentina": "SA",
    "Chile": "SA",
    "Peru": "SA",
    "Uruguay": "SA",
    "Colombia": "SA",
    "Mexico": "SA",
    "Vietnam": "VN",
    "Japan": "AP",
    "Philippines": "AP",
    "Australia": "AP",
    "New Zealand": "AP",
    "Thailand": "AP",
    "Singapore": "AP",
    "Malaysia": "AP",
    "Indonesia": "AP",
}


def derive_region(country: str | None) -> str | None:
    if not country:
        return None
    return COUNTRY_TO_REGION.get(country.strip())
```

- [ ] **Step 4: Implementar `overrides.py` + `overrides.json`**

Crie `backend/src/performance/infrastructure/etl/leaguepedia/overrides.json`:

```json
{}
```

Crie `backend/src/performance/infrastructure/etl/leaguepedia/overrides.py`:

```python
"""Override manual do match player -> página Leaguepedia. Chave é
str(player_id) OU handle (case-insensitive); valor é a OverviewPage exata.
Cobre colisões de nome e jogadores que o PlayerRedirects não resolve
(TD-E3a-2). Editado à mão a partir do relatório `unmatched` da CLI."""
from __future__ import annotations

import json
from pathlib import Path

_DEFAULT_PATH = Path(__file__).with_name("overrides.json")


def load_overrides(path: Path | None = None) -> dict[str, str]:
    target = path or _DEFAULT_PATH
    if not target.exists():
        return {}
    raw: dict[str, str] = json.loads(target.read_text(encoding="utf-8"))
    return {str(k).strip().lower(): v for k, v in raw.items()}
```

Nota: `str(player_id)` como chave já é dígito, `.lower()` é no-op nele — seguro.

- [ ] **Step 5: Rodar e confirmar sucesso**

```bash
cd backend
python -m pytest tests/performance/infrastructure/etl/leaguepedia/test_region_map.py tests/performance/infrastructure/etl/leaguepedia/test_overrides.py -v
```

Expected: 9 + 3 PASS.

- [ ] **Step 6: Commit**

```bash
git add src/performance/infrastructure/etl/leaguepedia/region_map.py \
        src/performance/infrastructure/etl/leaguepedia/overrides.py \
        src/performance/infrastructure/etl/leaguepedia/overrides.json \
        tests/performance/infrastructure/etl/leaguepedia/test_region_map.py \
        tests/performance/infrastructure/etl/leaguepedia/test_overrides.py
git commit -m "feat(performance): COUNTRY_TO_REGION + overrides do match Leaguepedia (E3a)"
```

---

## Task 5: `bio.py` (funções puras)

**Files:**
- Create: `backend/src/performance/infrastructure/etl/leaguepedia/bio.py`
- Create: `backend/tests/performance/infrastructure/etl/leaguepedia/test_bio.py`

**Interfaces:**
- Produces: `BioUpdate` (frozen dataclass: `country: str | None`, `home_region_id: int | None`, `birth_year: int | None`, `real_name: str | None`); `parse_birth_year(birthdate: str | None) -> int | None`; `build_bio_update(cargo_row: dict, region_id: int | None) -> BioUpdate`. Consumido por `LeaguepediaBioLoader` (Task 6) e `LeaguepediaBioService` (Task 7).

- [ ] **Step 1: Escrever os testes**

Crie `backend/tests/performance/infrastructure/etl/leaguepedia/test_bio.py`:

```python
from __future__ import annotations

import pytest

from src.performance.infrastructure.etl.leaguepedia.bio import (
    BioUpdate,
    build_bio_update,
    parse_birth_year,
)


@pytest.mark.parametrize("raw,expected", [
    ("1996-05-07", 1996),
    ("2005-01-01", 2005),
    ("1998", 1998),
    ("2000-00-00", 2000),
    ("", None),
    (None, None),
    ("   ", None),
    ("lixo", None),
    ("1975-01-01", None),   # antes de 1980 — implausível
    ("2020-01-01", None),   # depois de 2015 — implausível
])
def test_parse_birth_year(raw, expected):
    assert parse_birth_year(raw) == expected


def test_build_bio_update_full_row():
    row = {"OverviewPage": "Faker", "Name": "Lee Sang-hyeok",
           "Country": "South Korea", "Birthdate": "1996-05-07"}
    bio = build_bio_update(row, region_id=1)
    assert bio == BioUpdate(country="South Korea", home_region_id=1,
                            birth_year=1996, real_name="Lee Sang-hyeok")


def test_build_bio_update_empty_fields_become_none():
    row = {"OverviewPage": "X", "Name": "  ", "Country": "", "Birthdate": ""}
    bio = build_bio_update(row, region_id=None)
    assert bio == BioUpdate(country=None, home_region_id=None,
                            birth_year=None, real_name=None)


def test_build_bio_update_trims_strings():
    row = {"Name": "  Kim Gimoon  ", "Country": "  South Korea  ", "Birthdate": "2001-03-03"}
    bio = build_bio_update(row, region_id=2)
    assert bio.real_name == "Kim Gimoon"
    assert bio.country == "South Korea"


def test_bio_update_is_frozen():
    bio = BioUpdate(country=None, home_region_id=None, birth_year=None, real_name=None)
    with pytest.raises(Exception):
        bio.country = "X"  # type: ignore[misc]
```

- [ ] **Step 2: Rodar e confirmar falha**

```bash
cd backend
python -m pytest tests/performance/infrastructure/etl/leaguepedia/test_bio.py -v
```

Expected: FAIL com `ModuleNotFoundError`.

- [ ] **Step 3: Implementar**

Crie `backend/src/performance/infrastructure/etl/leaguepedia/bio.py`:

```python
"""Mapeamento puro Cargo Players.row -> BioUpdate. Sem httpx, sem SQLAlchemy."""
from __future__ import annotations

import re
from dataclasses import dataclass

_YEAR_RE = re.compile(r"^(\d{4})")
_MIN_YEAR = 1980
_MAX_YEAR = 2015


@dataclass(frozen=True)
class BioUpdate:
    country: str | None
    home_region_id: int | None
    birth_year: int | None
    real_name: str | None


def parse_birth_year(birthdate: str | None) -> int | None:
    if not birthdate:
        return None
    match = _YEAR_RE.match(birthdate.strip())
    if match is None:
        return None
    year = int(match.group(1))
    return year if _MIN_YEAR <= year <= _MAX_YEAR else None


def _clean(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    stripped = value.strip()
    return stripped or None


def build_bio_update(cargo_row: dict, region_id: int | None) -> BioUpdate:
    return BioUpdate(
        country=_clean(cargo_row.get("Country")),
        home_region_id=region_id,
        birth_year=parse_birth_year(cargo_row.get("Birthdate")),
        real_name=_clean(cargo_row.get("Name")),
    )
```

- [ ] **Step 4: Rodar e confirmar sucesso**

```bash
cd backend
python -m pytest tests/performance/infrastructure/etl/leaguepedia/test_bio.py -v
```

Expected: 16 PASS.

- [ ] **Step 5: Commit**

```bash
git add src/performance/infrastructure/etl/leaguepedia/bio.py tests/performance/infrastructure/etl/leaguepedia/test_bio.py
git commit -m "feat(performance): bio.py — parse puro Cargo row -> BioUpdate (E3a)"
```

---

## Task 6: `LeaguepediaBioLoader`

**Files:**
- Create: `backend/src/performance/infrastructure/etl/leaguepedia/loader.py`
- Create: `backend/tests/performance/infrastructure/etl/leaguepedia/test_loader.py`

**Interfaces:**
- Consumes: `BioUpdate` (Task 5); `Player`, `Region` (`src/roster/domain/entities.py`); `ExternalIdentity` (`src/shared_kernel/identity.py`); `DataSource.LEAGUEPEDIA` (`src/shared_kernel/value_objects.py`).
- Produces: `LeaguepediaBioLoader(session)` com `apply(player_id: int, bio: BioUpdate, overview_page: str) -> None` e `region_id_for(code: str) -> int`. Não commita. Consumido por `LeaguepediaBioService` (Task 7).

- [ ] **Step 1: Escrever os testes**

Crie `backend/tests/performance/infrastructure/etl/leaguepedia/test_loader.py`:

```python
from __future__ import annotations

import pytest
from sqlalchemy import select

from src.performance.infrastructure.etl.leaguepedia.bio import BioUpdate
from src.performance.infrastructure.etl.leaguepedia.loader import LeaguepediaBioLoader
from src.roster.domain.entities import Player, Region
from src.shared_kernel.identity import ExternalIdentity
from src.shared_kernel.value_objects import DataSource

pytestmark = pytest.mark.db


def _player(db_session, handle: str) -> int:
    p = Player(handle=handle, real_name=None, country=None, home_region_id=None,
               birth_year=None, primary_role=None, debut_year=None)
    db_session.add(p)
    db_session.flush()
    return p.id


def _region(db_session, code: str) -> int:
    r = Region(name=code, code=code)
    db_session.add(r)
    db_session.flush()
    return r.id


def test_apply_updates_the_four_bio_fields(db_session):
    kr = _region(db_session, "KR")
    pid = _player(db_session, "Faker")
    loader = LeaguepediaBioLoader(db_session)

    loader.apply(pid, BioUpdate("South Korea", kr, 1996, "Lee Sang-hyeok"), "Faker")
    db_session.flush()

    p = db_session.get(Player, pid)
    assert p.country == "South Korea"
    assert p.home_region_id == kr
    assert p.birth_year == 1996
    assert p.real_name == "Lee Sang-hyeok"


def test_apply_writes_leaguepedia_external_identity(db_session):
    pid = _player(db_session, "Zeus")
    loader = LeaguepediaBioLoader(db_session)
    loader.apply(pid, BioUpdate(None, None, None, None), "Zeus (Choi Woo-je)")
    db_session.flush()

    row = db_session.scalar(
        select(ExternalIdentity).where(
            ExternalIdentity.source == DataSource.LEAGUEPEDIA,
            ExternalIdentity.entity_id == pid,
        )
    )
    assert row.entity_type == "player"
    assert row.external_id == "Zeus (Choi Woo-je)"


def test_apply_is_idempotent_and_updates_page_on_rerun(db_session):
    pid = _player(db_session, "Chovy")
    loader = LeaguepediaBioLoader(db_session)
    loader.apply(pid, BioUpdate("South Korea", None, 2001, "Jeong Ji-hoon"), "Chovy")
    db_session.flush()
    loader.apply(pid, BioUpdate("South Korea", None, 2001, "Jeong Ji-hoon"), "Chovy (Jeong Ji-hoon)")
    db_session.flush()

    rows = db_session.scalars(
        select(ExternalIdentity).where(
            ExternalIdentity.source == DataSource.LEAGUEPEDIA,
            ExternalIdentity.entity_id == pid,
        )
    ).all()
    assert len(rows) == 1
    assert rows[0].external_id == "Chovy (Jeong Ji-hoon)"


def test_apply_overwrites_existing_values(db_session):
    kr = _region(db_session, "KR")
    pid = _player(db_session, "Old")
    p = db_session.get(Player, pid)
    p.country = "Wrongland"
    p.home_region_id = kr
    db_session.flush()

    LeaguepediaBioLoader(db_session).apply(pid, BioUpdate(None, None, None, None), "Old")
    db_session.flush()

    p = db_session.get(Player, pid)
    assert p.country is None
    assert p.home_region_id is None


def test_region_id_for_caches_and_raises_on_unknown(db_session):
    _region(db_session, "EU")
    loader = LeaguepediaBioLoader(db_session)
    assert loader.region_id_for("EU") == loader.region_id_for("EU")
    with pytest.raises(ValueError, match="XX"):
        loader.region_id_for("XX")
```

- [ ] **Step 2: Rodar e confirmar falha**

```bash
cd backend
python -m pytest tests/performance/infrastructure/etl/leaguepedia/test_loader.py -v
```

Expected: FAIL com `ModuleNotFoundError` (requer Postgres).

- [ ] **Step 3: Implementar**

Crie `backend/src/performance/infrastructure/etl/leaguepedia/loader.py`:

```python
"""Aplica um BioUpdate num player existente — UPDATE dos 4 campos de bio
(Leaguepedia é fonte de verdade, sobrescreve) + upsert da linha
external_identity LEAGUEPEDIA (uma por player, external_id = OverviewPage).
Não commita — a CLI commita."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.performance.infrastructure.etl.leaguepedia.bio import BioUpdate
from src.roster.domain.entities import Player, Region
from src.shared_kernel.identity import ExternalIdentity
from src.shared_kernel.value_objects import DataSource


class LeaguepediaBioLoader:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._region_ids: dict[str, int] = {}

    def region_id_for(self, code: str) -> int:
        if code not in self._region_ids:
            rid = self._session.scalar(select(Region.id).where(Region.code == code))
            if rid is None:
                raise ValueError(
                    f"região '{code}' não existe em regions — bug no COUNTRY_TO_REGION"
                )
            self._region_ids[code] = rid
        return self._region_ids[code]

    def apply(self, player_id: int, bio: BioUpdate, overview_page: str) -> None:
        player = self._session.get(Player, player_id)
        if player is None:
            raise ValueError(f"player {player_id} não existe")

        player.country = bio.country
        player.home_region_id = bio.home_region_id
        player.birth_year = bio.birth_year
        player.real_name = bio.real_name

        row = self._session.scalar(
            select(ExternalIdentity).where(
                ExternalIdentity.source == DataSource.LEAGUEPEDIA,
                ExternalIdentity.entity_type == "player",
                ExternalIdentity.entity_id == player_id,
            )
        )
        if row is None:
            self._session.add(
                ExternalIdentity(
                    source=DataSource.LEAGUEPEDIA,
                    external_id=overview_page,
                    entity_type="player",
                    entity_id=player_id,
                )
            )
        else:
            row.external_id = overview_page

        self._session.flush()
```

- [ ] **Step 4: Rodar e confirmar sucesso**

```bash
cd backend
python -m pytest tests/performance/infrastructure/etl/leaguepedia/test_loader.py -v
```

Expected: 5 PASS.

- [ ] **Step 5: Commit**

```bash
git add src/performance/infrastructure/etl/leaguepedia/loader.py tests/performance/infrastructure/etl/leaguepedia/test_loader.py
git commit -m "feat(performance): LeaguepediaBioLoader — UPDATE bio + external_identity (E3a)"
```

---

## Task 7: `LeaguepediaBioService`

**Files:**
- Create: `backend/src/performance/infrastructure/etl/leaguepedia/service.py`
- Create: `backend/tests/performance/infrastructure/etl/leaguepedia/test_service.py`

**Interfaces:**
- Consumes: `CargoClient` (Task 2), `fetch_redirect_map` output (Task 3), `load_overrides` output (Task 4), `derive_region` (Task 4), `build_bio_update` (Task 5), `LeaguepediaBioLoader` (Task 6).
- Produces: `BioSyncReport` (frozen: `matched: int`, `unmatched: list[tuple[int, str]]`, `no_region: list[tuple[int, str]]`, `merged_pages: list[tuple[str, list[int]]]`); `LeaguepediaBioService(client, redirect_map, overrides, loader)` com `sync(targets: list[tuple[int, str]]) -> BioSyncReport`. Consumido pela CLI (Task 8).

- [ ] **Step 1: Escrever os testes**

Crie `backend/tests/performance/infrastructure/etl/leaguepedia/test_service.py`:

```python
from __future__ import annotations

from src.performance.infrastructure.etl.leaguepedia.bio import BioUpdate
from src.performance.infrastructure.etl.leaguepedia.service import (
    BioSyncReport,
    LeaguepediaBioService,
)


class _FakeClient:
    def __init__(self, players_rows: list[dict]) -> None:
        self._rows = players_rows
        self.where_seen: list[str] = []

    def query(self, tables, fields, *, where=None, order_by=None):
        self.where_seen.append(where or "")
        return self._rows


class _FakeLoader:
    def __init__(self, region_ids: dict[str, int] | None = None) -> None:
        self._region_ids = region_ids or {"KR": 1, "EU": 2}
        self.applied: list[tuple[int, BioUpdate, str]] = []

    def region_id_for(self, code: str) -> int:
        return self._region_ids[code]

    def apply(self, player_id, bio, overview_page) -> None:
        self.applied.append((player_id, bio, overview_page))


def _svc(client, loader, redirect_map=None, overrides=None):
    return LeaguepediaBioService(
        client, redirect_map or {}, overrides or {}, loader
    )


def test_matched_player_gets_bio_applied():
    client = _FakeClient([
        {"OverviewPage": "Faker", "Name": "Lee Sang-hyeok",
         "Country": "South Korea", "Birthdate": "1996-05-07"},
    ])
    loader = _FakeLoader()
    svc = _svc(client, loader, redirect_map={"faker": "Faker"})

    report = svc.sync([(7, "Faker")])

    assert report.matched == 1
    assert report.unmatched == []
    assert loader.applied[0][0] == 7
    assert loader.applied[0][1] == BioUpdate("South Korea", 1, 1996, "Lee Sang-hyeok")
    assert loader.applied[0][2] == "Faker"


def test_override_beats_redirect():
    client = _FakeClient([{"OverviewPage": "RealPage", "Country": "Denmark"}])
    loader = _FakeLoader()
    svc = _svc(client, loader, redirect_map={"x": "WrongPage"}, overrides={"x": "RealPage"})

    svc.sync([(1, "X")])

    assert loader.applied[0][2] == "RealPage"


def test_override_by_player_id_string_key():
    client = _FakeClient([{"OverviewPage": "ById", "Country": "Denmark"}])
    loader = _FakeLoader()
    svc = _svc(client, loader, overrides={"99": "ById"})

    svc.sync([(99, "whatever")])

    assert loader.applied[0][2] == "ById"


def test_unmatched_when_no_override_no_redirect():
    svc = _svc(_FakeClient([]), _FakeLoader())
    report = svc.sync([(3, "NobodyKnows")])
    assert report.matched == 0
    assert report.unmatched == [(3, "NobodyKnows")]


def test_no_region_when_country_not_in_map():
    client = _FakeClient([{"OverviewPage": "Aussie", "Country": "Australia"}])
    loader = _FakeLoader()
    svc = _svc(client, loader, redirect_map={"aussie": "Aussie"})

    report = svc.sync([(5, "Aussie")])

    assert report.matched == 1
    assert report.no_region == [(5, "Australia")]
    assert loader.applied[0][1].home_region_id is None
    assert loader.applied[0][1].country == "Australia"


def test_page_without_players_row_is_unmatched():
    client = _FakeClient([])  # nada volta do Players
    loader = _FakeLoader()
    svc = _svc(client, loader, redirect_map={"ghost": "GhostPage"})

    report = svc.sync([(8, "Ghost")])

    assert report.matched == 0
    assert len(report.unmatched) == 1
    assert report.unmatched[0][0] == 8


def test_two_players_same_page_are_reported_as_merged():
    client = _FakeClient([{"OverviewPage": "Shared", "Country": "South Korea"}])
    loader = _FakeLoader()
    svc = _svc(client, loader, redirect_map={"a": "Shared", "b": "Shared"})

    report = svc.sync([(1, "A"), (2, "B")])

    assert report.matched == 2
    assert report.merged_pages == [("Shared", [1, 2])]


def test_players_query_uses_in_clause_with_resolved_pages():
    client = _FakeClient([{"OverviewPage": "Faker", "Country": "South Korea"}])
    svc = _svc(client, _FakeLoader(), redirect_map={"faker": "Faker"})
    svc.sync([(7, "Faker")])
    assert 'OverviewPage IN ("Faker")' in client.where_seen[0]
```

- [ ] **Step 2: Rodar e confirmar falha**

```bash
cd backend
python -m pytest tests/performance/infrastructure/etl/leaguepedia/test_service.py -v
```

Expected: FAIL com `ModuleNotFoundError`.

- [ ] **Step 3: Implementar**

Crie `backend/src/performance/infrastructure/etl/leaguepedia/service.py`:

```python
"""Orquestra o backfill de bio: pra cada (player_id, handle) resolve a
página Leaguepedia (override > redirect), batch-fetch da tabela Players em
chunks, deriva região da nacionalidade, chama o loader. Devolve um
BioSyncReport — unmatched/no_region/merged_pages são informativos, não erro."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from src.performance.infrastructure.etl.leaguepedia.bio import BioUpdate, build_bio_update
from src.performance.infrastructure.etl.leaguepedia.region_map import derive_region

_CHUNK = 50
_PLAYERS_FIELDS = (
    "Players.OverviewPage, Players.Name, Players.Country, "
    "Players.Birthdate, Players.Residency"
)


@dataclass(frozen=True)
class BioSyncReport:
    matched: int
    unmatched: list[tuple[int, str]]
    no_region: list[tuple[int, str]]
    merged_pages: list[tuple[str, list[int]]]


class _Client(Protocol):
    def query(
        self, tables: str, fields: str, *, where: str | None = None, order_by: str | None = None
    ) -> list[dict]: ...


class _Loader(Protocol):
    def region_id_for(self, code: str) -> int: ...
    def apply(self, player_id: int, bio: BioUpdate, overview_page: str) -> None: ...


class LeaguepediaBioService:
    def __init__(
        self,
        client: _Client,
        redirect_map: dict[str, str],
        overrides: dict[str, str],
        loader: _Loader,
    ) -> None:
        self._client = client
        self._redirect_map = redirect_map
        self._overrides = overrides
        self._loader = loader

    def _resolve_page(self, player_id: int, handle: str) -> str | None:
        key = handle.strip().lower()
        return (
            self._overrides.get(str(player_id))
            or self._overrides.get(key)
            or self._redirect_map.get(key)
        )

    def _fetch_players(self, pages: list[str]) -> dict[str, dict]:
        by_page: dict[str, dict] = {}
        for i in range(0, len(pages), _CHUNK):
            chunk = pages[i : i + _CHUNK]
            quoted = ", ".join(f'"{p}"' for p in chunk)
            rows = self._client.query(
                "Players", _PLAYERS_FIELDS,
                where=f"Players.OverviewPage IN ({quoted})",
            )
            for row in rows:
                page = (row.get("OverviewPage") or "").strip()
                if page:
                    by_page[page] = row
        return by_page

    def sync(self, targets: list[tuple[int, str]]) -> BioSyncReport:
        resolved: dict[str, list[int]] = {}
        handle_by_pid: dict[int, str] = {}
        unmatched: list[tuple[int, str]] = []

        for player_id, handle in targets:
            handle_by_pid[player_id] = handle
            page = self._resolve_page(player_id, handle)
            if page is None:
                unmatched.append((player_id, handle))
                continue
            resolved.setdefault(page, []).append(player_id)

        by_page = self._fetch_players(list(resolved))

        matched = 0
        no_region: list[tuple[int, str]] = []
        merged_pages: list[tuple[str, list[int]]] = []

        for page, player_ids in resolved.items():
            row = by_page.get(page)
            if row is None:
                for pid in player_ids:
                    unmatched.append((pid, f"{handle_by_pid[pid]} <{page}: sem linha em Players>"))
                continue

            if len(player_ids) > 1:
                merged_pages.append((page, player_ids))

            country = (row.get("Country") or "").strip() or None
            region_code = derive_region(country)
            region_id = self._loader.region_id_for(region_code) if region_code else None
            bio = build_bio_update(row, region_id)

            for pid in player_ids:
                if country and region_code is None:
                    no_region.append((pid, country))
                self._loader.apply(pid, bio, page)
                matched += 1

        return BioSyncReport(matched, unmatched, no_region, merged_pages)
```

- [ ] **Step 4: Rodar e confirmar sucesso**

```bash
cd backend
python -m pytest tests/performance/infrastructure/etl/leaguepedia/test_service.py -v
```

Expected: 8 PASS.

- [ ] **Step 5: Commit**

```bash
git add src/performance/infrastructure/etl/leaguepedia/service.py tests/performance/infrastructure/etl/leaguepedia/test_service.py
git commit -m "feat(performance): LeaguepediaBioService — resolve página + backfill (E3a)"
```

---

## Task 8: CLI `python -m scripts.etl_leaguepedia_bio` + docs

**Files:**
- Create: `backend/scripts/etl_leaguepedia_bio/__init__.py` (vazio)
- Create: `backend/scripts/etl_leaguepedia_bio/__main__.py`
- Create: `backend/tests/scripts/test_etl_leaguepedia_bio_argparse.py`
- Create: `backend/tests/scripts/test_etl_leaguepedia_bio.py`
- Modify: `CLAUDE.md` (raiz do repo)
- Modify: `README.md` (raiz do repo)
- Modify: `docs/TECH_DEBT.md`

**Interfaces:**
- Consumes: `CargoClient` (Task 2), `fetch_redirect_map` (Task 3), `load_overrides` (Task 4), `LeaguepediaBioService`/`BioSyncReport` (Task 7), `LeaguepediaBioLoader` (Task 6), `SessionLocal` (`src/shared_kernel/database.py`), `Player` (`src/roster/domain/entities.py`).
- Produces: `main(argv: list[str] | None = None) -> None`.

- [ ] **Step 1: Criar o pacote**

```bash
cd backend
mkdir -p scripts/etl_leaguepedia_bio
touch scripts/etl_leaguepedia_bio/__init__.py
```

- [ ] **Step 2: Escrever o teste de argparse (sem DB)**

Crie `backend/tests/scripts/test_etl_leaguepedia_bio_argparse.py`:

```python
from __future__ import annotations

import pytest

from scripts.etl_leaguepedia_bio.__main__ import main


def test_no_scope_flag_raises_system_exit():
    with pytest.raises(SystemExit, match="--all"):
        main([])
```

- [ ] **Step 3: Rodar e confirmar falha**

```bash
cd backend
python -m pytest tests/scripts/test_etl_leaguepedia_bio_argparse.py -v
```

Expected: FAIL com `ModuleNotFoundError`.

- [ ] **Step 4: Implementar a CLI**

Crie `backend/scripts/etl_leaguepedia_bio/__main__.py`:

```python
"""python -m scripts.etl_leaguepedia_bio — preenche a bio dos players
(country, home_region_id, birth_year, real_name) a partir da tabela Cargo
Players do Leaguepedia. Só faz UPDATE nos players que o E1 já criou.

    python -m scripts.etl_leaguepedia_bio --all
    python -m scripts.etl_leaguepedia_bio --player-id 7 --player-id 12
    python -m scripts.etl_leaguepedia_bio --handle Faker --handle Chovy

unmatched / sem-região no relatório não são erro (exit 0) — completar
overrides.json / COUNTRY_TO_REGION e re-rodar (idempotente).

Dados do Leaguepedia sob CC BY-SA 3.0 — atribuição obrigatória. Fonte
não-comercial; projeto não endossado pela Riot Games nem pelo Leaguepedia."""
from __future__ import annotations

import argparse

from sqlalchemy import select

from src.performance.infrastructure.etl.leaguepedia.cargo_client import CargoClient
from src.performance.infrastructure.etl.leaguepedia.loader import LeaguepediaBioLoader
from src.performance.infrastructure.etl.leaguepedia.overrides import load_overrides
from src.performance.infrastructure.etl.leaguepedia.redirects import fetch_redirect_map
from src.performance.infrastructure.etl.leaguepedia.service import LeaguepediaBioService
from src.roster.domain.entities import Player
from src.shared_kernel.database import SessionLocal


def _load_targets(session, args) -> list[tuple[int, str]]:
    stmt = select(Player.id, Player.handle)
    if args.player_id:
        stmt = stmt.where(Player.id.in_(args.player_id))
    elif args.handle:
        stmt = stmt.where(Player.handle.in_(args.handle))
    return [(row.id, row.handle) for row in session.execute(stmt)]


def _print_report(report, total: int) -> None:
    print("Leaguepedia bio ETL")
    print(f"  matched: {report.matched}/{total}")
    if report.unmatched:
        print(f"  unmatched: {len(report.unmatched)}")
        for pid, note in report.unmatched:
            print(f"    player {pid}: {note}")
    if report.no_region:
        print(f"  sem região (completar COUNTRY_TO_REGION): {len(report.no_region)}")
        for pid, country in report.no_region:
            print(f"    player {pid}: {country}")
    if report.merged_pages:
        print(f"  páginas com >1 player: {len(report.merged_pages)}")
        for page, pids in report.merged_pages:
            print(f"    {page}: {pids}")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="scripts.etl_leaguepedia_bio")
    parser.add_argument("--player-id", type=int, action="append", help="repetível")
    parser.add_argument("--handle", action="append", help="repetível")
    parser.add_argument("--all", action="store_true", help="todo player do banco")
    args = parser.parse_args(argv)

    if not args.all and not args.player_id and not args.handle:
        raise SystemExit("informe --all, --player-id (repetível) ou --handle (repetível)")

    session = SessionLocal()
    try:
        targets = _load_targets(session, args)
        if not targets:
            raise SystemExit("nenhum player casou com os filtros")

        client = CargoClient()
        try:
            redirect_map = fetch_redirect_map(client)
            service = LeaguepediaBioService(
                client, redirect_map, load_overrides(), LeaguepediaBioLoader(session)
            )
            report = service.sync(targets)
        finally:
            client.close()
        session.commit()
    finally:
        session.close()

    _print_report(report, len(targets))


if __name__ == "__main__":
    main()
```

- [ ] **Step 5: Rodar e confirmar sucesso do argparse**

```bash
cd backend
python -m pytest tests/scripts/test_etl_leaguepedia_bio_argparse.py -v
```

Expected: 1 PASS.

- [ ] **Step 6: Escrever o teste de integração (com DB, client mockado)**

Crie `backend/tests/scripts/test_etl_leaguepedia_bio.py`:

```python
from __future__ import annotations

from collections.abc import Iterator

import pytest
from sqlalchemy import select, text

import scripts.etl_leaguepedia_bio.__main__ as cli
from src.roster.domain.entities import Player, Region
from src.shared_kernel.database import SessionLocal, engine

pytestmark = pytest.mark.db

# A CLI abre a própria Session e COMMITa — o rollback do db_session não
# alcança. Mesmo padrão de test_etl_riot_soloq: TRUNCATE real antes/depois.
_TOUCHED = "external_identity, players, regions"


@pytest.fixture
def clean_tables() -> Iterator[None]:
    stmt = text(f"TRUNCATE {_TOUCHED} RESTART IDENTITY CASCADE")
    with engine.begin() as conn:
        conn.execute(stmt)
    yield
    with engine.begin() as conn:
        conn.execute(stmt)


class _FakeCargoClient:
    def __init__(self, *a, **k) -> None:
        pass

    def close(self) -> None:
        pass

    def query(self, tables, fields, *, where=None, order_by=None):
        if tables == "PlayerRedirects":
            return [{"AllName": "Faker", "OverviewPage": "Faker"}]
        return [{
            "OverviewPage": "Faker", "Name": "Lee Sang-hyeok",
            "Country": "South Korea", "Birthdate": "1996-05-07",
        }]


def test_main_all_backfills_bio(clean_tables, monkeypatch, capsys):
    seed = SessionLocal()
    try:
        seed.add(Region(name="Korea", code="KR"))
        p = Player(handle="Faker", real_name=None, country=None, home_region_id=None,
                   birth_year=None, primary_role=None, debut_year=None)
        seed.add(p)
        seed.commit()
        pid = p.id
    finally:
        seed.close()

    monkeypatch.setattr(cli, "CargoClient", _FakeCargoClient)

    cli.main(["--all"])

    out = capsys.readouterr().out
    assert "matched: 1/1" in out

    check = SessionLocal()
    try:
        p = check.get(Player, pid)
        assert p.country == "South Korea"
        assert p.birth_year == 1996
        assert p.real_name == "Lee Sang-hyeok"
        assert p.home_region_id is not None
    finally:
        check.close()


def test_main_reports_unmatched_and_exits_zero(clean_tables, monkeypatch, capsys):
    seed = SessionLocal()
    try:
        p = Player(handle="NobodyKnows", real_name=None, country=None, home_region_id=None,
                   birth_year=None, primary_role=None, debut_year=None)
        seed.add(p)
        seed.commit()
    finally:
        seed.close()

    class _EmptyClient(_FakeCargoClient):
        def query(self, tables, fields, *, where=None, order_by=None):
            return []

    monkeypatch.setattr(cli, "CargoClient", _EmptyClient)

    cli.main(["--all"])  # não levanta

    out = capsys.readouterr().out
    assert "matched: 0/1" in out
    assert "unmatched: 1" in out
```

- [ ] **Step 7: Rodar e confirmar sucesso**

```bash
cd backend
python -m pytest tests/scripts/test_etl_leaguepedia_bio.py -v
```

Expected: 2 PASS.

- [ ] **Step 8: Atualizar `CLAUDE.md`**

Na lista de comandos backend (raiz `CLAUDE.md`), junto do `etl_riot_soloq`:

```
python -m scripts.etl_leaguepedia_bio --all         # backfill de bio (país/região/idade) via Leaguepedia Cargo
```

E na seção de arquitetura do contexto `performance`, trocar "Solo queue e bio de jogador (Riot API, Leaguepedia) ainda não implementados" / referências obsoletas por: solo queue (E2) e bio de jogador (E3a) implementados; falta E3b (prêmios individuais + colocação de playoff) e Leaguepedia de time.

- [ ] **Step 9: Atualizar `README.md`**

Confirmar que a atribuição Leaguepedia (CC BY-SA 3.0) está listada nas fontes de dados; se o texto disser que o ETL de Leaguepedia é trabalho futuro, atualizar pra "bio implementada (E3a); prêmios/colocação (E3b) pendente".

- [ ] **Step 10: Atualizar `docs/TECH_DEBT.md`**

- **TD-24** → mover pra `## Resolvidos` com uma linha (bio backfill via `etl_leaguepedia_bio`; `home_region_id` agora é origem, não competição).
- **TD-2** → mover pra `## Resolvidos` com nota: "fix do `ChemistryCalculator` (`is not None` guard) feito no E3a Task 9; dado real de `country` agora vem do Leaguepedia".
- **Backlog geral (pós-M3)** item 1: trocar "E3" por "**E3a — bio** ✅ (resolvido)" + "**E3b — prêmios individuais + colocação de playoff** ⏳ (spec própria, junto do Rating v2; resolve TD-25)". Renumerar: E3b → 1, Rating v2 → 2, M4 → 3.
- Adicionar em 🟡: **TD-E3a-1** (overrides.json / COUNTRY_TO_REGION à mão), **TD-E3a-2** (match depende do PlayerRedirects), **TD-E3a-3** (home_region_id NULL pra país fora do mapa), **TD-E3a-4** (Residency ignorado — por design). Estrutura `**Onde:** / **Impacto:** / **Fix:** / **Origem:**` como os outros TDs.
- Atualizar a linha "Última atualização".

- [ ] **Step 11: Rodar a suíte completa + ruff + alembic**

```bash
cd backend
python -m pytest -q
python -m ruff check .
python -m alembic check
```

Expected: todos verdes (baseline 332 + ~44 novos), ruff limpo, `alembic check` sem operações novas.

- [ ] **Step 12: Commit**

```bash
git add scripts/etl_leaguepedia_bio/ tests/scripts/test_etl_leaguepedia_bio*.py ../CLAUDE.md ../README.md ../docs/TECH_DEBT.md
git commit -m "feat(scripts): CLI etl_leaguepedia_bio + docs (E3a)"
```

---

## Task 9: Fix TD-2 — `ChemistryCalculator` trata `None` como "sem match"

**Files:**
- Modify: `backend/src/simulation/domain/services.py` (`ChemistryCalculator._pair_score`, ~linha 89-92)
- Modify: `backend/tests/simulation/test_chemistry.py` (adiciona 1 teste)

**Interfaces:**
- Nenhuma nova. Comportamento: par com `country=None` dos dois lados **não** ganha mais `points_same_nationality`; par com `home_region_id=None` dos dois lados **não** ganha `points_same_region`.

- [ ] **Step 1: Escrever o teste que falha**

Em `backend/tests/simulation/test_chemistry.py`, adicionar no fim:

```python
NO_BIO_ROSTER = [
    {"team_id": 9, "splits_together": 0, "country": None, "home_region_id": None}
    for _ in range(5)
]


def test_missing_bio_gives_no_nationality_or_region_bonus():
    calc = ChemistryCalculator()
    modifier = calc.team_modifier(NO_BIO_ROSTER)
    # sem splits, sem país, sem região → score par-a-par 0 → modificador no piso
    assert modifier == pytest.approx(-0.05, abs=1e-6)
```

- [ ] **Step 2: Rodar e confirmar falha**

```bash
cd backend
python -m pytest tests/simulation/test_chemistry.py::test_missing_bio_gives_no_nationality_or_region_bonus -v
```

Expected: FAIL — hoje `None == None` concede `points_same_nationality`, o modificador não fica no piso.

- [ ] **Step 3: Aplicar o fix**

Em `backend/src/simulation/domain/services.py`, `_pair_score`, trocar:

```python
        if p1["country"] == p2["country"]:
            score += self.points_same_nationality
        elif p1["home_region_id"] == p2["home_region_id"]:
            score += self.points_same_region
```

por:

```python
        if p1["country"] is not None and p1["country"] == p2["country"]:
            score += self.points_same_nationality
        elif (
            p1["home_region_id"] is not None
            and p1["home_region_id"] == p2["home_region_id"]
        ):
            score += self.points_same_region
```

- [ ] **Step 4: Rodar os testes de chemistry + regressão de simulação**

```bash
cd backend
python -m pytest tests/simulation/ tests/competition/ tests/manager/ -q
```

Expected: todos passam. `VETERANO` e `FRANKEN_ROSTER` usam `country`/`home_region_id` não-nulos — não são afetados. Se algum teste de regressão de design quebrar, é mudança consciente: reavaliar a constante, não o guard.

- [ ] **Step 5: Rodar a suíte inteira + ruff**

```bash
cd backend
python -m pytest -q
python -m ruff check .
```

Expected: verde, ruff limpo.

- [ ] **Step 6: Commit**

```bash
git add src/simulation/domain/services.py tests/simulation/test_chemistry.py
git commit -m "fix(simulation): ChemistryCalculator trata country/home_region None como sem-match (TD-2, E3a)"
```

---

## Self-Review (checklist do autor)

**1. Cobertura da spec:**
- Refactor rate_limiter → Task 1 ✅
- CargoClient (paginação, maxlag, 503/429, CargoApiError, guard 20 páginas) → Task 2 ✅
- fetch_redirect_map (dedup ambíguo) → Task 3 ✅
- COUNTRY_TO_REGION + derive_region + load_overrides + overrides.json → Task 4 ✅
- parse_birth_year + build_bio_update + BioUpdate → Task 5 ✅
- LeaguepediaBioLoader (UPDATE 4 campos, upsert external_identity, region_id_for) → Task 6 ✅
- LeaguepediaBioService (override>redirect, batch fetch, no_region, merged_pages, página sem linha) → Task 7 ✅
- CLI (--all/--player-id/--handle, commita, report, exit 0 em unmatched) + docs → Task 8 ✅
- Fix TD-2 → Task 9 ✅
- Sem migration ✅; `external_identity` reusada ✅; Leaguepedia é fonte de verdade (sobrescreve) → Task 6 ✅; atribuição CC BY-SA → Task 8 ✅

**2. Placeholders:** nenhum "TBD"/"TODO" com código faltando; todo step de código tem bloco completo.

**3. Consistência de tipos:**
- `CargoClient.query(tables, fields, *, where=None, order_by=None) -> list[dict]` — assinatura idêntica em Task 2 (impl), Task 3 (`_Client` Protocol), Task 7 (`_Client` Protocol), Task 8 (`_FakeCargoClient`).
- `fetch_redirect_map(client) -> dict[str, str]` — Task 3.
- `derive_region(country: str | None) -> str | None` — Task 4, usado em Task 7.
- `load_overrides(path=None) -> dict[str, str]` — Task 4, usado em Task 8.
- `BioUpdate(country, home_region_id, birth_year, real_name)` — ordem posicional idêntica em Task 5, 6 (testes), 7 (testes).
- `LeaguepediaBioLoader.apply(player_id, bio, overview_page)` / `.region_id_for(code)` — Task 6, `_Loader` Protocol em Task 7 bate.
- `BioSyncReport(matched, unmatched, no_region, merged_pages)` — Task 7, campos usados em `_print_report` (Task 8) batem.
- `LeaguepediaBioService(client, redirect_map, overrides, loader)` — ordem idêntica Task 7 impl / testes / Task 8 CLI.

**4. Ambiguidade:** `_resolve_page` tenta `overrides[str(player_id)]` primeiro, depois `overrides[handle.lower()]`, depois `redirect_map[handle.lower()]` — ordem explícita, testada em Task 7 (`test_override_beats_redirect`, `test_override_by_player_id_string_key`).

---

## Execução

Plano completo. **Subagent-Driven (recomendado)** — worktree isolado, subagente fresco por tarefa, review entre tarefas, review final de branch, igual E2.
