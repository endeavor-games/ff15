# ETL Riot API (solo queue) — Plano de Implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** ingerir rank/LP + pool de campeões por maestria da Riot API pra jogadores que uma fonte de identidade (fixture hoje, Leaguepedia/E3 depois) sabe resolver, gravando em `player_soloq_snapshots`/`player_champion_pool_soloq` de forma idempotente por dia.

**Architecture:** camada `infrastructure/etl/riot/` isolada por responsabilidade (identidade, rate limit, cliente HTTP, mapa de campeão, serviço de orquestração, loader), atrás de um `Protocol` de identidade que desacopla "como saber o Riot ID de um jogador" (E3, futuro) de "como puxar o dado da Riot" (este plano). Reusa `external_identity` (E1) pro cache de PUUID via um pequeno acessor dedicado, não a `ExternalIdentityResolver` existente (essa resolve id-externo→interno; aqui o sentido é interno→id-externo, então é um acessor separado sobre a mesma tabela).

**Tech Stack:** Python 3.12, SQLAlchemy 2.0 (`pg_insert(...).on_conflict_do_update`), httpx (cliente HTTP + `httpx.MockTransport` nos testes), pydantic-settings.

**Spec:** `docs/superpowers/specs/2026-09-05-etl-riot-soloq-design.md`

## Global Constraints

- Python 3.12, SQLAlchemy 2.0. `RateLimiter` e as funções puras de `service.py` (`build_snapshot`, `build_pool`) nunca importam `httpx` nem SQLAlchemy.
- `httpx` é dependência real em `pyproject.toml` (não só `dev`).
- `RiotApiClient` nunca lança em 404 (retorna `None`/lista vazia); lança `RiotApiAuthError` em 401/403 (propositalmente, propaga pra abortar a rodada); faz retry só em 429, respeitando `Retry-After`, no máx 3 tentativas.
- `RiotSoloQService`/`RiotSoloQLoader` nunca commitam — quem commita é o entrypoint CLI.
- Cache de PUUID usa a tabela `external_identity` já existente (`source=RIOT_API`, `entity_type="player"`, `entity_id=player_id`, `external_id=puuid`) — nenhuma tabela nova de mapeamento.
- `RIOT_API_KEY` só via `Settings`/variável de ambiente — nunca hardcoded, nunca logado, nunca commitado em `.env`.
- Nenhum teste faz chamada de rede real à Riot API ou à Data Dragon — tudo mockado via `httpx.MockTransport` ou stubs injetados.
- Não altera nada dos sub-projetos M1/M2/M3/E1.
- `platform` (roteamento Riot: `kr`, `na1`, `euw1`, ...) vem sempre da fonte de identidade por jogador — nunca derivado da nossa `Region`.

---

### Task 1: Migration 0010 + config + dependências

**Files:**
- Modify: `backend/src/performance/domain/entities.py` (`SoloQSnapshot.__table_args__`)
- Create: `backend/alembic/versions/0010_soloq_snapshot_unique.py`
- Modify: `backend/src/shared_kernel/config.py`
- Modify: `backend/pyproject.toml`
- Test: `backend/tests/test_migrations.py`

**Interfaces:**
- Produces: `Settings.riot_api_key: str | None` (env `RIOT_API_KEY`); unique constraint `uq_soloq_snapshots_player_date` on `player_soloq_snapshots(player_id, snapshot_date)`; `httpx` available at runtime (main dependency).

- [ ] **Step 1: Adicionar a UniqueConstraint no model**

Em `backend/src/performance/domain/entities.py`, no `__table_args__` de `SoloQSnapshot` (linha ~89-102), adicione a constraint junto do índice existente:

```python
    __table_args__ = (
        # Índice (player_id, snapshot_date DESC). Mantido como expressão
        # (text) de propósito: a forma column + postgresql_ops={"snapshot_date":
        # "DESC"} gera DDL idêntica, mas `alembic check` (autogenerate) 1.19.1
        # descarta o qualificador DESC do lado do model ao comparar índices de
        # coluna, produzindo um falso positivo permanente contra o índice DESC
        # já materializado no banco. Índices baseados em expressão são pulados
        # pelo autogenerate, então esta forma mantém o `alembic check` limpo.
        Index(
            "idx_soloq_snapshots_player_date",
            text("player_id"),
            text("snapshot_date DESC"),
        ),
        # E2: upsert idempotente por dia — rodar a ETL 2x no mesmo dia
        # atualiza a mesma linha em vez de duplicar.
        UniqueConstraint(
            "player_id", "snapshot_date", name="uq_soloq_snapshots_player_date"
        ),
    )
```

`UniqueConstraint` já está importado no topo do arquivo (usada por `Champion`, `PlayerSeasonProfile` etc.) — não precisa de novo import.

- [ ] **Step 2: Criar a migration 0010**

Crie `backend/alembic/versions/0010_soloq_snapshot_unique.py`:

```python
"""Adiciona UniqueConstraint(player_id, snapshot_date) em
player_soloq_snapshots — fecha a lacuna que impedia um upsert idempotente
por dia (sub-projeto E2: ETL Riot API / solo queue).

Revision ID: 0010
Revises: 0009
Create Date: 2026-09-05
"""
from typing import Sequence, Union

from alembic import op

revision: str = "0010"
down_revision: Union[str, Sequence[str], None] = "0009"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_unique_constraint(
        "uq_soloq_snapshots_player_date",
        "player_soloq_snapshots",
        ["player_id", "snapshot_date"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_soloq_snapshots_player_date",
        "player_soloq_snapshots",
        type_="unique",
    )
```

- [ ] **Step 3: Adicionar `riot_api_key` em Settings**

Em `backend/src/shared_kernel/config.py`, edite a classe:

```python
class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql://ff15:ff15@localhost:5432/ff15"
    riot_api_key: str | None = None
```

- [ ] **Step 4: Promover `httpx` a dependência principal**

Em `backend/pyproject.toml`, mova `httpx` de `dev` pra `dependencies`:

```toml
dependencies = [
    "fastapi>=0.115",
    "uvicorn[standard]>=0.30",
    "sqlalchemy>=2.0",
    "alembic>=1.13",
    "pydantic>=2.8",
    "numpy>=1.26",
    "scipy>=1.13",
    "scikit-learn>=1.5",
    "pandas>=2.2",
    "psycopg2-binary>=2.9",
    "pydantic-settings>=2.4",
    "httpx>=0.27",
]

[project.optional-dependencies]
dev = ["pytest>=8.3", "pytest-cov>=5.0"]
```

- [ ] **Step 5: Reinstalar, aplicar a migration, checar**

```bash
cd backend
pip install -e ".[dev]"
alembic upgrade head
alembic check
```

Esperado: `alembic check` sem diffs.

- [ ] **Step 6: Teste da migration**

Em `backend/tests/test_migrations.py`, adicione ao final:

```python
def test_soloq_snapshots_has_unique_player_date_constraint():
    from src.shared_kernel.database import engine

    constraints = inspect(engine).get_unique_constraints("player_soloq_snapshots")
    names = {c["name"] for c in constraints}
    assert "uq_soloq_snapshots_player_date" in names
```

Rode: `pytest tests/test_migrations.py -v` — esperado PASS (requer Postgres no ar: `docker compose up -d db`).

- [ ] **Step 7: Ciclo downgrade/upgrade**

```bash
alembic downgrade 0009
alembic upgrade head
alembic check
```

Esperado: limpo nos dois sentidos.

- [ ] **Step 8: Commit**

```bash
git add src/performance/domain/entities.py alembic/versions/0010_soloq_snapshot_unique.py \
        src/shared_kernel/config.py pyproject.toml tests/test_migrations.py
git commit -m "feat(performance): unique constraint por dia em soloq snapshots + RIOT_API_KEY"
```

---

### Task 2: Porta de identidade + fixture

**Files:**
- Create: `backend/src/performance/infrastructure/etl/riot/__init__.py`
- Create: `backend/src/performance/infrastructure/etl/riot/identity.py`
- Create: `backend/src/performance/infrastructure/etl/riot/fixture_identity.py`
- Test: `backend/tests/performance/infrastructure/etl/riot/__init__.py`
- Test: `backend/tests/performance/infrastructure/etl/riot/test_fixture_identity.py`

**Interfaces:**
- Produces: `RiotIdentity(riot_id: str, platform: str)`, `PlayerRiotIdentityRepo` (Protocol: `resolve(player_id: int) -> RiotIdentity | None`, `all_known_player_ids() -> list[int]`), `FixtureIdentityRepo` (implementação).

- [ ] **Step 1: Criar os pacotes**

```bash
mkdir -p backend/src/performance/infrastructure/etl/riot
touch backend/src/performance/infrastructure/etl/riot/__init__.py
mkdir -p backend/tests/performance/infrastructure/etl/riot
touch backend/tests/performance/infrastructure/etl/riot/__init__.py
```

- [ ] **Step 2: Escrever o teste (falha antes de existir o módulo)**

Crie `backend/tests/performance/infrastructure/etl/riot/test_fixture_identity.py`:

```python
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
```

- [ ] **Step 3: Rodar e confirmar falha**

Run: `pytest tests/performance/infrastructure/etl/riot/test_fixture_identity.py -v`
Expected: FAIL com `ModuleNotFoundError`.

- [ ] **Step 4: Implementar a porta**

Crie `backend/src/performance/infrastructure/etl/riot/identity.py`:

```python
"""Porta de identidade jogador -> conta Riot.

Hoje implementada por um fixture curado à mão (fixture_identity.py). Riot
ID não é estável (muda por rebrand/smurf), então nenhuma tabela de mapa
próprio é criada aqui — quando a fonte real existir (Leaguepedia/Cargo,
sub-projeto E3), ela vira a única implementação trocada; nada mais no ETL
Riot muda.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class RiotIdentity:
    """riot_id no formato "gameName#tagLine". platform é o código de
    roteamento da Riot (kr, na1, euw1, br1, la1, la2, ...) — vem sempre da
    fonte de identidade, nunca derivado da nossa Region (uma region nossa
    pode conter mais de um platform Riot: ex. LTA S = CBLOL(br1) + LLA(la1/la2))."""

    riot_id: str
    platform: str


class PlayerRiotIdentityRepo(Protocol):
    def resolve(self, player_id: int) -> RiotIdentity | None: ...

    def all_known_player_ids(self) -> list[int]: ...
```

- [ ] **Step 5: Implementar o fixture**

Crie `backend/src/performance/infrastructure/etl/riot/fixture_identity.py`:

```python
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
```

- [ ] **Step 6: Rodar e confirmar sucesso**

Run: `pytest tests/performance/infrastructure/etl/riot/test_fixture_identity.py -v`
Expected: 4 PASS.

- [ ] **Step 7: Commit**

```bash
git add src/performance/infrastructure/etl/riot/__init__.py \
        src/performance/infrastructure/etl/riot/identity.py \
        src/performance/infrastructure/etl/riot/fixture_identity.py \
        tests/performance/infrastructure/etl/riot/
git commit -m "feat(performance): porta de identidade Riot + fixture curado (E2)"
```

---

### Task 3: `RateLimiter`

**Files:**
- Create: `backend/src/performance/infrastructure/etl/riot/rate_limiter.py`
- Test: `backend/tests/performance/infrastructure/etl/riot/test_rate_limiter.py`

**Interfaces:**
- Consumes: nada (puro, sem I/O).
- Produces: `RateLimiter(min_interval_seconds: float, *, now: Callable[[], float] = time.monotonic, sleep: Callable[[float], None] = time.sleep)` com método `wait() -> None`. `RiotApiClient` (Task 4) usa isso antes de cada request.

- [ ] **Step 1: Escrever os testes**

Crie `backend/tests/performance/infrastructure/etl/riot/test_rate_limiter.py`:

```python
from __future__ import annotations

import pytest

from src.performance.infrastructure.etl.riot.rate_limiter import RateLimiter


def _fake_clock(start: float = 0.0):
    state = {"t": start}

    def now() -> float:
        return state["t"]

    return state, now


def test_first_call_never_sleeps():
    state, now = _fake_clock()
    slept = []
    limiter = RateLimiter(1.2, now=now, sleep=slept.append)

    limiter.wait()

    assert slept == []


def test_second_call_sleeps_for_remaining_interval():
    state, now = _fake_clock()
    slept = []

    def sleep(seconds: float) -> None:
        slept.append(seconds)
        state["t"] += seconds

    limiter = RateLimiter(1.2, now=now, sleep=sleep)
    limiter.wait()
    state["t"] += 0.5  # só 0.5s se passaram desde a última chamada
    limiter.wait()

    assert slept == pytest.approx([0.7])


def test_call_after_interval_elapsed_does_not_sleep():
    state, now = _fake_clock()
    slept = []
    limiter = RateLimiter(1.2, now=now, sleep=slept.append)

    limiter.wait()
    state["t"] += 2.0  # bem mais que o intervalo mínimo
    limiter.wait()

    assert slept == []
```

- [ ] **Step 2: Rodar e confirmar falha**

Run: `pytest tests/performance/infrastructure/etl/riot/test_rate_limiter.py -v`
Expected: FAIL com `ModuleNotFoundError`.

- [ ] **Step 3: Implementar**

Crie `backend/src/performance/infrastructure/etl/riot/rate_limiter.py`:

```python
"""Rate limiter de intervalo mínimo entre chamadas — sem token bucket, o
volume desta ETL (fixture pequeno) não justifica mais que isso. `now`/
`sleep` são injetáveis pra ser testável sem esperar de verdade."""
from __future__ import annotations

import time
from collections.abc import Callable


class RateLimiter:
    def __init__(
        self,
        min_interval_seconds: float,
        *,
        now: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._min_interval = min_interval_seconds
        self._now = now
        self._sleep = sleep
        self._last_call: float | None = None

    def wait(self) -> None:
        if self._last_call is not None:
            remaining = self._min_interval - (self._now() - self._last_call)
            if remaining > 0:
                self._sleep(remaining)
        self._last_call = self._now()
```

- [ ] **Step 4: Rodar e confirmar sucesso**

Run: `pytest tests/performance/infrastructure/etl/riot/test_rate_limiter.py -v`
Expected: 3 PASS.

- [ ] **Step 5: Commit**

```bash
git add src/performance/infrastructure/etl/riot/rate_limiter.py \
        tests/performance/infrastructure/etl/riot/test_rate_limiter.py
git commit -m "feat(performance): RateLimiter puro pra ETL Riot (E2)"
```

---

### Task 4: `RiotApiClient`

**Files:**
- Create: `backend/src/performance/infrastructure/etl/riot/client.py`
- Test: `backend/tests/performance/infrastructure/etl/riot/test_client.py`

**Interfaces:**
- Consumes: `RateLimiter` (Task 3, `wait() -> None`).
- Produces: `RiotApiAuthError(Exception)`; `RiotApiClient(api_key: str, *, transport=None, rate_limiter=None, timeout=5.0, sleep=time.sleep)` com `get_puuid(riot_id: str, platform: str) -> str | None`, `get_league_entries(puuid: str, platform: str) -> list[dict]`, `get_champion_mastery(puuid: str, platform: str) -> list[dict]`, `close() -> None`. Consumido por `RiotSoloQService` (Task 6).

- [ ] **Step 1: Escrever os testes**

Crie `backend/tests/performance/infrastructure/etl/riot/test_client.py`:

```python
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
        return httpx.Response(200, json=[{"championId": 1, "championPoints": 99999}])

    client = RiotApiClient(
        "test-key", transport=httpx.MockTransport(handler), rate_limiter=_no_wait_limiter()
    )
    assert client.get_champion_mastery("puuid-x", "kr")[0]["championPoints"] == 99999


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
```

- [ ] **Step 2: Rodar e confirmar falha**

Run: `pytest tests/performance/infrastructure/etl/riot/test_client.py -v`
Expected: FAIL com `ModuleNotFoundError`.

- [ ] **Step 3: Implementar**

Crie `backend/src/performance/infrastructure/etl/riot/client.py`:

```python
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
    "oc1": "americas",
    "euw1": "europe", "eun1": "europe", "tr1": "europe", "ru": "europe",
    "kr": "asia", "jp1": "asia",
    "sg2": "sea", "th2": "sea", "tw2": "sea", "vn2": "sea",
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
```

- [ ] **Step 4: Rodar e confirmar sucesso**

Run: `pytest tests/performance/infrastructure/etl/riot/test_client.py -v`
Expected: 10 PASS.

- [ ] **Step 5: Commit**

```bash
git add src/performance/infrastructure/etl/riot/client.py \
        tests/performance/infrastructure/etl/riot/test_client.py
git commit -m "feat(performance): RiotApiClient (roteamento, rate limit, resiliencia) (E2)"
```

---

### Task 5: Bootstrap do mapa de campeões (Data Dragon)

**Files:**
- Create: `backend/src/performance/infrastructure/etl/riot/champion_map.py`
- Test: `backend/tests/performance/infrastructure/etl/riot/test_champion_map.py`

**Interfaces:**
- Produces: `ensure_champion_map(data_dir: Path, *, transport=None, force_refresh=False) -> dict[int, str]` (championId → nome). Consumido por `build_pool` (Task 6) e pela CLI (Task 8).

- [ ] **Step 1: Escrever os testes**

Crie `backend/tests/performance/infrastructure/etl/riot/test_champion_map.py`:

```python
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
```

- [ ] **Step 2: Rodar e confirmar falha**

Run: `pytest tests/performance/infrastructure/etl/riot/test_champion_map.py -v`
Expected: FAIL com `ModuleNotFoundError`.

- [ ] **Step 3: Implementar**

Crie `backend/src/performance/infrastructure/etl/riot/champion_map.py`:

```python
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
```

- [ ] **Step 4: Rodar e confirmar sucesso**

Run: `pytest tests/performance/infrastructure/etl/riot/test_champion_map.py -v`
Expected: 3 PASS.

- [ ] **Step 5: Ignorar o cache no git**

O cache (`backend/data/riot/champion_map.json`) é gerado, não deve ser commitado — mesmo tratamento dado aos CSVs da Oracle's Elixir. No `.gitignore` da raiz do repo, adicione junto do bloco existente:

```
backend/data/riot/*.json
```

- [ ] **Step 6: Commit**

```bash
git add src/performance/infrastructure/etl/riot/champion_map.py \
        tests/performance/infrastructure/etl/riot/test_champion_map.py \
        ../.gitignore
git commit -m "feat(performance): bootstrap championId->nome via Data Dragon (E2)"
```

---

### Task 6: `PuuidCache` + `service.py` (funções puras + `RiotSoloQService`)

**Files:**
- Create: `backend/src/performance/infrastructure/etl/riot/puuid_cache.py`
- Create: `backend/src/performance/infrastructure/etl/riot/service.py`
- Test: `backend/tests/performance/infrastructure/etl/riot/test_puuid_cache.py`
- Test: `backend/tests/performance/infrastructure/etl/riot/test_service_pure.py`
- Test: `backend/tests/performance/infrastructure/etl/riot/test_service.py`

**Interfaces:**
- Consumes: `ExternalIdentity` (`src/shared_kernel/identity.py`), `DataSource.RIOT_API`; `PlayerRiotIdentityRepo`/`RiotIdentity` (Task 2); `RiotApiClient`/`RiotApiAuthError` (Task 4).
- Produces: `PuuidCache(session).get(player_id) -> str | None`, `.put(player_id, puuid) -> None`; `SnapshotDraft`, `PoolEntryDraft`, `SyncStatus`, `SyncOutcome`, `SyncReport` (dataclasses/enum); `build_snapshot(player_id, platform, league_entries, today) -> SnapshotDraft`; `build_pool(mastery_entries, champion_map) -> list[PoolEntryDraft]`; `RiotSoloQService(identity, client, champion_map, puuid_cache, loader, today_fn=date.today)` com `sync_player(player_id) -> SyncOutcome` e `sync_many(player_ids) -> SyncReport`. `loader` é um duck-type com `upsert(snapshot: SnapshotDraft, pool: list[PoolEntryDraft]) -> None` (implementado na Task 7). Consumido pela CLI (Task 8).

- [ ] **Step 1: Escrever o teste do `PuuidCache`**

Crie `backend/tests/performance/infrastructure/etl/riot/test_puuid_cache.py`:

```python
from __future__ import annotations

import pytest

from src.performance.infrastructure.etl.riot.puuid_cache import PuuidCache
from src.roster.domain.entities import Player
from src.shared_kernel.identity import ExternalIdentity
from src.shared_kernel.value_objects import DataSource

pytestmark = pytest.mark.db


def _make_player(db_session, handle: str) -> int:
    p = Player(handle=handle, real_name=None, country=None, home_region_id=None,
               birth_year=None, primary_role=None, debut_year=None)
    db_session.add(p)
    db_session.flush()
    return p.id


def test_get_returns_none_when_not_cached(db_session):
    player_id = _make_player(db_session, "sem-cache")
    cache = PuuidCache(db_session)
    assert cache.get(player_id) is None


def test_put_then_get_round_trips(db_session):
    player_id = _make_player(db_session, "com-cache")
    cache = PuuidCache(db_session)

    cache.put(player_id, "puuid-xyz")

    assert cache.get(player_id) == "puuid-xyz"
    row = db_session.query(ExternalIdentity).filter_by(entity_id=player_id).one()
    assert row.source == DataSource.RIOT_API
    assert row.entity_type == "player"
    assert row.external_id == "puuid-xyz"
```

- [ ] **Step 2: Rodar e confirmar falha**

Run: `pytest tests/performance/infrastructure/etl/riot/test_puuid_cache.py -v`
Expected: FAIL com `ModuleNotFoundError`.

- [ ] **Step 3: Implementar `PuuidCache`**

Crie `backend/src/performance/infrastructure/etl/riot/puuid_cache.py`:

```python
"""Cache de PUUID sobre a tabela external_identity (E1) — reuso direto, sem
tabela nova. Sentido inverso de ExternalIdentityResolver (que resolve
id-externo -> interno criando no miss): aqui o player_id interno já é
conhecido (vem da fonte de identidade) e o que se cacheia é o PUUID
(external_id) associado a ele.

TD-E2-2: não detecta rebrand de Riot ID — se a fonte de identidade trocar o
riot_id de um player_id, o PUUID cacheado antigo continua sendo usado até a
linha ser apagada manualmente."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.shared_kernel.identity import ExternalIdentity
from src.shared_kernel.value_objects import DataSource


class PuuidCache:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get(self, player_id: int) -> str | None:
        return self._session.scalar(
            select(ExternalIdentity.external_id).where(
                ExternalIdentity.source == DataSource.RIOT_API,
                ExternalIdentity.entity_type == "player",
                ExternalIdentity.entity_id == player_id,
            )
        )

    def put(self, player_id: int, puuid: str) -> None:
        self._session.add(
            ExternalIdentity(
                source=DataSource.RIOT_API,
                external_id=puuid,
                entity_type="player",
                entity_id=player_id,
            )
        )
        self._session.flush()
```

- [ ] **Step 4: Rodar e confirmar sucesso**

Run: `pytest tests/performance/infrastructure/etl/riot/test_puuid_cache.py -v`
Expected: 2 PASS (requer Postgres: `docker compose up -d db`).

- [ ] **Step 5: Escrever os testes puros de `service.py`**

Crie `backend/tests/performance/infrastructure/etl/riot/test_service_pure.py`:

```python
from __future__ import annotations

from datetime import date

from src.performance.infrastructure.etl.riot.service import build_pool, build_snapshot


def test_build_snapshot_maps_solo_queue_entry():
    entries = [
        {"queueType": "RANKED_FLEX_SR", "tier": "GOLD", "rank": "I", "leaguePoints": 10},
        {"queueType": "RANKED_SOLO_5x5", "tier": "DIAMOND", "rank": "II", "leaguePoints": 42},
    ]

    snap = build_snapshot(7, "kr", entries, date(2026, 9, 5))

    assert snap.player_id == 7
    assert snap.snapshot_date == date(2026, 9, 5)
    assert snap.server_region == "kr"
    assert snap.rank_tier == "DIAMOND II"
    assert snap.lp == 42


def test_build_snapshot_unranked_when_no_solo_queue_entry():
    snap = build_snapshot(7, "kr", [], date(2026, 9, 5))

    assert snap.rank_tier is None
    assert snap.lp is None


def test_build_pool_maps_mastery_entries_via_champion_map():
    entries = [
        {"championId": 103, "championPoints": 500000},
        {"championId": 238, "championPoints": 12000},
    ]
    champion_map = {103: "Ahri", 238: "Zed"}

    pool = build_pool(entries, champion_map)

    assert {(p.champion_name, p.mastery_points) for p in pool} == {
        ("Ahri", 500000), ("Zed", 12000),
    }


def test_build_pool_falls_back_to_placeholder_name_for_unknown_champion():
    pool = build_pool([{"championId": 9999, "championPoints": 1}], champion_map={})

    assert pool[0].champion_name == "Unknown#9999"
    assert pool[0].mastery_points == 1
```

- [ ] **Step 6: Rodar e confirmar falha**

Run: `pytest tests/performance/infrastructure/etl/riot/test_service_pure.py -v`
Expected: FAIL com `ModuleNotFoundError`.

- [ ] **Step 7: Escrever os testes de `RiotSoloQService`**

Crie `backend/tests/performance/infrastructure/etl/riot/test_service.py`:

```python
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
```

- [ ] **Step 8: Rodar e confirmar falha**

Run: `pytest tests/performance/infrastructure/etl/riot/test_service.py -v`
Expected: FAIL com `ModuleNotFoundError`.

- [ ] **Step 9: Implementar `service.py`**

Crie `backend/src/performance/infrastructure/etl/riot/service.py`:

```python
"""Funções puras de mapeamento (build_snapshot, build_pool) + orquestração
por jogador (RiotSoloQService): identidade -> PUUID (cacheado) -> League-v4
+ Mastery-v4 -> drafts -> loader. As funções puras não importam httpx nem
SQLAlchemy — só dicts e dataclasses."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from enum import Enum
from typing import Protocol

from src.performance.infrastructure.etl.riot.client import RiotApiAuthError
from src.performance.infrastructure.etl.riot.identity import PlayerRiotIdentityRepo

_RANKED_SOLO_QUEUE = "RANKED_SOLO_5x5"


@dataclass(frozen=True)
class SnapshotDraft:
    player_id: int
    snapshot_date: date
    server_region: str
    rank_tier: str | None
    lp: int | None


@dataclass(frozen=True)
class PoolEntryDraft:
    champion_name: str
    mastery_points: int


class SyncStatus(str, Enum):
    SYNCED = "SYNCED"
    SKIPPED_NO_IDENTITY = "SKIPPED_NO_IDENTITY"
    SKIPPED_NOT_FOUND = "SKIPPED_NOT_FOUND"


@dataclass(frozen=True)
class SyncOutcome:
    player_id: int
    status: SyncStatus
    detail: str | None = None


@dataclass
class SyncReport:
    outcomes: list[SyncOutcome] = field(default_factory=list)
    aborted_reason: str | None = None

    def synced_count(self) -> int:
        return sum(1 for o in self.outcomes if o.status == SyncStatus.SYNCED)


class _SoloQLoader(Protocol):
    def upsert(self, snapshot: SnapshotDraft, pool: list[PoolEntryDraft]) -> None: ...


class _PuuidCache(Protocol):
    def get(self, player_id: int) -> str | None: ...
    def put(self, player_id: int, puuid: str) -> None: ...


class _Client(Protocol):
    def get_puuid(self, riot_id: str, platform: str) -> str | None: ...
    def get_league_entries(self, puuid: str, platform: str) -> list[dict]: ...
    def get_champion_mastery(self, puuid: str, platform: str) -> list[dict]: ...


def build_snapshot(
    player_id: int, platform: str, league_entries: list[dict], today: date
) -> SnapshotDraft:
    solo = next(
        (e for e in league_entries if e.get("queueType") == _RANKED_SOLO_QUEUE), None
    )
    if solo is None:
        return SnapshotDraft(player_id, today, platform, rank_tier=None, lp=None)
    return SnapshotDraft(
        player_id,
        today,
        platform,
        rank_tier=f"{solo['tier']} {solo['rank']}",
        lp=solo.get("leaguePoints"),
    )


def build_pool(mastery_entries: list[dict], champion_map: dict[int, str]) -> list[PoolEntryDraft]:
    drafts = []
    for entry in mastery_entries:
        champion_id = entry["championId"]
        name = champion_map.get(champion_id, f"Unknown#{champion_id}")
        drafts.append(PoolEntryDraft(champion_name=name, mastery_points=entry["championPoints"]))
    return drafts


class RiotSoloQService:
    def __init__(
        self,
        identity: PlayerRiotIdentityRepo,
        client: _Client,
        champion_map: dict[int, str],
        puuid_cache: _PuuidCache,
        loader: _SoloQLoader,
        today_fn=date.today,
    ) -> None:
        self._identity = identity
        self._client = client
        self._champion_map = champion_map
        self._puuid_cache = puuid_cache
        self._loader = loader
        self._today_fn = today_fn

    def sync_player(self, player_id: int) -> SyncOutcome:
        ident = self._identity.resolve(player_id)
        if ident is None:
            return SyncOutcome(player_id, SyncStatus.SKIPPED_NO_IDENTITY)

        puuid = self._puuid_cache.get(player_id)
        if puuid is None:
            puuid = self._client.get_puuid(ident.riot_id, ident.platform)
            if puuid is None:
                return SyncOutcome(player_id, SyncStatus.SKIPPED_NOT_FOUND, ident.riot_id)
            self._puuid_cache.put(player_id, puuid)

        league_entries = self._client.get_league_entries(puuid, ident.platform)
        mastery_entries = self._client.get_champion_mastery(puuid, ident.platform)

        snapshot = build_snapshot(player_id, ident.platform, league_entries, self._today_fn())
        pool = build_pool(mastery_entries, self._champion_map)
        self._loader.upsert(snapshot, pool)
        return SyncOutcome(player_id, SyncStatus.SYNCED)

    def sync_many(self, player_ids: list[int]) -> SyncReport:
        outcomes: list[SyncOutcome] = []
        for player_id in player_ids:
            try:
                outcomes.append(self.sync_player(player_id))
            except RiotApiAuthError as e:
                return SyncReport(outcomes, aborted_reason=str(e))
        return SyncReport(outcomes)
```

Nota: `RiotApiAuthError` importado de `client.py` é usado só pra `except` em `sync_many` — `sync_player` deixa propagar naturalmente (não precisa de import extra lá).

- [ ] **Step 10: Rodar e confirmar sucesso**

```bash
pytest tests/performance/infrastructure/etl/riot/test_service_pure.py -v
pytest tests/performance/infrastructure/etl/riot/test_service.py -v
```

Expected: 4 PASS + 6 PASS.

- [ ] **Step 11: Commit**

```bash
git add src/performance/infrastructure/etl/riot/puuid_cache.py \
        src/performance/infrastructure/etl/riot/service.py \
        tests/performance/infrastructure/etl/riot/test_puuid_cache.py \
        tests/performance/infrastructure/etl/riot/test_service_pure.py \
        tests/performance/infrastructure/etl/riot/test_service.py
git commit -m "feat(performance): PuuidCache + RiotSoloQService (E2)"
```

---

### Task 7: `RiotSoloQLoader`

**Files:**
- Create: `backend/src/performance/infrastructure/etl/riot/loader.py`
- Test: `backend/tests/performance/infrastructure/etl/riot/test_loader.py`

**Interfaces:**
- Consumes: `SnapshotDraft`, `PoolEntryDraft` (Task 6); `SoloQSnapshot`, `PlayerChampionPoolSoloq`, `Champion` (`src/performance/domain/entities.py`); `get_class` (`src/performance/infrastructure/etl/oracles_elixir/champion_class.py`).
- Produces: `RiotSoloQLoader(session).upsert(snapshot, pool) -> None` — satisfaz o protocolo `_SoloQLoader` de `service.py`. Consumido pela CLI (Task 8).

- [ ] **Step 1: Escrever os testes**

Crie `backend/tests/performance/infrastructure/etl/riot/test_loader.py`:

```python
from __future__ import annotations

from datetime import date

import pytest
from sqlalchemy import select

from src.performance.domain.entities import PlayerChampionPoolSoloq, SoloQSnapshot
from src.performance.infrastructure.etl.riot.loader import RiotSoloQLoader
from src.performance.infrastructure.etl.riot.service import PoolEntryDraft, SnapshotDraft
from src.roster.domain.entities import Player

pytestmark = pytest.mark.db


def _make_player(db_session, handle: str) -> int:
    p = Player(handle=handle, real_name=None, country=None, home_region_id=None,
               birth_year=None, primary_role=None, debut_year=None)
    db_session.add(p)
    db_session.flush()
    return p.id


def test_upsert_inserts_snapshot_and_pool(db_session):
    player_id = _make_player(db_session, "loader-p1")
    loader = RiotSoloQLoader(db_session)
    snapshot = SnapshotDraft(player_id, date(2026, 9, 5), "kr", "CHALLENGER I", 900)
    pool = [PoolEntryDraft("Ahri", 500000), PoolEntryDraft("Zed", 12000)]

    loader.upsert(snapshot, pool)
    db_session.flush()

    row = db_session.scalars(
        select(SoloQSnapshot).where(SoloQSnapshot.player_id == player_id)
    ).one()
    assert row.rank_tier == "CHALLENGER I"
    assert row.lp == 900
    pool_rows = db_session.scalars(
        select(PlayerChampionPoolSoloq).where(
            PlayerChampionPoolSoloq.player_soloq_snapshot_id == row.id
        )
    ).all()
    assert {(p.mastery_points) for p in pool_rows} == {500000, 12000}
    assert all(p.games == 0 and p.wins == 0 for p in pool_rows)  # MVP: mastery-only


def test_upsert_same_day_twice_updates_instead_of_duplicating(db_session):
    player_id = _make_player(db_session, "loader-p2")
    loader = RiotSoloQLoader(db_session)
    day = date(2026, 9, 5)

    loader.upsert(SnapshotDraft(player_id, day, "kr", "GOLD I", 10), [PoolEntryDraft("Ahri", 100)])
    db_session.flush()
    loader.upsert(SnapshotDraft(player_id, day, "kr", "GOLD II", 90), [PoolEntryDraft("Zed", 200)])
    db_session.flush()

    rows = db_session.scalars(
        select(SoloQSnapshot).where(SoloQSnapshot.player_id == player_id)
    ).all()
    assert len(rows) == 1
    assert rows[0].rank_tier == "GOLD II"

    pool_rows = db_session.scalars(
        select(PlayerChampionPoolSoloq).where(
            PlayerChampionPoolSoloq.player_soloq_snapshot_id == rows[0].id
        )
    ).all()
    assert [p.champion_id for p in pool_rows]  # pool antigo (Ahri) foi trocado pelo novo (Zed)
    names = {c.champion.name for c in pool_rows} if hasattr(pool_rows[0], "champion") else None
    assert len(pool_rows) == 1  # só o Zed sobrou — o Ahri foi apagado no re-upsert


def test_upsert_reuses_existing_champion_by_name(db_session):
    from src.performance.domain.entities import Champion

    existing = Champion(name="Ahri", primary_class=__import__(
        "src.shared_kernel.value_objects", fromlist=["ChampionClass"]
    ).ChampionClass.MAGE)
    db_session.add(existing)
    db_session.flush()

    player_id = _make_player(db_session, "loader-p3")
    loader = RiotSoloQLoader(db_session)
    loader.upsert(
        SnapshotDraft(player_id, date(2026, 9, 5), "kr", "GOLD I", 10),
        [PoolEntryDraft("Ahri", 100)],
    )
    db_session.flush()

    count = db_session.scalar(select(Champion).where(Champion.name == "Ahri"))
    all_ahri = db_session.scalars(select(Champion).where(Champion.name == "Ahri")).all()
    assert len(all_ahri) == 1
    assert all_ahri[0].id == existing.id
```

(A importação inline via `__import__` no terceiro teste é só pra evitar mais uma linha de import no topo — normalize para um import de módulo padrão no topo do arquivo: `from src.shared_kernel.value_objects import ChampionClass` e use `ChampionClass.MAGE` diretamente.)

- [ ] **Step 2: Rodar e confirmar falha**

Run: `pytest tests/performance/infrastructure/etl/riot/test_loader.py -v`
Expected: FAIL com `ModuleNotFoundError`.

- [ ] **Step 3: Implementar**

Crie `backend/src/performance/infrastructure/etl/riot/loader.py`:

```python
"""Upsert de um SnapshotDraft + pool de campeões, respeitando o
UniqueConstraint(player_id, snapshot_date). Não commita.

Rodar de novo no mesmo dia: ON CONFLICT atualiza o snapshot; o pool antigo
daquele snapshot é apagado e reinserido — mesmo padrão de DELETE do
recorte + re-INSERT usado por OracleElixirLoader."""
from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from src.performance.domain.entities import Champion, PlayerChampionPoolSoloq, SoloQSnapshot
from src.performance.infrastructure.etl.oracles_elixir.champion_class import get_class
from src.performance.infrastructure.etl.riot.service import PoolEntryDraft, SnapshotDraft


class RiotSoloQLoader:
    def __init__(self, session: Session) -> None:
        self._session = session

    def _get_or_create_champion_id(self, name: str) -> int:
        existing = self._session.scalar(select(Champion.id).where(Champion.name == name))
        if existing is not None:
            return existing
        champion = Champion(name=name, primary_class=get_class(name), release_year=None)
        self._session.add(champion)
        self._session.flush()
        return champion.id

    def upsert(self, snapshot: SnapshotDraft, pool: list[PoolEntryDraft]) -> None:
        stmt = pg_insert(SoloQSnapshot).values(
            player_id=snapshot.player_id,
            snapshot_date=snapshot.snapshot_date,
            server_region=snapshot.server_region,
            rank_tier=snapshot.rank_tier,
            lp=snapshot.lp,
        )
        stmt = stmt.on_conflict_do_update(
            index_elements=["player_id", "snapshot_date"],
            set_={
                "server_region": stmt.excluded.server_region,
                "rank_tier": stmt.excluded.rank_tier,
                "lp": stmt.excluded.lp,
            },
        ).returning(SoloQSnapshot.id)
        snapshot_id = self._session.execute(stmt).scalar_one()

        self._session.execute(
            delete(PlayerChampionPoolSoloq).where(
                PlayerChampionPoolSoloq.player_soloq_snapshot_id == snapshot_id
            )
        )
        for entry in pool:
            champion_id = self._get_or_create_champion_id(entry.champion_name)
            self._session.add(
                PlayerChampionPoolSoloq(
                    player_soloq_snapshot_id=snapshot_id,
                    champion_id=champion_id,
                    mastery_points=entry.mastery_points,
                )
            )
        self._session.flush()
```

- [ ] **Step 4: Rodar e confirmar sucesso**

Run: `pytest tests/performance/infrastructure/etl/riot/test_loader.py -v`
Expected: 3 PASS.

- [ ] **Step 5: Commit**

```bash
git add src/performance/infrastructure/etl/riot/loader.py \
        tests/performance/infrastructure/etl/riot/test_loader.py
git commit -m "feat(performance): RiotSoloQLoader — upsert idempotente por dia (E2)"
```

---

### Task 8: CLI `python -m scripts.etl_riot_soloq` + docs

**Files:**
- Create: `backend/scripts/etl_riot_soloq/__init__.py`
- Create: `backend/scripts/etl_riot_soloq/__main__.py`
- Test: `backend/tests/scripts/test_etl_riot_soloq_argparse.py`
- Test: `backend/tests/scripts/test_etl_riot_soloq.py`
- Modify: `backend/CLAUDE.md` (comando novo na seção de comandos)
- Modify: `docs/TECH_DEBT.md` (mover E2 de "próximo" pra "resolvido" no Backlog geral, quando a implementação e os testes estiverem verdes)

**Interfaces:**
- Consumes: `ensure_champion_map` (Task 5), `RiotApiClient` (Task 4), `FixtureIdentityRepo` (Task 2), `RiotSoloQLoader` (Task 7), `PuuidCache` (Task 6), `RiotSoloQService`/`SyncReport` (Task 6), `get_settings` (Task 1), `SessionLocal` (`src/shared_kernel/database.py`).
- Produces: `main(argv: list[str] | None = None) -> None` — entrypoint executável via `python -m scripts.etl_riot_soloq`.

- [ ] **Step 1: Criar o pacote**

```bash
mkdir -p backend/scripts/etl_riot_soloq
touch backend/scripts/etl_riot_soloq/__init__.py
```

- [ ] **Step 2: Escrever o teste de validação de flags (sem DB)**

Crie `backend/tests/scripts/test_etl_riot_soloq_argparse.py`:

```python
from __future__ import annotations

import pytest

from scripts.etl_riot_soloq.__main__ import main


def test_no_scope_flag_raises_system_exit():
    with pytest.raises(SystemExit, match="--player-id"):
        main([])
```

- [ ] **Step 3: Rodar e confirmar falha**

Run: `pytest tests/scripts/test_etl_riot_soloq_argparse.py -v`
Expected: FAIL com `ModuleNotFoundError`.

- [ ] **Step 4: Implementar a CLI**

Crie `backend/scripts/etl_riot_soloq/__main__.py`:

```python
"""python -m scripts.etl_riot_soloq — sincroniza rank/LP + pool de
campeões de solo queue via Riot API, pros jogadores que a fonte de
identidade (fixture_identity.py) sabe resolver.

    python -m scripts.etl_riot_soloq --all
    python -m scripts.etl_riot_soloq --player-id 7 --player-id 12
    python -m scripts.etl_riot_soloq --all --refresh-champion-map

Requer RIOT_API_KEY no .env (dev key expira em 24h — gere uma nova em
developer.riotgames.com quando for usar de novo). Fonte não-comercial,
sujeita a rate limit da Riot Games; projeto não endossado pela Riot.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from src.performance.infrastructure.etl.riot.champion_map import ensure_champion_map
from src.performance.infrastructure.etl.riot.client import RiotApiClient
from src.performance.infrastructure.etl.riot.fixture_identity import FixtureIdentityRepo
from src.performance.infrastructure.etl.riot.loader import RiotSoloQLoader
from src.performance.infrastructure.etl.riot.puuid_cache import PuuidCache
from src.performance.infrastructure.etl.riot.service import RiotSoloQService
from src.shared_kernel.config import get_settings
from src.shared_kernel.database import SessionLocal

_DATA_DIR = Path("data/riot")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="scripts.etl_riot_soloq")
    parser.add_argument("--player-id", type=int, action="append", help="repetível")
    parser.add_argument(
        "--all", action="store_true",
        help="todo player_id que a fonte de identidade resolve",
    )
    parser.add_argument("--refresh-champion-map", action="store_true")
    args = parser.parse_args(argv)

    if not args.all and not args.player_id:
        raise SystemExit("informe --player-id (repetível) ou --all")

    settings = get_settings()
    if not settings.riot_api_key:
        raise SystemExit("RIOT_API_KEY não configurada — defina no .env")

    champion_map = ensure_champion_map(_DATA_DIR, force_refresh=args.refresh_champion_map)
    identity = FixtureIdentityRepo()
    player_ids = identity.all_known_player_ids() if args.all else args.player_id

    client = RiotApiClient(settings.riot_api_key)
    session = SessionLocal()
    try:
        service = RiotSoloQService(
            identity, client, champion_map, PuuidCache(session), RiotSoloQLoader(session)
        )
        report = service.sync_many(player_ids)
        session.commit()
    finally:
        client.close()
        session.close()

    print("Riot solo queue ETL")
    for outcome in report.outcomes:
        suffix = f" ({outcome.detail})" if outcome.detail else ""
        print(f"  player {outcome.player_id}: {outcome.status.value}{suffix}")
    print(f"  sincronizados: {report.synced_count()}/{len(player_ids)}")
    if report.aborted_reason:
        raise SystemExit(f"abortado: {report.aborted_reason}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 5: Rodar e confirmar sucesso do teste de flags**

Run: `pytest tests/scripts/test_etl_riot_soloq_argparse.py -v`
Expected: 1 PASS.

- [ ] **Step 6: Escrever o teste de integração da CLI (com DB, tudo mockado)**

Crie `backend/tests/scripts/test_etl_riot_soloq.py`:

```python
from __future__ import annotations

import pytest

import scripts.etl_riot_soloq.__main__ as cli
from src.performance.infrastructure.etl.riot.identity import RiotIdentity
from src.roster.domain.entities import Player
from src.shared_kernel.config import Settings

pytestmark = pytest.mark.db


class _FakeClient:
    def __init__(self, api_key: str) -> None:
        pass

    def close(self) -> None:
        pass

    def get_puuid(self, riot_id: str, platform: str) -> str | None:
        return "puuid-cli-test"

    def get_league_entries(self, puuid: str, platform: str) -> list[dict]:
        return [{"queueType": "RANKED_SOLO_5x5", "tier": "GOLD", "rank": "III", "leaguePoints": 15}]

    def get_champion_mastery(self, puuid: str, platform: str) -> list[dict]:
        return [{"championId": 103, "championPoints": 1000}]


def test_main_all_syncs_every_fixture_player(db_session, monkeypatch, capsys):
    player = Player(handle="cli-p1", real_name=None, country=None, home_region_id=None,
                     birth_year=None, primary_role=None, debut_year=None)
    db_session.add(player)
    db_session.flush()
    db_session.commit()  # a CLI abre sua própria Session; precisa estar commitado

    monkeypatch.setattr(
        "src.performance.infrastructure.etl.riot.fixture_identity._FIXTURE",
        {player.id: RiotIdentity("Faker#KR1", "kr")},
    )
    monkeypatch.setattr(cli, "get_settings", lambda: Settings(riot_api_key="fake-key"))
    monkeypatch.setattr(cli, "ensure_champion_map", lambda *a, **k: {103: "Ahri"})
    monkeypatch.setattr(cli, "RiotApiClient", _FakeClient)

    cli.main(["--all"])

    out = capsys.readouterr().out
    assert "SYNCED" in out
    assert "sincronizados: 1/1" in out


def test_main_raises_when_riot_api_key_missing(monkeypatch):
    monkeypatch.setattr(cli, "get_settings", lambda: Settings(riot_api_key=None))
    with pytest.raises(SystemExit, match="RIOT_API_KEY"):
        cli.main(["--all"])
```

- [ ] **Step 7: Rodar e confirmar sucesso**

Run: `pytest tests/scripts/test_etl_riot_soloq.py -v`
Expected: 2 PASS (requer Postgres no ar).

Nota: `test_main_all_syncs_every_fixture_player` faz `db_session.commit()` no meio do teste porque a CLI abre sua própria `Session` (via `SessionLocal()`) — precisa que o `Player` já esteja persistido antes da CLI rodar. Isso quebra o isolamento por-teste padrão (`db_session` normalmente reverte no teardown); ao final do teste, adicione limpeza explícita:

```python
    db_session.query(Player).filter_by(id=player.id).delete()
    db_session.commit()
```

(Adicione essa limpeza real no final de `test_main_all_syncs_every_fixture_player`, dentro do arquivo criado no Step 6, antes de considerar o teste pronto.)

- [ ] **Step 8: Atualizar `backend/CLAUDE.md`**

Adicione à lista de comandos backend, junto de `python -m scripts.etl_oracles_elixir`:

```
python -m scripts.etl_riot_soloq --all         # sincroniza solo queue via Riot API (RIOT_API_KEY no .env)
```

- [ ] **Step 9: Rodar a suíte completa e o ciclo de migration**

```bash
cd backend
pytest -q
alembic check
```

Expected: todos os testes verdes (contagem cresce em ~28 sobre a baseline), `alembic check` limpo.

- [ ] **Step 10: Atualizar `docs/TECH_DEBT.md`**

Na seção `## Backlog geral (pós-M3)`, mova a entrada **1. E2** pra `## Resolvidos` com uma linha curta descrevendo o que foi entregue (identidade por porta/fixture, cache de PUUID via `external_identity`, mastery-only, upsert idempotente por dia, CLI `etl_riot_soloq`) e liste os débitos que ficaram abertos (TD-E2-1 games/wins reais, TD-E2-2 rebrand de Riot ID não detectado, TD-E2-3 LPL/China fora de alcance, TD-E2-4 identidade 1:1). Reordene a lista restante (E3 vira 1, Rating v2 vira 2, M4 continua último).

- [ ] **Step 11: Commit final**

```bash
git add scripts/etl_riot_soloq/ tests/scripts/test_etl_riot_soloq*.py CLAUDE.md ../docs/TECH_DEBT.md
git commit -m "feat(scripts): CLI etl_riot_soloq + docs (E2 completo)"
```

---

## Passos manuais do usuário (fora do escopo dos subagentes)

1. `cd backend && alembic upgrade head` (se ainda não tiver aplicado a 0010).
2. Gerar uma dev key em developer.riotgames.com (expira em 24h) e setar `RIOT_API_KEY=...` no `.env`.
3. Editar `backend/src/performance/infrastructure/etl/riot/fixture_identity.py` (`_FIXTURE`) com `player_id`s reais do seu banco + Riot ID + platform.
4. `python -m scripts.etl_riot_soloq --all`.
