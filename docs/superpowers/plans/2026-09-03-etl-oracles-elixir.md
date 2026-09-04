# ETL Oracle's Elixir (sub-projeto E1) — Plano de Implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ingerir os CSVs anuais da Oracle's Elixir num recorte parametrizável (allowlist de liga + anos) e popular `regions`/`leagues`/`seasons`/`teams`/`team_seasons`/`players`/`champions`/`player_seasons`/`player_champion_pool_pro` com dados reais de pro play, de forma idempotente.

**Architecture:** Domínio puro (`performance/domain/etl.py`) faz o parse-agnóstico e a agregação (as 7 métricas + `consistency_score`); infraestrutura (`performance/infrastructure/etl/`) faz CSV (`pandas`) e DB (upsert via tabela `external_identity`). Um entrypoint `python -m scripts.etl_oracles_elixir` amarra os 4 estágios numa transação.

**Tech Stack:** Python 3.12, SQLAlchemy 2.0, pandas 2.2, Alembic, pytest.

**Spec:** `docs/superpowers/specs/2026-09-03-etl-oracles-elixir-design.md`

## Global Constraints

- Python 3.12; SQLAlchemy 2.0 declarativo (`Mapped[...]`, `mapped_column`, `from __future__ import annotations`).
- `performance/domain/etl.py` **NÃO importa** `sqlalchemy` nem `pandas`. `pandas` só em `reader.py`. `Session` só em `identity.py` e `loader.py`.
- Models são a fonte de verdade do schema. Migration `0005` autogerada de `Base.metadata` e revisada à mão; `alembic check` limpo depois.
- `data_source_enum` (criado pela 0001) é **reusado, nunca re-criado**: `postgresql.ENUM(..., name='data_source', create_type=False)` e **sem** `.create()`.
- `external_identity` só mapeia `entity_type` `"player"` / `"team"` / `"champion"`. `regions`/`leagues`/`seasons`/`team_seasons` resolvem por chave natural existente.
- ETL nunca commita dentro de `loader.py` / `identity.py` — só o entrypoint (`__main__.py`).
- Sem HTTP em nenhum ponto de E1.
- Testes que precisam de Postgres: `@pytest.mark.db`.
- Não quebrar `scripts/seed` — coexiste (dados sintéticos pros testes rápidos). `_db_baseline` continua truncando tudo.
- Todo `player_seasons` escrito com `source = DataSource.ORACLES_ELIXIR`.
- Rodar tudo de dentro de `backend/`. Imports absolutos a partir de `src.` / `scripts.`.
- Sem linter configurado; siga o estilo dos arquivos vizinhos (aspas duplas, `from __future__ import annotations` no topo).

---

## File Structure

| Arquivo | Responsabilidade |
|---|---|
| `backend/src/shared_kernel/identity.py` | Model `ExternalIdentity` (tabela `external_identity`) |
| `backend/alembic/versions/0005_external_identity.py` | Migration: cria `external_identity` |
| `backend/alembic/env.py` | +1 linha de import do novo model |
| `backend/src/performance/domain/etl.py` | Puro: `GameRow`, `ChampPoolAgg`, `PlayerSeasonAgg`, `SeasonBounds`, `AggregateResult`, `consistency_score()`, `aggregate()` |
| `backend/src/performance/infrastructure/etl/__init__.py` | Vazio |
| `backend/src/performance/infrastructure/etl/identity.py` | `ExternalIdentityResolver` |
| `backend/src/performance/infrastructure/etl/oracles_elixir/__init__.py` | Vazio |
| `backend/src/performance/infrastructure/etl/oracles_elixir/config.py` | `OEConfig` dataclass |
| `backend/src/performance/infrastructure/etl/oracles_elixir/league_map.py` | `LEAGUE_ALIASES`, `REGION_BY_LEAGUE` |
| `backend/src/performance/infrastructure/etl/oracles_elixir/champion_class.py` | `CHAMPION_CLASS`, `DEFAULT_CLASS`, `get_class()` |
| `backend/src/performance/infrastructure/etl/oracles_elixir/reader.py` | `read()`, `ReadResult`, `OESchemaError` |
| `backend/src/performance/infrastructure/etl/oracles_elixir/loader.py` | `OracleElixirLoader`, `LoadReport` |
| `backend/scripts/etl_oracles_elixir/__init__.py` | Vazio |
| `backend/scripts/etl_oracles_elixir/__main__.py` | CLI |
| `backend/data/oracles_elixir/.gitkeep` | Placeholder do dir gitignored |
| `backend/tests/fixtures/oe_sample.csv` | Fixture dos testes de `reader`/`loader`/entrypoint |
| `backend/tests/performance/domain/test_etl.py` | Testes de `consistency_score` + `aggregate` |
| `backend/tests/performance/infrastructure/etl/test_league_map.py` | Testes dos mapas estáticos |
| `backend/tests/performance/infrastructure/etl/test_reader.py` | Testes de `read()` |
| `backend/tests/performance/infrastructure/etl/test_identity.py` | Testes de `ExternalIdentityResolver` (`db`) |
| `backend/tests/performance/infrastructure/etl/test_loader.py` | Testes de `OracleElixirLoader` (`db`) |
| `backend/tests/scripts/test_etl_oracles_elixir.py` | Smoke do entrypoint (`db`) |
| `backend/tests/test_migrations.py` | +`external_identity` no set |
| `backend/tests/conftest.py` | +`external_identity` no `_ALL_TABLES` |
| `docs/TECH_DEBT.md` | TD-24..TD-29 |
| `CLAUDE.md`, `README.md` | Nota do ETL + contagem de tabelas |

---

### Task 1: Migration 0005 + model `ExternalIdentity`

**Files:**
- Create: `backend/src/shared_kernel/identity.py`
- Create: `backend/alembic/versions/0005_external_identity.py`
- Modify: `backend/alembic/env.py` (bloco de imports de models, após a linha `import src.rating.domain.entities`)
- Modify: `backend/tests/conftest.py:29-38` (tupla `_ALL_TABLES`)
- Modify: `backend/tests/test_migrations.py:6-13` (set `EXPECTED_TABLES`)
- Test: `backend/tests/test_migrations.py`

**Interfaces:**
- Consumes: `src.shared_kernel.database.Base`, `src.shared_kernel.sql_types.data_source_enum`, `src.shared_kernel.value_objects.DataSource`
- Produces: `ExternalIdentity` model (tabela `external_identity`, colunas `id, source, external_id, entity_type, entity_id, created_at`); `UniqueConstraint("source","external_id", name="uq_external_identity_source_ext")`; `Index("idx_external_identity_entity","entity_type","entity_id")`

- [ ] **Step 1: Write the model**

Create `backend/src/shared_kernel/identity.py`:

```python
"""Mapa id-externo -> id interno, usado pelo ETL de ingestão.

Tabela genérica: liga um id de fonte externa (oe:player:..., PUUID Riot,
página Leaguepedia) ao id da nossa entidade. Sem FK em entity_id — aponta pra
players, teams ou champions conforme entity_type; a invariante é garantida
pelo ETL, não pelo banco (ver TD-28).
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Index, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from src.shared_kernel.database import Base
from src.shared_kernel.sql_types import data_source_enum
from src.shared_kernel.value_objects import DataSource


class ExternalIdentity(Base):
    __tablename__ = "external_identity"
    __table_args__ = (
        UniqueConstraint(
            "source", "external_id", name="uq_external_identity_source_ext"
        ),
        Index("idx_external_identity_entity", "entity_type", "entity_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    source: Mapped[DataSource] = mapped_column(data_source_enum)
    external_id: Mapped[str] = mapped_column(String(128))
    entity_type: Mapped[str] = mapped_column(String(32))  # "player" | "team" | "champion"
    entity_id: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
```

- [ ] **Step 2: Register the model in alembic env**

In `backend/alembic/env.py`, after `import src.rating.domain.entities  # noqa: F401,E402`, add:

```python
import src.shared_kernel.identity  # noqa: F401,E402
```

- [ ] **Step 3: Write the migration**

Create `backend/alembic/versions/0005_external_identity.py`:

```python
"""external_identity: mapa id-externo -> id interno pro ETL

Tabela genérica (source, external_id, entity_type, entity_id) ligando um id de
fonte externa ao id da nossa entidade correspondente. Sem FK em entity_id —
aponta pra players, teams ou champions conforme entity_type; invariante
garantida pelo ETL (TD-28).

Reusa o ENUM data_source já materializado pela 0001 (create_type=False, sem
chamada a .create()).

Revision ID: 0005
Revises: 0004
Create Date: 2026-09-03 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '0005'
down_revision: Union[str, Sequence[str], None] = '0004'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

data_source = postgresql.ENUM(
    'LEAGUEPEDIA', 'ORACLES_ELIXIR', 'RIOT_API', 'MANUAL',
    name='data_source', create_type=False,
)


def upgrade() -> None:
    op.create_table(
        'external_identity',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('source', data_source, nullable=False),
        sa.Column('external_id', sa.String(length=128), nullable=False),
        sa.Column('entity_type', sa.String(length=32), nullable=False),
        sa.Column('entity_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True),
                  server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_external_identity')),
        sa.UniqueConstraint('source', 'external_id',
                            name='uq_external_identity_source_ext'),
    )
    op.create_index('idx_external_identity_entity', 'external_identity',
                    ['entity_type', 'entity_id'], unique=False)


def downgrade() -> None:
    op.drop_index('idx_external_identity_entity', table_name='external_identity')
    op.drop_table('external_identity')
```

- [ ] **Step 4: Update conftest `_ALL_TABLES`**

In `backend/tests/conftest.py`, change the comment `# Todas as 18 tabelas` to `# Todas as 19 tabelas` and add `"external_identity",` as the first element of the `_ALL_TABLES` tuple (order only matters for readability — `CASCADE` handles FK):

```python
_ALL_TABLES = (
    "external_identity",
    "league_runs",
    "team_season_overall",
    ...
)
```

- [ ] **Step 5: Update `test_migrations.py`**

In `backend/tests/test_migrations.py`, add `"external_identity"` to `EXPECTED_TABLES`.

- [ ] **Step 6: Run migration + tests**

Run: `cd backend && alembic upgrade head`
Expected: applies `0005`, no error.

Run: `cd backend && alembic check`
Expected: `No new upgrade operations detected.`

Run: `cd backend && python -m pytest tests/test_migrations.py -v`
Expected: all pass, including `test_upgrade_creates_every_table`.

Run: `cd backend && alembic downgrade 0004 && alembic upgrade head`
Expected: clean down + up cycle.

- [ ] **Step 7: Commit**

```bash
git add backend/src/shared_kernel/identity.py backend/alembic/versions/0005_external_identity.py backend/alembic/env.py backend/tests/conftest.py backend/tests/test_migrations.py
git commit -m "feat(shared_kernel): tabela external_identity + migration 0005"
```

---

### Task 2: `domain/etl.py` — dataclasses + `consistency_score`

**Files:**
- Create: `backend/src/performance/domain/etl.py`
- Test: `backend/tests/performance/domain/test_etl.py`

**Interfaces:**
- Consumes: `src.shared_kernel.value_objects.Role`
- Produces:
  - `GameRow` (frozen dataclass): `gameid:str, league:str, year:int, split:str, date:datetime.date, patch:str, playerid:str, playername:str, teamid:str, teamname:str, role:Role, champion:str, result:int, kills:int, deaths:int, assists:int, teamkills:int, gamelength:int, minionkills:int, monsterkills:int, visionscore:int, earnedgoldshare:float, damageshare:float`
  - `ChampPoolAgg` (frozen): `champion:str, games:int, wins:int, patch_min:str, patch_max:str`
  - `PlayerSeasonAgg` (frozen): `playerid:str, playername:str, teamid:str, teamname:str, league:str, year:int, split:str, role:Role, games_played:int, kda:float, cs_per_min:float, gold_share:float, damage_share:float, kill_participation:float, vision_score_per_min:float, consistency_score:float, champ_pool:tuple[ChampPoolAgg, ...]`
  - `SeasonBounds` (frozen): `league:str, year:int, split:str, patch_start:str, patch_end:str, start_date:datetime.date, end_date:datetime.date`
  - `AggregateResult` (frozen): `player_seasons:tuple[PlayerSeasonAgg, ...], seasons:tuple[SeasonBounds, ...]`
  - `consistency_score(kdas: list[float]) -> float`

- [ ] **Step 1: Write the failing test**

Create `backend/tests/performance/domain/test_etl.py`:

```python
from __future__ import annotations

import pytest

from src.performance.domain.etl import consistency_score


@pytest.mark.parametrize(
    "kdas, expected",
    [
        ([3.0], 50.0),                      # N<2 -> neutro
        ([], 50.0),                         # vazio -> neutro
        ([2.0, 2.0, 2.0], 100.0),           # cv=0 -> perfeito
        ([0.0, 0.0], 0.0),                  # mean=0 -> 0
    ],
)
def test_consistency_score_edge_cases(kdas, expected):
    assert consistency_score(kdas) == expected


def test_consistency_score_volatile_below_stable():
    stable = consistency_score([4.0, 4.2, 3.8, 4.1])
    volatile = consistency_score([1.0, 9.0, 0.5, 8.0])
    assert stable > volatile
    assert 0.0 <= volatile <= 100.0
    assert 0.0 <= stable <= 100.0
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && python -m pytest tests/performance/domain/test_etl.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'src.performance.domain.etl'`

- [ ] **Step 3: Write `domain/etl.py` (dataclasses + `consistency_score` only)**

Create `backend/src/performance/domain/etl.py`:

```python
"""Núcleo puro do ETL: agregação de linhas de game em perfis de player-season.

Sem I/O, sem SQLAlchemy, sem pandas. Toda a matemática das 7 métricas e do
consistency_score vive aqui e é testável sem banco.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import date
from statistics import mean, pstdev

from src.shared_kernel.value_objects import Role

_ROLE_ORDER = {Role.TOP: 0, Role.JUNGLE: 1, Role.MID: 2, Role.ADC: 3, Role.SUPPORT: 4}


@dataclass(frozen=True)
class GameRow:
    gameid: str
    league: str          # nome canônico já resolvido
    year: int
    split: str
    date: date
    patch: str           # normalizado "NN.MM" (minor zero-pad)
    playerid: str        # oe:player:...
    playername: str
    teamid: str          # oe:team:...
    teamname: str
    role: Role
    champion: str
    result: int          # 0 | 1
    kills: int
    deaths: int
    assists: int
    teamkills: int
    gamelength: int      # segundos
    minionkills: int
    monsterkills: int
    visionscore: int
    earnedgoldshare: float   # 0..1
    damageshare: float       # 0..1


@dataclass(frozen=True)
class ChampPoolAgg:
    champion: str
    games: int
    wins: int
    patch_min: str
    patch_max: str


@dataclass(frozen=True)
class PlayerSeasonAgg:
    playerid: str
    playername: str
    teamid: str
    teamname: str
    league: str
    year: int
    split: str
    role: Role
    games_played: int
    kda: float
    cs_per_min: float
    gold_share: float
    damage_share: float
    kill_participation: float
    vision_score_per_min: float
    consistency_score: float
    champ_pool: tuple[ChampPoolAgg, ...]


@dataclass(frozen=True)
class SeasonBounds:
    league: str
    year: int
    split: str
    patch_start: str
    patch_end: str
    start_date: date
    end_date: date


@dataclass(frozen=True)
class AggregateResult:
    player_seasons: tuple[PlayerSeasonAgg, ...]
    seasons: tuple[SeasonBounds, ...]


def consistency_score(kdas: list[float]) -> float:
    """Inverso do coeficiente de variação do KDA por game, escala 0-100.

    N<2 -> 50.0 (neutro). mean==0 -> 0.0. Senão clamp(100*(1 - pstdev/mean)).
    """
    if len(kdas) < 2:
        return 50.0
    m = mean(kdas)
    if m == 0:
        return 0.0
    cv = pstdev(kdas) / m
    return max(0.0, min(100.0, 100.0 * (1.0 - cv)))
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd backend && python -m pytest tests/performance/domain/test_etl.py -v`
Expected: PASS (6 casos)

- [ ] **Step 5: Commit**

```bash
git add backend/src/performance/domain/etl.py backend/tests/performance/domain/test_etl.py
git commit -m "feat(performance): domain/etl — dataclasses + consistency_score"
```

---

### Task 3: `domain/etl.py` — `aggregate()`

**Files:**
- Modify: `backend/src/performance/domain/etl.py` (add `aggregate()` + helpers)
- Modify: `backend/tests/performance/domain/test_etl.py` (add aggregate tests)

**Interfaces:**
- Consumes: `GameRow`, `PlayerSeasonAgg`, `ChampPoolAgg`, `SeasonBounds`, `AggregateResult`, `consistency_score` (Task 2)
- Produces: `aggregate(rows: list[GameRow]) -> AggregateResult`

- [ ] **Step 1: Write the failing test**

Add to `backend/tests/performance/domain/test_etl.py`:

```python
from datetime import date

from src.performance.domain.etl import GameRow, aggregate
from src.shared_kernel.value_objects import Role


def _row(**kw) -> GameRow:
    base = dict(
        gameid="g1", league="LCK", year=2024, split="Spring",
        date=date(2024, 1, 17), patch="14.01",
        playerid="oe:player:faker", playername="Faker",
        teamid="oe:team:t1", teamname="T1",
        role=Role.MID, champion="Azir", result=1,
        kills=4, deaths=1, assists=6, teamkills=15, gamelength=1800,
        minionkills=280, monsterkills=20, visionscore=45,
        earnedgoldshare=0.25, damageshare=0.30,
    )
    base.update(kw)
    return GameRow(**base)


def test_aggregate_one_player_two_games():
    rows = [
        _row(gameid="g1", champion="Azir", result=1, kills=4, deaths=1, assists=6,
             teamkills=15, gamelength=1800, minionkills=280, monsterkills=20,
             visionscore=45, earnedgoldshare=0.25, damageshare=0.30, patch="14.01"),
        _row(gameid="g2", champion="Orianna", result=0, kills=2, deaths=3, assists=4,
             teamkills=10, gamelength=1200, minionkills=180, monsterkills=10,
             visionscore=30, earnedgoldshare=0.23, damageshare=0.28, patch="14.03"),
    ]
    res = aggregate(rows)

    assert len(res.player_seasons) == 1
    ps = res.player_seasons[0]
    assert ps.playerid == "oe:player:faker"
    assert ps.role == Role.MID
    assert ps.games_played == 2
    # kda = (4+2 + 6+4) / max(1+3, 1) = 16 / 4 = 4.0
    assert ps.kda == pytest.approx(4.0)
    # cs_per_min = (280+20 + 180+10) / ((1800+1200)/60) = 490 / 50 = 9.8
    assert ps.cs_per_min == pytest.approx(9.8)
    # gold_share = mean(0.25, 0.23) = 0.24
    assert ps.gold_share == pytest.approx(0.24)
    # damage_share = mean(0.30, 0.28) = 0.29
    assert ps.damage_share == pytest.approx(0.29)
    # kill_participation = (10 + 6) / max(15+10, 1) = 16 / 25 = 0.64
    assert ps.kill_participation == pytest.approx(0.64)
    # vspm = (45+30) / ((1800+1200)/60) = 75 / 50 = 1.5
    assert ps.vision_score_per_min == pytest.approx(1.5)
    assert 0.0 <= ps.consistency_score <= 100.0

    pool = {c.champion: c for c in ps.champ_pool}
    assert pool["Azir"].games == 1 and pool["Azir"].wins == 1
    assert pool["Orianna"].games == 1 and pool["Orianna"].wins == 0


def test_aggregate_role_is_modal_with_tiebreak():
    rows = [
        _row(gameid="g1", role=Role.MID),
        _row(gameid="g2", role=Role.ADC),
    ]
    # empate 1-1 -> menor _ROLE_ORDER (MID=2 < ADC=3)
    assert aggregate(rows).player_seasons[0].role == Role.MID


def test_aggregate_season_bounds():
    rows = [
        _row(gameid="g1", date=date(2024, 1, 17), patch="14.01"),
        _row(gameid="g2", date=date(2024, 3, 30), patch="14.06"),
    ]
    res = aggregate(rows)
    assert len(res.seasons) == 1
    sb = res.seasons[0]
    assert (sb.league, sb.year, sb.split) == ("LCK", 2024, "Spring")
    assert sb.patch_start == "14.01" and sb.patch_end == "14.06"
    assert sb.start_date == date(2024, 1, 17) and sb.end_date == date(2024, 3, 30)


def test_aggregate_champ_pool_patch_range():
    rows = [
        _row(gameid="g1", champion="Azir", patch="14.01", result=1),
        _row(gameid="g2", champion="Azir", patch="14.05", result=0),
    ]
    cp = aggregate(rows).player_seasons[0].champ_pool[0]
    assert cp.champion == "Azir" and cp.games == 2 and cp.wins == 1
    assert cp.patch_min == "14.01" and cp.patch_max == "14.05"


def test_aggregate_playername_from_latest_row():
    rows = [
        _row(gameid="g1", date=date(2024, 1, 1), playername="OldName"),
        _row(gameid="g2", date=date(2024, 6, 1), playername="NewName"),
    ]
    assert aggregate(rows).player_seasons[0].playername == "NewName"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && python -m pytest tests/performance/domain/test_etl.py -v -k aggregate`
Expected: FAIL — `ImportError: cannot import name 'aggregate'`

- [ ] **Step 3: Implement `aggregate()`**

Append to `backend/src/performance/domain/etl.py`:

```python
def _modal_role(rows: list[GameRow]) -> Role:
    counts = Counter(r.role for r in rows)
    top = max(counts.values())
    tied = [role for role, c in counts.items() if c == top]
    return min(tied, key=lambda r: _ROLE_ORDER[r])


def _champ_pool(rows: list[GameRow]) -> tuple[ChampPoolAgg, ...]:
    by_champ: dict[str, list[GameRow]] = {}
    for r in rows:
        by_champ.setdefault(r.champion, []).append(r)
    pool = [
        ChampPoolAgg(
            champion=champ,
            games=len(grp),
            wins=sum(r.result for r in grp),
            patch_min=min(r.patch for r in grp),
            patch_max=max(r.patch for r in grp),
        )
        for champ, grp in by_champ.items()
    ]
    return tuple(sorted(pool, key=lambda c: c.champion))


def _player_season(key: tuple[str, str, int, str], rows: list[GameRow]) -> PlayerSeasonAgg:
    playerid, teamid, year, split = key
    latest = max(rows, key=lambda r: r.date)
    minutes = sum(r.gamelength for r in rows) / 60.0
    sum_ka = sum(r.kills + r.assists for r in rows)
    sum_deaths = sum(r.deaths for r in rows)
    sum_teamkills = sum(r.teamkills for r in rows)
    kdas = [(r.kills + r.assists) / max(r.deaths, 1) for r in rows]
    return PlayerSeasonAgg(
        playerid=playerid,
        playername=latest.playername,
        teamid=teamid,
        teamname=latest.teamname,
        league=latest.league,
        year=year,
        split=split,
        role=_modal_role(rows),
        games_played=len(rows),
        kda=sum_ka / max(sum_deaths, 1),
        cs_per_min=sum(r.minionkills + r.monsterkills for r in rows) / minutes,
        gold_share=mean(r.earnedgoldshare for r in rows),
        damage_share=mean(r.damageshare for r in rows),
        kill_participation=sum_ka / max(sum_teamkills, 1),
        vision_score_per_min=sum(r.visionscore for r in rows) / minutes,
        consistency_score=consistency_score(kdas),
        champ_pool=_champ_pool(rows),
    )


def _season_bounds(rows: list[GameRow]) -> tuple[SeasonBounds, ...]:
    by_season: dict[tuple[str, int, str], list[GameRow]] = {}
    for r in rows:
        by_season.setdefault((r.league, r.year, r.split), []).append(r)
    out = [
        SeasonBounds(
            league=league,
            year=year,
            split=split,
            patch_start=min(r.patch for r in grp),
            patch_end=max(r.patch for r in grp),
            start_date=min(r.date for r in grp),
            end_date=max(r.date for r in grp),
        )
        for (league, year, split), grp in by_season.items()
    ]
    return tuple(sorted(out, key=lambda s: (s.league, s.year, s.split)))


def aggregate(rows: list[GameRow]) -> AggregateResult:
    """Agrupa GameRow por (playerid, teamid, year, split) -> 1 PlayerSeasonAgg cada."""
    by_ps: dict[tuple[str, str, int, str], list[GameRow]] = {}
    for r in rows:
        by_ps.setdefault((r.playerid, r.teamid, r.year, r.split), []).append(r)
    player_seasons = tuple(
        _player_season(key, grp)
        for key, grp in sorted(by_ps.items())
    )
    return AggregateResult(
        player_seasons=player_seasons,
        seasons=_season_bounds(rows),
    )
```

Note: `minutes == 0` is impossible for `complete` OE rows (`gamelength` always > 0). If a group somehow has `minutes == 0`, `ZeroDivisionError` propagates — acceptable, it signals corrupt input the reader should have dropped.

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd backend && python -m pytest tests/performance/domain/test_etl.py -v`
Expected: PASS (all)

- [ ] **Step 5: Commit**

```bash
git add backend/src/performance/domain/etl.py backend/tests/performance/domain/test_etl.py
git commit -m "feat(performance): domain/etl — aggregate() groupby + 7 métricas"
```

---

### Task 4: mapas estáticos — `league_map.py`, `champion_class.py`, `config.py`

**Files:**
- Create: `backend/src/performance/infrastructure/etl/__init__.py` (vazio)
- Create: `backend/src/performance/infrastructure/etl/oracles_elixir/__init__.py` (vazio)
- Create: `backend/src/performance/infrastructure/etl/oracles_elixir/league_map.py`
- Create: `backend/src/performance/infrastructure/etl/oracles_elixir/champion_class.py`
- Create: `backend/src/performance/infrastructure/etl/oracles_elixir/config.py`
- Create: `backend/tests/performance/infrastructure/__init__.py` … (garantir `__init__.py` em `tests/performance/infrastructure/`, `tests/performance/infrastructure/etl/`)
- Test: `backend/tests/performance/infrastructure/etl/test_league_map.py`

**Interfaces:**
- Consumes: `src.shared_kernel.value_objects.ChampionClass`
- Produces:
  - `league_map.LEAGUE_ALIASES: dict[str, str]` (raw OE league -> canônico)
  - `league_map.REGION_BY_LEAGUE: dict[str, tuple[str, str]]` (canônico -> (region_code, region_name))
  - `league_map.canonical_league(raw: str) -> str` (usa `LEAGUE_ALIASES`, fallback = `raw`)
  - `league_map.region_for(canonical: str) -> tuple[str, str]` (raise `KeyError` se liga desconhecida)
  - `champion_class.CHAMPION_CLASS: dict[str, ChampionClass]`
  - `champion_class.DEFAULT_CLASS: ChampionClass` (= `ChampionClass.FIGHTER`)
  - `champion_class.get_class(name: str) -> ChampionClass`
  - `config.OEConfig` (frozen dataclass): `data_dir: Path = Path("data/oracles_elixir")`, `csv_pattern: str = "{year}_LoL_esports_match_data_from_OraclesElixir.csv"`, `leagues: tuple[str, ...] = ("LCK",)`, `years: tuple[int, ...] = (2024, 2025)`, `min_data_completeness: str = "complete"`

- [ ] **Step 1: Write the failing test**

Create `backend/tests/performance/infrastructure/etl/test_league_map.py`:

```python
from __future__ import annotations

import pytest

from src.performance.infrastructure.etl.oracles_elixir.champion_class import (
    DEFAULT_CLASS,
    get_class,
)
from src.performance.infrastructure.etl.oracles_elixir.league_map import (
    canonical_league,
    region_for,
)
from src.shared_kernel.value_objects import ChampionClass


def test_canonical_league_resolves_year_aliases():
    assert canonical_league("LCS") == "LTA N"
    assert canonical_league("LTA N") == "LTA N"
    assert canonical_league("CBLOL") == "LTA S"
    assert canonical_league("LTA S") == "LTA S"
    assert canonical_league("LCK") == "LCK"


def test_canonical_league_unknown_passes_through():
    assert canonical_league("SomeNewLeague") == "SomeNewLeague"


def test_region_for_known_leagues():
    assert region_for("LCK") == ("KR", "Korea")
    assert region_for("LTA S")[0] == "SA"


def test_region_for_unknown_raises():
    with pytest.raises(KeyError):
        region_for("SomeNewLeague")


def test_get_class_known_and_default():
    assert get_class("Azir") == ChampionClass.MAGE
    assert get_class("NonexistentChampion") == DEFAULT_CLASS
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && python -m pytest tests/performance/infrastructure/etl/test_league_map.py -v`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Write `league_map.py`**

Create `backend/src/performance/infrastructure/etl/oracles_elixir/league_map.py`:

```python
"""Aliases de nome de liga da Oracle's Elixir (mudam por ano) e a região de
cada liga canônica. O nome canônico é o do ano mais recente (ex: "LTA N", não
"LCS"), pra que a linha da liga sobreviva às renomeações.
"""
from __future__ import annotations

# raw (como aparece no CSV) -> nome canônico
LEAGUE_ALIASES: dict[str, str] = {
    "LCK": "LCK",
    "LPL": "LPL",
    "LEC": "LEC",
    "LCS": "LTA N",
    "NA LCS": "LTA N",
    "LCS North": "LTA N",
    "LTA N": "LTA N",
    "LTA North": "LTA N",
    "CBLOL": "LTA S",
    "CBLOL Academy": "LTA S",
    "LLA": "LTA S",
    "LTA S": "LTA S",
    "LTA South": "LTA S",
    "PCS": "LCP",
    "LJL": "LCP",
    "LCP": "LCP",
    "VCS": "VCS",
}

# canônico -> (region_code, region_name)
REGION_BY_LEAGUE: dict[str, tuple[str, str]] = {
    "LCK": ("KR", "Korea"),
    "LPL": ("CN", "China"),
    "LEC": ("EU", "EMEA"),
    "LTA N": ("NA", "North America"),
    "LTA S": ("SA", "South America"),
    "LCP": ("AP", "Asia-Pacific"),
    "VCS": ("VN", "Vietnam"),
}


def canonical_league(raw: str) -> str:
    return LEAGUE_ALIASES.get(raw, raw)


def region_for(canonical: str) -> tuple[str, str]:
    return REGION_BY_LEAGUE[canonical]
```

- [ ] **Step 4: Write `champion_class.py`**

Create `backend/src/performance/infrastructure/etl/oracles_elixir/champion_class.py`:

```python
"""Mapa nome de campeão -> classe primária. A Oracle's Elixir não traz classe.
Ninguém lê champions.primary_class hoje (ver TD-26); o mapa está incompleto de
propósito e campeões fora dele caem em DEFAULT_CLASS.
"""
from __future__ import annotations

from src.shared_kernel.value_objects import ChampionClass

_C = ChampionClass

DEFAULT_CLASS: ChampionClass = _C.FIGHTER

CHAMPION_CLASS: dict[str, ChampionClass] = {
    # marksmen
    "Aphelios": _C.MARKSMAN, "Ashe": _C.MARKSMAN, "Caitlyn": _C.MARKSMAN,
    "Draven": _C.MARKSMAN, "Ezreal": _C.MARKSMAN, "Jinx": _C.MARKSMAN,
    "Kai'Sa": _C.MARKSMAN, "Kalista": _C.MARKSMAN, "Lucian": _C.MARKSMAN,
    "Miss Fortune": _C.MARKSMAN, "Varus": _C.MARKSMAN, "Xayah": _C.MARKSMAN,
    "Zeri": _C.MARKSMAN, "Jhin": _C.MARKSMAN, "Sivir": _C.MARKSMAN,
    # mages
    "Ahri": _C.MAGE, "Anivia": _C.MAGE, "Azir": _C.MAGE, "Cassiopeia": _C.MAGE,
    "Orianna": _C.MAGE, "Syndra": _C.MAGE, "Viktor": _C.MAGE, "Xerath": _C.MAGE,
    "Zoe": _C.MAGE, "Taliyah": _C.MAGE, "Ryze": _C.MAGE, "Lissandra": _C.MAGE,
    "Karma": _C.MAGE, "Neeko": _C.MAGE,
    # assassins
    "Akali": _C.ASSASSIN, "Zed": _C.ASSASSIN, "Talon": _C.ASSASSIN,
    "Qiyana": _C.ASSASSIN, "Katarina": _C.ASSASSIN, "LeBlanc": _C.ASSASSIN,
    "Nocturne": _C.ASSASSIN, "Rengar": _C.ASSASSIN, "Kha'Zix": _C.ASSASSIN,
    # tanks
    "Ornn": _C.TANK, "Sion": _C.TANK, "Malphite": _C.TANK, "Sejuani": _C.TANK,
    "Zac": _C.TANK, "Maokai": _C.TANK, "Nautilus": _C.TANK, "Leona": _C.TANK,
    "Braum": _C.TANK, "Poppy": _C.TANK, "Shen": _C.TANK, "Tahm Kench": _C.TANK,
    # fighters
    "Aatrox": _C.FIGHTER, "Camille": _C.FIGHTER, "Fiora": _C.FIGHTER,
    "Gnar": _C.FIGHTER, "Jax": _C.FIGHTER, "Jayce": _C.FIGHTER,
    "Renekton": _C.FIGHTER, "Gragas": _C.FIGHTER, "Vi": _C.FIGHTER,
    "Wukong": _C.FIGHTER, "Lee Sin": _C.FIGHTER, "Viego": _C.FIGHTER,
    "Graves": _C.FIGHTER, "Trundle": _C.FIGHTER, "Gwen": _C.FIGHTER,
    "K'Sante": _C.TANK,
    # supports (enchanters / utility)
    "Lulu": _C.SUPPORT, "Nami": _C.SUPPORT, "Soraka": _C.SUPPORT,
    "Yuumi": _C.SUPPORT, "Renata Glasc": _C.SUPPORT, "Milio": _C.SUPPORT,
    "Rakan": _C.SUPPORT, "Thresh": _C.SUPPORT, "Pyke": _C.SUPPORT,
    "Blitzcrank": _C.SUPPORT, "Rell": _C.SUPPORT, "Alistar": _C.SUPPORT,
}


def get_class(name: str) -> ChampionClass:
    return CHAMPION_CLASS.get(name, DEFAULT_CLASS)
```

- [ ] **Step 5: Write `config.py`**

Create `backend/src/performance/infrastructure/etl/oracles_elixir/config.py`:

```python
"""Parâmetros do ingest da Oracle's Elixir. CLI sobrescreve."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class OEConfig:
    data_dir: Path = Path("data/oracles_elixir")
    csv_pattern: str = "{year}_LoL_esports_match_data_from_OraclesElixir.csv"
    leagues: tuple[str, ...] = ("LCK",)          # nomes canônicos (allowlist)
    years: tuple[int, ...] = (2024, 2025)
    min_data_completeness: str = "complete"
```

- [ ] **Step 6: Run tests**

Run: `cd backend && python -m pytest tests/performance/infrastructure/etl/test_league_map.py -v`
Expected: PASS (6)

- [ ] **Step 7: Commit**

```bash
git add backend/src/performance/infrastructure/etl/ backend/tests/performance/infrastructure/
git commit -m "feat(performance): mapas estáticos do ETL OE (liga, região, classe) + OEConfig"
```

---

### Task 5: `reader.py` + fixture CSV

**Files:**
- Create: `backend/src/performance/infrastructure/etl/oracles_elixir/reader.py`
- Create: `backend/tests/fixtures/oe_sample.csv`
- Create: `backend/data/oracles_elixir/.gitkeep`
- Modify: `.gitignore` (add `backend/data/oracles_elixir/*.csv`)
- Test: `backend/tests/performance/infrastructure/etl/test_reader.py`

**Interfaces:**
- Consumes: `OEConfig` (Task 4), `canonical_league` (Task 4), `GameRow` (Task 2), `Role`
- Produces:
  - `OESchemaError(Exception)` — `.missing: list[str]`
  - `ReadResult` (frozen dataclass): `rows: list[GameRow]`, `rows_total: int`, `dropped_incomplete: int`, `dropped_completeness: int`, `dropped_league: int`
  - `read(config: OEConfig) -> ReadResult`

- [ ] **Step 1: Create the fixture CSV**

Create `backend/tests/fixtures/oe_sample.csv` with exactly this content (header + 8 data rows):

```csv
gameid,datacompleteness,league,year,split,date,patch,position,playerid,playername,teamid,teamname,champion,result,kills,deaths,assists,teamkills,gamelength,minionkills,monsterkills,visionscore,earnedgoldshare,damageshare
G1,complete,LCK,2024,Spring,2024-01-17 09:00:00,14.01,mid,oe:player:faker,Faker,oe:team:t1,T1,Azir,1,4,1,6,15,1800,280,20,45,0.25,0.30
G1,complete,LCK,2024,Spring,2024-01-17 09:00:00,14.01,top,oe:player:zeus,Zeus,oe:team:t1,T1,Gnar,1,2,2,8,15,1740,300,12,28,0.24,0.22
G1,complete,LCK,2024,Spring,2024-01-17 09:00:00,14.01,team,oe:team:t1,T1,oe:team:t1,T1,,1,15,8,40,15,1800,,,,,
G2,complete,LCK,2024,Spring,2024-01-24 09:00:00,14.03,mid,oe:player:faker,Faker,oe:team:t1,T1,Orianna,0,2,3,4,10,1500,240,16,33,0.23,0.28
G2,complete,LCK,2024,Spring,2024-01-24 09:00:00,14.03,top,oe:player:zeus,Zeus,oe:team:t1,T1,Jax,0,1,4,3,10,1500,260,10,25,0.22,0.24
G3,partial,LCK,2024,Spring,2024-02-01 09:00:00,14.04,mid,oe:player:faker,Faker,oe:team:t1,T1,Ryze,1,3,1,5,12,1600,250,15,30,0.24,0.27
G4,complete,LPL,2024,Spring,2024-01-18 09:00:00,14.01,mid,oe:player:knight,Knight,oe:team:blg,BLG,Aurora,1,5,2,7,18,1900,300,25,40,0.27,0.33
G5,complete,LCK,2024,Spring,2024-02-08 09:00:00,14.05,jng,oe:player:oner,Oner,oe:team:t1,T1,Viego,1,3,2,10,20,1700,60,180,55,0.20,0.18
```

Rows: G1/G2 give Faker+Zeus 2 games each (LCK, in allowlist). G3 is `partial` (dropped by completeness). G4 is LPL (dropped by league unless allowlist includes it). G5 gives Oner 1 game. The `team` row in G1 is dropped by `position == "team"`.

- [ ] **Step 2: Write the failing test**

Create `backend/tests/performance/infrastructure/etl/test_reader.py`:

```python
from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from src.performance.infrastructure.etl.oracles_elixir.config import OEConfig
from src.performance.infrastructure.etl.oracles_elixir.reader import (
    OESchemaError,
    read,
)
from src.shared_kernel.value_objects import Role

FIXTURE = Path(__file__).parents[3] / "fixtures" / "oe_sample.csv"


def _config(tmp_path: Path, **kw) -> OEConfig:
    # copia a fixture pro layout {year}_...csv que o reader espera
    data_dir = tmp_path / "oe"
    data_dir.mkdir()
    (data_dir / "2024_LoL_esports_match_data_from_OraclesElixir.csv").write_bytes(
        FIXTURE.read_bytes()
    )
    base = dict(data_dir=data_dir, leagues=("LCK",), years=(2024,))
    base.update(kw)
    return OEConfig(**base)


def test_read_filters_and_parses(tmp_path):
    res = read(_config(tmp_path))
    # Faker x2, Zeus x2, Oner x1 -> 5 GameRow (team row, partial, LPL excluídos)
    assert len(res.rows) == 5
    assert res.dropped_completeness == 1        # G3 partial
    assert res.dropped_league == 1              # G4 LPL
    players = {r.playername for r in res.rows}
    assert players == {"Faker", "Zeus", "Oner"}
    faker = next(r for r in res.rows if r.playername == "Faker" and r.champion == "Azir")
    assert faker.role == Role.MID
    assert faker.year == 2024 and faker.patch == "14.01"
    assert faker.kills == 4 and faker.gamelength == 1800
    assert faker.earnedgoldshare == pytest.approx(0.25)


def test_read_league_allowlist_includes_lpl(tmp_path):
    res = read(_config(tmp_path, leagues=("LCK", "LPL")))
    assert any(r.playername == "Knight" for r in res.rows)
    assert len(res.rows) == 6


def test_read_missing_file_raises(tmp_path):
    cfg = OEConfig(data_dir=tmp_path / "empty", leagues=("LCK",), years=(2024,))
    with pytest.raises(FileNotFoundError):
        read(cfg)


def test_read_missing_column_raises(tmp_path):
    cfg = _config(tmp_path)
    path = cfg.data_dir / "2024_LoL_esports_match_data_from_OraclesElixir.csv"
    text = path.read_text().replace("visionscore,", "")  # drop a required column
    path.write_text(text)
    with pytest.raises(OESchemaError) as ei:
        read(cfg)
    assert "visionscore" in ei.value.missing


def test_read_patch_minor_zero_padded(tmp_path):
    res = read(_config(tmp_path))
    patches = {r.patch for r in res.rows}
    assert patches <= {"14.01", "14.03", "14.05"}
```

- [ ] **Step 3: Run test to verify it fails**

Run: `cd backend && python -m pytest tests/performance/infrastructure/etl/test_reader.py -v`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 4: Write `reader.py`**

Create `backend/src/performance/infrastructure/etl/oracles_elixir/reader.py`:

```python
"""Lê os CSVs anuais da Oracle's Elixir -> list[GameRow]. Único módulo do ETL
que importa pandas.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date

import pandas as pd

from src.performance.domain.etl import GameRow
from src.performance.infrastructure.etl.oracles_elixir.config import OEConfig
from src.performance.infrastructure.etl.oracles_elixir.league_map import canonical_league
from src.shared_kernel.value_objects import Role

REQUIRED_COLUMNS: frozenset[str] = frozenset({
    "gameid", "datacompleteness", "league", "year", "split", "date", "patch",
    "position", "playerid", "playername", "teamid", "teamname", "champion",
    "result", "kills", "deaths", "assists", "teamkills", "gamelength",
    "minionkills", "monsterkills", "visionscore", "earnedgoldshare", "damageshare",
})

POSITION_TO_ROLE: dict[str, Role] = {
    "top": Role.TOP, "jng": Role.JUNGLE, "mid": Role.MID,
    "bot": Role.ADC, "sup": Role.SUPPORT,
}


class OESchemaError(Exception):
    def __init__(self, missing: list[str]) -> None:
        self.missing = missing
        super().__init__(f"colunas ausentes no CSV da Oracle's Elixir: {missing}")


@dataclass(frozen=True)
class ReadResult:
    rows: list[GameRow]
    rows_total: int
    dropped_incomplete: int      # linha 'complete' mas com numérico vazio/NaN/inválido
    dropped_completeness: int    # datacompleteness != config.min_data_completeness
    dropped_league: int          # liga canônica fora do allowlist


def _norm_patch(raw: object) -> str:
    s = str(raw).strip()
    parts = s.split(".")
    if len(parts) < 2:
        return s
    try:
        return f"{parts[0]}.{int(parts[1]):02d}"
    except ValueError:
        return s


def _to_gamerow(rec: dict) -> GameRow:
    """Raise ValueError/TypeError/KeyError se algum campo consumido estiver ausente/NaN."""
    def _int(key: str) -> int:
        v = rec[key]
        if v is None or (isinstance(v, float) and math.isnan(v)) or str(v).strip() == "":
            raise ValueError(key)
        return int(float(v))

    def _float(key: str) -> float:
        v = rec[key]
        if v is None or (isinstance(v, float) and math.isnan(v)) or str(v).strip() == "":
            raise ValueError(key)
        return float(v)

    role = POSITION_TO_ROLE[str(rec["position"]).strip().lower()]
    return GameRow(
        gameid=str(rec["gameid"]),
        league=canonical_league(str(rec["league"]).strip()),
        year=_int("year"),
        split=str(rec["split"]).strip() or "Unknown",
        date=date.fromisoformat(str(rec["date"])[:10]),
        patch=_norm_patch(rec["patch"]),
        playerid=str(rec["playerid"]),
        playername=str(rec["playername"]).strip(),
        teamid=str(rec["teamid"]),
        teamname=str(rec["teamname"]).strip(),
        role=role,
        champion=str(rec["champion"]).strip(),
        result=_int("result"),
        kills=_int("kills"),
        deaths=_int("deaths"),
        assists=_int("assists"),
        teamkills=_int("teamkills"),
        gamelength=_int("gamelength"),
        minionkills=_int("minionkills"),
        monsterkills=_int("monsterkills"),
        visionscore=_int("visionscore"),
        earnedgoldshare=_float("earnedgoldshare"),
        damageshare=_float("damageshare"),
    )


def read(config: OEConfig) -> ReadResult:
    frames: list[pd.DataFrame] = []
    for year in config.years:
        path = config.data_dir / config.csv_pattern.format(year=year)
        if not path.exists():
            raise FileNotFoundError(str(path))
        df = pd.read_csv(path, dtype=str, keep_default_na=True)
        missing = REQUIRED_COLUMNS - set(df.columns)
        if missing:
            raise OESchemaError(sorted(missing))
        frames.append(df[sorted(REQUIRED_COLUMNS)])

    df = pd.concat(frames, ignore_index=True)
    rows_total = len(df)

    completeness_ok = df["datacompleteness"] == config.min_data_completeness
    dropped_completeness = int((~completeness_ok).sum())
    df = df[completeness_ok]

    df = df[df["position"].str.lower() != "team"]

    df = df.assign(_canonical=df["league"].map(lambda x: canonical_league(str(x).strip())))
    league_ok = df["_canonical"].isin(config.leagues)
    dropped_league = int((~league_ok).sum())
    df = df[league_ok]

    rows: list[GameRow] = []
    dropped_incomplete = 0
    for rec in df.to_dict("records"):
        try:
            rows.append(_to_gamerow(rec))
        except (ValueError, TypeError, KeyError):
            dropped_incomplete += 1

    return ReadResult(
        rows=rows,
        rows_total=rows_total,
        dropped_incomplete=dropped_incomplete,
        dropped_completeness=dropped_completeness,
        dropped_league=dropped_league,
    )
```

- [ ] **Step 5: Add the gitignore entry + .gitkeep**

Append to `.gitignore`:

```
backend/data/oracles_elixir/*.csv
```

Create empty `backend/data/oracles_elixir/.gitkeep`.

- [ ] **Step 6: Run tests**

Run: `cd backend && python -m pytest tests/performance/infrastructure/etl/test_reader.py -v`
Expected: PASS (6)

Run: `cd backend && python -m pytest -m "not db" -q`
Expected: all green (no regressions).

- [ ] **Step 7: Commit**

```bash
git add backend/src/performance/infrastructure/etl/oracles_elixir/reader.py backend/tests/fixtures/oe_sample.csv backend/tests/performance/infrastructure/etl/test_reader.py backend/data/oracles_elixir/.gitkeep .gitignore
git commit -m "feat(performance): reader.py — CSV OE -> GameRow com filtros"
```

---

### Task 6: `ExternalIdentityResolver`

**Files:**
- Create: `backend/src/performance/infrastructure/etl/identity.py`
- Test: `backend/tests/performance/infrastructure/etl/test_identity.py`

**Interfaces:**
- Consumes: `src.shared_kernel.identity.ExternalIdentity` (Task 1), `src.shared_kernel.value_objects.DataSource`, `sqlalchemy.orm.Session`
- Produces:
  - `ExternalIdentityResolver(session: Session)`
  - `.resolve(source: DataSource, external_id: str, entity_type: str, create_fn: Callable[[], int]) -> int`

- [ ] **Step 1: Write the failing test**

Create `backend/tests/performance/infrastructure/etl/test_identity.py`:

```python
from __future__ import annotations

import pytest

from src.performance.infrastructure.etl.identity import ExternalIdentityResolver
from src.roster.domain.entities import Region
from src.shared_kernel.identity import ExternalIdentity
from src.shared_kernel.value_objects import DataSource

pytestmark = pytest.mark.db


def _make_region(db_session, code: str) -> int:
    r = Region(name=code, code=code)
    db_session.add(r)
    db_session.flush()
    return r.id


def test_resolve_creates_once_then_hits(db_session):
    resolver = ExternalIdentityResolver(db_session)
    calls = []

    def create_fn() -> int:
        calls.append(1)
        return _make_region(db_session, "KR")

    first = resolver.resolve(DataSource.ORACLES_ELIXIR, "oe:team:t1", "team", create_fn)
    second = resolver.resolve(DataSource.ORACLES_ELIXIR, "oe:team:t1", "team", create_fn)

    assert first == second
    assert len(calls) == 1  # create_fn chamado só no miss
    mapped = db_session.query(ExternalIdentity).filter_by(external_id="oe:team:t1").one()
    assert mapped.entity_id == first
    assert mapped.source == DataSource.ORACLES_ELIXIR
    assert mapped.entity_type == "team"


def test_resolve_hits_across_resolver_instances(db_session):
    r1 = ExternalIdentityResolver(db_session)
    rid = r1.resolve(DataSource.ORACLES_ELIXIR, "oe:team:t2", "team",
                     lambda: _make_region(db_session, "CN"))
    db_session.flush()

    r2 = ExternalIdentityResolver(db_session)  # cache em memória vazio
    again = r2.resolve(DataSource.ORACLES_ELIXIR, "oe:team:t2", "team",
                       lambda: pytest.fail("create_fn não deveria ser chamado"))
    assert again == rid
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && python -m pytest tests/performance/infrastructure/etl/test_identity.py -v`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Write `identity.py`**

Create `backend/src/performance/infrastructure/etl/identity.py`:

```python
"""Resolve id-externo -> id interno via a tabela external_identity, criando a
entidade no miss. Uma instância por execução do ETL (uma Session).
"""
from __future__ import annotations

from collections.abc import Callable

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.shared_kernel.identity import ExternalIdentity
from src.shared_kernel.value_objects import DataSource


class ExternalIdentityResolver:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._cache: dict[tuple[DataSource, str], int] = {}

    def resolve(
        self,
        source: DataSource,
        external_id: str,
        entity_type: str,
        create_fn: Callable[[], int],
    ) -> int:
        key = (source, external_id)
        if key in self._cache:
            return self._cache[key]

        existing = self._session.scalar(
            select(ExternalIdentity.entity_id).where(
                ExternalIdentity.source == source,
                ExternalIdentity.external_id == external_id,
            )
        )
        if existing is not None:
            self._cache[key] = existing
            return existing

        entity_id = create_fn()
        self._session.add(
            ExternalIdentity(
                source=source,
                external_id=external_id,
                entity_type=entity_type,
                entity_id=entity_id,
            )
        )
        self._session.flush()
        self._cache[key] = entity_id
        return entity_id
```

- [ ] **Step 4: Run tests**

Run: `cd backend && python -m pytest tests/performance/infrastructure/etl/test_identity.py -v`
Expected: PASS (2)

- [ ] **Step 5: Commit**

```bash
git add backend/src/performance/infrastructure/etl/identity.py backend/tests/performance/infrastructure/etl/test_identity.py
git commit -m "feat(performance): ExternalIdentityResolver — get-or-create sobre external_identity"
```

---

### Task 7: `OracleElixirLoader`

**Files:**
- Create: `backend/src/performance/infrastructure/etl/oracles_elixir/loader.py`
- Test: `backend/tests/performance/infrastructure/etl/test_loader.py`

**Interfaces:**
- Consumes: `AggregateResult`, `PlayerSeasonAgg`, `SeasonBounds`, `ChampPoolAgg` (Task 2/3); `ExternalIdentityResolver` (Task 6); `region_for` (Task 4); `get_class` (Task 4); models from `src.roster.domain.entities` (`Region, League, Season, Team, TeamSeason, Player`) and `src.performance.domain.entities` (`Champion, PlayerSeasonProfile, PlayerChampionPoolPro`); `src.shared_kernel.value_objects.DataSource`
- Produces:
  - `LoadReport` (dataclass): `inserted: dict[str, int]` (tabela -> nº de linhas novas)
  - `OracleElixirLoader(session: Session, resolver: ExternalIdentityResolver)`
  - `.load(agg: AggregateResult) -> LoadReport` — não commita

- [ ] **Step 1: Write the failing test**

Create `backend/tests/performance/infrastructure/etl/test_loader.py`:

```python
from __future__ import annotations

from datetime import date

import pytest
from sqlalchemy import func, select

from src.performance.domain.etl import aggregate
from src.performance.domain.entities import (
    Champion,
    PlayerChampionPoolPro,
    PlayerSeasonProfile,
)
from src.performance.infrastructure.etl.identity import ExternalIdentityResolver
from src.performance.infrastructure.etl.oracles_elixir.config import OEConfig
from src.performance.infrastructure.etl.oracles_elixir.loader import OracleElixirLoader
from src.performance.infrastructure.etl.oracles_elixir.reader import read
from src.roster.domain.entities import League, Player, Region, Season, Team, TeamSeason
from src.shared_kernel.value_objects import DataSource, Role

pytestmark = pytest.mark.db

FIXTURE_YEARS = (2024,)


def _load_fixture(db_session, tmp_path, leagues=("LCK",)):
    from pathlib import Path

    src = Path(__file__).parents[3] / "fixtures" / "oe_sample.csv"
    data_dir = tmp_path / "oe"
    data_dir.mkdir(exist_ok=True)
    (data_dir / "2024_LoL_esports_match_data_from_OraclesElixir.csv").write_bytes(
        src.read_bytes()
    )
    cfg = OEConfig(data_dir=data_dir, leagues=leagues, years=FIXTURE_YEARS)
    agg = aggregate(read(cfg).rows)
    loader = OracleElixirLoader(db_session, ExternalIdentityResolver(db_session))
    report = loader.load(agg)
    db_session.flush()
    return agg, report


def _count(db_session, model) -> int:
    return db_session.scalar(select(func.count()).select_from(model))


def test_load_populates_all_tables(db_session, tmp_path):
    agg, report = _load_fixture(db_session, tmp_path)

    assert _count(db_session, Region) == 1
    assert _count(db_session, League) == 1
    assert _count(db_session, Season) == 1
    assert _count(db_session, Team) == 1
    assert _count(db_session, TeamSeason) == 1
    assert _count(db_session, Player) == 3           # Faker, Zeus, Oner
    assert _count(db_session, PlayerSeasonProfile) == 3
    assert _count(db_session, Champion) >= 4         # Azir, Gnar, Orianna, Jax, Viego
    assert _count(db_session, PlayerChampionPoolPro) >= 5

    region = db_session.scalar(select(Region))
    assert region.code == "KR"
    season = db_session.scalar(select(Season))
    assert season.year == 2024 and season.split_name == "Spring"
    assert season.patch_start == "14.01" and season.patch_end == "14.05"

    faker_ps = db_session.scalar(
        select(PlayerSeasonProfile)
        .join(Player, Player.id == PlayerSeasonProfile.player_id)
        .where(Player.handle == "Faker")
    )
    assert faker_ps.role == Role.MID
    assert faker_ps.games_played == 2
    assert faker_ps.source == DataSource.ORACLES_ELIXIR
    assert float(faker_ps.kda) == pytest.approx(4.0, abs=0.01)


def test_load_is_idempotent(db_session, tmp_path):
    _load_fixture(db_session, tmp_path)
    before = {
        m.__name__: _count(db_session, m)
        for m in (Region, League, Season, Team, TeamSeason, Player, Champion,
                  PlayerSeasonProfile, PlayerChampionPoolPro)
    }

    # segunda passada, mesmo CSV
    _load_fixture(db_session, tmp_path)
    after = {
        m.__name__: _count(db_session, m)
        for m in (Region, League, Season, Team, TeamSeason, Player, Champion,
                  PlayerSeasonProfile, PlayerChampionPoolPro)
    }
    assert before == after  # zero linha nova


def test_load_reflects_updated_metric(db_session, tmp_path):
    from pathlib import Path

    _load_fixture(db_session, tmp_path)

    # muda a visionscore da 1ª linha da Faker no CSV e re-roda
    path = tmp_path / "oe" / "2024_LoL_esports_match_data_from_OraclesElixir.csv"
    text = path.read_text().replace(
        "Azir,1,4,1,6,15,1800,280,20,45,0.25,0.30",
        "Azir,1,4,1,6,15,1800,280,20,90,0.25,0.30",
    )
    path.write_text(text)

    players_before = _count(db_session, Player)
    _load_fixture(db_session, tmp_path)

    assert _count(db_session, Player) == players_before  # sem linha nova
    faker_ps = db_session.scalar(
        select(PlayerSeasonProfile)
        .join(Player, Player.id == PlayerSeasonProfile.player_id)
        .where(Player.handle == "Faker")
    )
    # vspm subiu (visionscore 45 -> 90 no game 1)
    assert float(faker_ps.vision_score_per_min) > 1.5
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && python -m pytest tests/performance/infrastructure/etl/test_loader.py -v`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Write `loader.py`**

Create `backend/src/performance/infrastructure/etl/oracles_elixir/loader.py`:

```python
"""Upsert de um AggregateResult nas 9 tabelas alvo. Não commita.

- player/team/champion resolvidos por external_identity (nomes mutam no OE).
- region/league/season/team_season por chave natural.
- player_seasons + champ pool: DELETE do recorte + re-INSERT (idempotente).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from src.performance.domain.entities import (
    Champion,
    PlayerChampionPoolPro,
    PlayerSeasonProfile,
)
from src.performance.domain.etl import AggregateResult, PlayerSeasonAgg, SeasonBounds
from src.performance.infrastructure.etl.identity import ExternalIdentityResolver
from src.performance.infrastructure.etl.oracles_elixir.champion_class import get_class
from src.performance.infrastructure.etl.oracles_elixir.league_map import region_for
from src.roster.domain.entities import League, Player, Region, Season, Team, TeamSeason
from src.shared_kernel.value_objects import DataSource

_SOURCE = DataSource.ORACLES_ELIXIR


@dataclass
class LoadReport:
    inserted: dict[str, int] = field(default_factory=dict)

    def bump(self, table: str, n: int = 1) -> None:
        self.inserted[table] = self.inserted.get(table, 0) + n


def _slug(teamname: str) -> str:
    words = re.findall(r"[A-Za-z0-9]+", teamname)
    initials = "".join(w[0] for w in words).upper()
    if len(initials) < 2:
        initials = re.sub(r"[^A-Za-z0-9]", "", teamname).upper()[:4]
    return initials[:16] or "TEAM"


def _round(x: float, places: int) -> float:
    return round(float(x), places)


def _clamp4(x: float) -> float:
    return round(min(max(float(x), -9.9999), 9.9999), 4)


class OracleElixirLoader:
    def __init__(self, session: Session, resolver: ExternalIdentityResolver) -> None:
        self._s = session
        self._resolver = resolver
        self._region_id: dict[str, int] = {}      # league canônica -> region_id
        self._league_id: dict[str, int] = {}      # league canônica -> league_id
        self._season_id: dict[tuple[str, int, str], int] = {}
        self._team_season_id: dict[tuple[int, int], int] = {}
        self._report = LoadReport()

    # --- region / league / season (chave natural) -------------------------

    def _get_region_id(self, league: str) -> int:
        if league in self._region_id:
            return self._region_id[league]
        code, name = region_for(league)
        rid = self._s.scalar(select(Region.id).where(Region.code == code))
        if rid is None:
            r = Region(name=name, code=code)
            self._s.add(r)
            self._s.flush()
            rid = r.id
            self._report.bump("regions")
        self._region_id[league] = rid
        return rid

    def _get_league_id(self, league: str) -> int:
        if league in self._league_id:
            return self._league_id[league]
        region_id = self._get_region_id(league)
        lid = self._s.scalar(
            select(League.id).where(
                League.region_id == region_id, League.name == league
            )
        )
        if lid is None:
            obj = League(region_id=region_id, name=league, tier=1)
            self._s.add(obj)
            self._s.flush()
            lid = obj.id
            self._report.bump("leagues")
        self._league_id[league] = lid
        return lid

    def _get_season_id(self, sb: SeasonBounds) -> int:
        key = (sb.league, sb.year, sb.split)
        if key in self._season_id:
            return self._season_id[key]
        league_id = self._get_league_id(sb.league)
        sid = self._s.scalar(
            select(Season.id).where(
                Season.league_id == league_id,
                Season.year == sb.year,
                Season.split_name == sb.split,
            )
        )
        if sid is None:
            obj = Season(
                league_id=league_id, year=sb.year, split_name=sb.split,
                patch_start=sb.patch_start, patch_end=sb.patch_end,
                start_date=sb.start_date, end_date=sb.end_date,
            )
            self._s.add(obj)
            self._s.flush()
            sid = obj.id
            self._report.bump("seasons")
        self._season_id[key] = sid
        return sid

    # --- team / team_season / player / champion --------------------------

    def _get_team_id(self, teamid: str, teamname: str, league: str) -> int:
        region_id = self._get_region_id(league)

        def _create() -> int:
            code = _slug(teamname)
            n = 2
            while self._s.scalar(
                select(Team.id).where(
                    Team.short_code == code, Team.region_id == region_id
                )
            ) is not None:
                code = f"{_slug(teamname)[:14]}{n}"
                n += 1
            obj = Team(name=teamname, short_code=code, region_id=region_id,
                       founded_year=None)
            self._s.add(obj)
            self._s.flush()
            self._report.bump("teams")
            return obj.id

        return self._resolver.resolve(_SOURCE, teamid, "team", _create)

    def _get_team_season_id(self, team_id: int, season_id: int) -> int:
        key = (team_id, season_id)
        if key in self._team_season_id:
            return self._team_season_id[key]
        tsid = self._s.scalar(
            select(TeamSeason.id).where(
                TeamSeason.team_id == team_id, TeamSeason.season_id == season_id
            )
        )
        if tsid is None:
            obj = TeamSeason(team_id=team_id, season_id=season_id, final_standing=None)
            self._s.add(obj)
            self._s.flush()
            tsid = obj.id
            self._report.bump("team_seasons")
        self._team_season_id[key] = tsid
        return tsid

    def _free_handle(self, wanted: str, exclude_id: int | None) -> str:
        handle = wanted
        n = 2
        while True:
            clash = self._s.scalar(
                select(Player.id).where(Player.handle == handle)
            )
            if clash is None or clash == exclude_id:
                return handle
            handle = f"{wanted}{n}"
            n += 1

    def _get_player_id(self, agg: PlayerSeasonAgg, region_id: int) -> int:
        def _create() -> int:
            obj = Player(
                handle=self._free_handle(agg.playername, None),
                real_name=None, country=None, home_region_id=region_id,
                birth_year=None, primary_role=agg.role, debut_year=None,
            )
            self._s.add(obj)
            self._s.flush()
            self._report.bump("players")
            return obj.id

        pid = self._resolver.resolve(_SOURCE, agg.playerid, "player", _create)
        current = self._s.get(Player, pid)
        if current is not None and current.handle != agg.playername:
            current.handle = self._free_handle(agg.playername, exclude_id=pid)
        return pid

    def _get_champion_id(self, name: str) -> int:
        def _create() -> int:
            obj = Champion(name=name, primary_class=get_class(name), release_year=None)
            self._s.add(obj)
            self._s.flush()
            self._report.bump("champions")
            return obj.id

        return self._resolver.resolve(_SOURCE, name, "champion", _create)

    # --- player_seasons + champ pool ------------------------------------

    def _write_player_season(self, agg: PlayerSeasonAgg) -> None:
        league = agg.league
        region_id = self._get_region_id(league)
        season_id = self._get_season_id(
            SeasonBounds(league, agg.year, agg.split, "", "", _EPOCH, _EPOCH)
        ) if (league, agg.year, agg.split) in self._season_id else self._season_id_for(agg)
        team_id = self._get_team_id(agg.teamid, agg.teamname, league)
        team_season_id = self._get_team_season_id(team_id, season_id)
        player_id = self._get_player_id(agg, region_id)

        old_ids = list(
            self._s.scalars(
                select(PlayerSeasonProfile.id).where(
                    PlayerSeasonProfile.player_id == player_id,
                    PlayerSeasonProfile.team_season_id == team_season_id,
                )
            )
        )
        if old_ids:
            self._s.execute(
                delete(PlayerChampionPoolPro).where(
                    PlayerChampionPoolPro.player_season_id.in_(old_ids)
                )
            )
            self._s.execute(
                delete(PlayerSeasonProfile).where(PlayerSeasonProfile.id.in_(old_ids))
            )

        ps = PlayerSeasonProfile(
            player_id=player_id,
            team_season_id=team_season_id,
            role=agg.role,
            games_played=agg.games_played,
            kda=_round(agg.kda, 2),
            cs_per_min=_round(agg.cs_per_min, 2),
            gold_share=_clamp4(agg.gold_share),
            kill_participation=_clamp4(agg.kill_participation),
            damage_share=_clamp4(agg.damage_share),
            vision_score_per_min=_round(agg.vision_score_per_min, 2),
            consistency_score=_round(agg.consistency_score, 2),
            source=_SOURCE,
        )
        self._s.add(ps)
        self._s.flush()
        self._report.bump("player_seasons")

        for cp in agg.champ_pool:
            champion_id = self._get_champion_id(cp.champion)
            patch_range = None if cp.patch_min == cp.patch_max else f"{cp.patch_min}-{cp.patch_max}"
            self._s.add(
                PlayerChampionPoolPro(
                    player_season_id=ps.id,
                    champion_id=champion_id,
                    games=cp.games,
                    wins=cp.wins,
                    patch_range=patch_range,
                )
            )
            self._report.bump("player_champion_pool_pro")

    def load(self, agg: AggregateResult) -> LoadReport:
        for sb in agg.seasons:
            self._get_season_id(sb)
        for ps in agg.player_seasons:
            self._write_player_season(ps)
        return self._report
```

**Simplification note for the implementer:** the `_write_player_season` season lookup above is over-complicated. Since `load()` already calls `_get_season_id(sb)` for every `SeasonBounds` first, `self._season_id[(league, year, split)]` is always populated by the time player-seasons are written. Replace the `season_id = ...` block with a direct lookup:

```python
def _write_player_season(self, agg: PlayerSeasonAgg) -> None:
    league = agg.league
    region_id = self._get_region_id(league)
    season_id = self._season_id[(league, agg.year, agg.split)]
    team_id = self._get_team_id(agg.teamid, agg.teamname, league)
    ...
```

and drop `_EPOCH` / `_season_id_for`. Keep the rest as written.

- [ ] **Step 4: Run tests**

Run: `cd backend && python -m pytest tests/performance/infrastructure/etl/test_loader.py -v`
Expected: PASS (3)

- [ ] **Step 5: Run full db suite for regressions**

Run: `cd backend && python -m pytest -q`
Expected: all green.

- [ ] **Step 6: Commit**

```bash
git add backend/src/performance/infrastructure/etl/oracles_elixir/loader.py backend/tests/performance/infrastructure/etl/test_loader.py
git commit -m "feat(performance): OracleElixirLoader — upsert idempotente nas 9 tabelas"
```

---

### Task 8: entrypoint `python -m scripts.etl_oracles_elixir`

**Files:**
- Create: `backend/scripts/etl_oracles_elixir/__init__.py` (vazio)
- Create: `backend/scripts/etl_oracles_elixir/__main__.py`
- Test: `backend/tests/scripts/test_etl_oracles_elixir.py`

**Interfaces:**
- Consumes: `OEConfig` (Task 4), `read` (Task 5), `aggregate` (Task 3), `OracleElixirLoader` + `LoadReport` (Task 7), `ExternalIdentityResolver` (Task 6), `src.shared_kernel.database.SessionLocal`
- Produces: `main(argv: list[str] | None = None) -> None`; `build_config(args) -> OEConfig`

- [ ] **Step 1: Write the failing test**

Create `backend/tests/scripts/test_etl_oracles_elixir.py`:

```python
from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy import func, select

from scripts.etl_oracles_elixir.__main__ import main
from src.performance.domain.entities import PlayerSeasonProfile
from src.roster.domain.entities import Player

pytestmark = pytest.mark.db

FIXTURE = Path(__file__).parents[1] / "fixtures" / "oe_sample.csv"


def _stage_csv(tmp_path: Path) -> Path:
    data_dir = tmp_path / "oe"
    data_dir.mkdir()
    (data_dir / "2024_LoL_esports_match_data_from_OraclesElixir.csv").write_bytes(
        FIXTURE.read_bytes()
    )
    return data_dir


def test_main_ingests_and_commits(db_session, tmp_path, capsys):
    data_dir = _stage_csv(tmp_path)
    main(["--league", "LCK", "--years", "2024", "--data-dir", str(data_dir)])

    # nova Session pra confirmar que houve commit (db_session roda em txn própria)
    from src.shared_kernel.database import SessionLocal

    s = SessionLocal()
    try:
        assert s.scalar(select(func.count()).select_from(Player)) == 3
        assert s.scalar(select(func.count()).select_from(PlayerSeasonProfile)) == 3
    finally:
        # limpeza: o _db_baseline não roda entre testes, então desfazemos à mão
        s.query(PlayerSeasonProfile).delete()
        s.query(Player).delete()
        s.execute(__import__("sqlalchemy").text("TRUNCATE external_identity, regions, leagues, seasons, teams, team_seasons, champions, player_champion_pool_pro RESTART IDENTITY CASCADE"))
        s.commit()
        s.close()

    out = capsys.readouterr().out
    assert "player_seasons" in out


def test_main_dry_run_persists_nothing(db_session, tmp_path):
    data_dir = _stage_csv(tmp_path)
    main(["--league", "LCK", "--years", "2024", "--data-dir", str(data_dir), "--dry-run"])

    from src.shared_kernel.database import SessionLocal

    s = SessionLocal()
    try:
        assert s.scalar(select(func.count()).select_from(Player)) == 0
    finally:
        s.close()
```

**Note for implementer:** these tests write with a real commit (the entrypoint commits), so they can't rely on `db_session`'s rollback for cleanup — the teardown in `test_main_ingests_and_commits` truncates manually. If the task reviewer prefers, gate both tests behind a dedicated fixture that truncates the ETL tables before and after; the intent is a committed smoke test, isolated from other db tests.

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && python -m pytest tests/scripts/test_etl_oracles_elixir.py -v`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Write `__main__.py`**

Create `backend/scripts/etl_oracles_elixir/__main__.py`:

```python
"""python -m scripts.etl_oracles_elixir — ingere CSV(s) da Oracle's Elixir.

    python -m scripts.etl_oracles_elixir --league LCK --years 2024,2025
    python -m scripts.etl_oracles_elixir --league LCK --league LEC --dry-run

Fontes CC: dados de Oracle's Elixir (oracleselixir.com) — atribuição obrigatória.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from src.performance.domain.etl import aggregate
from src.performance.infrastructure.etl.identity import ExternalIdentityResolver
from src.performance.infrastructure.etl.oracles_elixir.config import OEConfig
from src.performance.infrastructure.etl.oracles_elixir.loader import OracleElixirLoader
from src.performance.infrastructure.etl.oracles_elixir.reader import read
from src.shared_kernel.database import SessionLocal


def build_config(args: argparse.Namespace) -> OEConfig:
    defaults = OEConfig()
    leagues = tuple(args.league) if args.league else defaults.leagues
    years = (
        tuple(int(y) for y in args.years.split(","))
        if args.years
        else defaults.years
    )
    data_dir = Path(args.data_dir) if args.data_dir else defaults.data_dir
    return OEConfig(data_dir=data_dir, leagues=leagues, years=years)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="scripts.etl_oracles_elixir")
    parser.add_argument("--league", action="append", help="nome canônico; repetível")
    parser.add_argument("--years", help="csv de anos, ex: 2023,2024,2025")
    parser.add_argument("--data-dir", help="diretório dos CSVs")
    parser.add_argument("--dry-run", action="store_true", help="flush + rollback")
    args = parser.parse_args(argv)

    config = build_config(args)
    read_result = read(config)
    agg = aggregate(read_result.rows)

    session = SessionLocal()
    try:
        loader = OracleElixirLoader(session, ExternalIdentityResolver(session))
        report = loader.load(agg)
        if args.dry_run:
            session.flush()
            session.rollback()
        else:
            session.commit()
    finally:
        session.close()

    print("Oracle's Elixir ETL —", "DRY RUN" if args.dry_run else "commit")
    print(f"  ligas: {', '.join(config.leagues)}   anos: {', '.join(map(str, config.years))}")
    print(f"  linhas CSV: {read_result.rows_total}")
    print(f"  descartadas: completeness={read_result.dropped_completeness} "
          f"liga={read_result.dropped_league} incompletas={read_result.dropped_incomplete}")
    print(f"  GameRow agregadas: {len(read_result.rows)}  "
          f"player_seasons: {len(agg.player_seasons)}")
    for table, n in sorted(report.inserted.items()):
        print(f"  + {table}: {n}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run tests**

Run: `cd backend && python -m pytest tests/scripts/test_etl_oracles_elixir.py -v`
Expected: PASS (2)

Run: `cd backend && python -m pytest -q`
Expected: all green.

- [ ] **Step 5: Commit**

```bash
git add backend/scripts/etl_oracles_elixir/ backend/tests/scripts/test_etl_oracles_elixir.py
git commit -m "feat(scripts): entrypoint python -m scripts.etl_oracles_elixir"
```

---

### Task 9: Docs — TECH_DEBT, CLAUDE.md, README

**Files:**
- Modify: `docs/TECH_DEBT.md`
- Modify: `CLAUDE.md`
- Modify: `README.md`

**Interfaces:** none (docs only).

- [ ] **Step 1: Append TD-24..TD-29 to `docs/TECH_DEBT.md`**

Bump `Última atualização:` to `2026-09-03 (após spec/plano de E1)` (or the merge date). Under the `## 🟡 Corretude / robustez` section, after TD-21, add:

```markdown
### TD-24 — Dados OE não têm bio de jogador: `home_region_id` = região de competição, `country` = NULL
- **Onde:** `performance/infrastructure/etl/oracles_elixir/loader.py::_get_player_id` — `Player` criado com `country=None`, `home_region_id=<região da liga>`, `birth_year`/`debut_year` = NULL.
- **Impacto:** `ChemistryCalculator` (contexto `simulation`) trata todo jogador como nativo — some o bônus/penalidade de import, e o de mesma-nacionalidade fica indefinido (`None == None`; ver TD-2). Import detection do roster fica cega.
- **Fix:** fatia E3 (Leaguepedia/Cargo) traz país, região de origem e idade; o loader de E3 faz `UPDATE` nos `players` já criados por E1, casando por `external_identity` (Leaguepedia adiciona a sua própria linha; precisa de um join playername ou uma etapa de reconciliação).
- **Destrava em:** E3.
- **Origem:** sub-projeto E1.

### TD-25 — `team_seasons.final_standing` = NULL pra dados OE
- **Onde:** `loader.py::_get_team_season_id` — sempre `final_standing=None`.
- **Impacto:** nenhum consumidor em `rating`/`simulation` lê standings reais (só liga simulada escreve/lê). Um futuro "histórico de títulos" ou features de manager precisariam.
- **Fix:** derivar de resultados de playoff no próprio CSV OE, ou do W-L de regular season (a OE tem `playoffs` e `result` por game).
- **Origem:** sub-projeto E1.

### TD-26 — `champions.primary_class` = `DEFAULT_CLASS` fora do mapa curado
- **Onde:** `performance/infrastructure/etl/oracles_elixir/champion_class.py` — `CHAMPION_CLASS` cobre ~70 campeões; o resto cai em `FIGHTER`.
- **Impacto:** nulo hoje — **nada lê `champions.primary_class`**. Vira relevante se a simulação passar a usar classe de campeão (draft, counters).
- **Fix:** completar o mapa à mão, ou (quando E permitir HTTP) puxar de Data Dragon `championFull.json`.
- **Origem:** sub-projeto E1.

### TD-27 — `teams.short_code` derivado por slug do `teamname`
- **Onde:** `loader.py::_slug` — iniciais das palavras, fallback 4 chars; colisão resolve com sufixo numérico.
- **Impacto:** `short_code` pode não bater com o acrônimo oficial do time (ex: "Dplus KIA" → "DK" ok, mas "Bilibili Gaming" → "BG" e não "BLG"). Só cosmético — nada faz lookup por `short_code`.
- **Fix:** mapa curado `oe:team:... -> acrônimo` ou coluna `official_acronym` nullable.
- **Origem:** sub-projeto E1.

### TD-28 — `external_identity.entity_id` sem FK (polimórfico)
- **Onde:** `shared_kernel/identity.py` — `entity_id` aponta pra `players.id` / `teams.id` / `champions.id` conforme `entity_type`, sem `ForeignKeyConstraint`.
- **Impacto:** deletar um `Player`/`Team`/`Champion` deixa uma linha órfã em `external_identity`; o resolver então devolveria um id que não existe mais.
- **Fix:** trigger de validação por `entity_type`, ou trocar por tabelas de mapeamento por tipo (`player_external_id` etc.) com FK real e `ON DELETE CASCADE`.
- **Origem:** sub-projeto E1.
```

Under `## 🟢 Performance`, add:

```markdown
### TD-29 — `GLOBAL_BASELINE` real: destravou mas exige ≥3 regiões
- **Onde:** `rating/domain/services.py` — `GLOBAL_BASELINE` é placeholder `TODO(etl)`.
- **Impacto:** com dado OE de uma liga só, um recompute enviesaria a baseline pra aquela região. Enquanto E1 não expandir, o placeholder é mais seguro.
- **Fix:** `scripts/recompute_baseline` (mean/std de cada métrica sobre `player_seasons` com `source != MANUAL`) → tabela `metric_baseline` (uma linha por métrica), lida pelo `OverallCalculator` com o dict atual como fallback. Rodar só depois de ingerir ≥3 regiões.
- **Destrava em:** E1 expandido (≥3 ligas ingeridas).
- **Origem:** sub-projeto E1.
```

- [ ] **Step 2: Update `CLAUDE.md`**

In the `## Comandos` block, after the `python -m scripts.recompute_ratings` line, add:

```
python -m scripts.etl_oracles_elixir --league LCK --years 2024,2025   # ingere CSV real da Oracle's Elixir (precisa do CSV em backend/data/oracles_elixir/)
```

In the `### Backend` architecture section, update the `shared_kernel` bullet:

```markdown
- **`shared_kernel`** — enums `Role`, `Phase`, `DataSource`, espelhados nos ENUMs do schema; `ExternalIdentity` (tabela `external_identity`), mapa id-externo → id nosso usado pelo ETL de ingestão.
```

Update the `performance` bullet to mention the ETL:

```markdown
- **`performance`** — perfil PRO (...) e perfil SOLO QUEUE (...). `infrastructure/etl/` ingere dados reais: `oracles_elixir/` (CSV → `player_seasons` via `domain/etl.py` puro + `OracleElixirLoader`; `python -m scripts.etl_oracles_elixir`). Solo queue e bio de jogador (Riot API, Leaguepedia) ainda não implementados.
```

- [ ] **Step 3: Update `README.md`**

- Line ~50: `alembic upgrade head   # cria schema (19 tabelas, 7 enums)` (era 18).
- In the data-sources section, confirm the Oracle's Elixir attribution line is present (it is) and add a one-liner that the ingest is `python -m scripts.etl_oracles_elixir` reading `backend/data/oracles_elixir/`.

- [ ] **Step 4: Verify nothing references stale counts**

Run: `cd backend && python -m pytest -q`
Expected: green (docs-only change, sanity check).

- [ ] **Step 5: Commit**

```bash
git add docs/TECH_DEBT.md CLAUDE.md README.md
git commit -m "docs: E1 — TD-24..29, comando do ETL OE, contagem de schema"
```

---

## Self-Review

**1. Spec coverage:**

| Spec § | Task |
|---|---|
| §2.1 OE-only | todo o plano |
| §2.2 escopo parametrizável | Task 4 (`OEConfig`), Task 8 (CLI flags) |
| §2.3 `external_identity` | Task 1 (schema), Task 6 (resolver), Task 7 (uso) |
| §2.4 `consistency_score` fórmula | Task 2 |
| §2.5 CSV drop manual | Task 5 (`data_dir`, gitignore), §12 |
| §3 módulos & camadas | Tasks 2-8, tabela File Structure |
| §4 `external_identity` + migration 0005 | Task 1 |
| §5 colunas do CSV | Task 5 (`REQUIRED_COLUMNS`) |
| §6.1 read | Task 5 |
| §6.2 aggregate + fórmulas | Task 3 |
| §6.3 resolver | Task 6 |
| §6.4 loader (9 passos) | Task 7 |
| §7 entrypoint | Task 8 |
| §8 erros | Task 5 (`FileNotFoundError`, `OESchemaError`, `dropped_incomplete`), Task 8 (rollback) |
| §9 testes | cada Task tem seu bloco de teste; contagens batem |
| §10 Global Constraints | seção Global Constraints deste plano |
| §11 TD-24..29 | Task 9 |
| §12 passos manuais do usuário | não é código; documentado no README (Task 9) |

Gaps conscientes:
- **`champion` "sem classe" logado 1× no fim** (§8) — não implementado como log agregado; `get_class` só retorna o default silenciosamente. Baixo valor (ninguém lê `primary_class`); TD-26 cobre. Se o revisor insistir, adicionar um `set` em `OracleElixirLoader` e um `print` no `load()`.
- **">5% do grupo descartado → warning" (§8)** — `reader.py` conta `dropped_incomplete` global, não por grupo. O entrypoint imprime o total. Warning por-grupo omitido — o número global no output cobre o caso de uso (dataset saudável = ~0).
- **`league sem nenhuma linha → warning` (§8)** — não emitido explicitamente; o output mostra `player_seasons: 0` e counts vazios, que é sinal suficiente.

**2. Placeholder scan:** Task 7 `loader.py` Step 3 tem uma versão "over-complicated" seguida de uma nota de simplificação explícita com o código final — não é placeholder, é instrução dirigida. Nenhum "TODO/TBD" pendente no código do plano.

**3. Type consistency:**
- `GameRow` — 23 campos, idênticos entre Task 2 (definição), Task 3 (uso em `_row` helper), Task 5 (`_to_gamerow` construtor). ✔
- `PlayerSeasonAgg.champ_pool` é `tuple[ChampPoolAgg, ...]` em Task 2 e Task 3. ✔
- `aggregate(rows: list[GameRow]) -> AggregateResult` — Task 3 produz, Task 7 (`loader.load`) e Task 8 consomem. ✔
- `ExternalIdentityResolver.resolve(source, external_id, entity_type, create_fn)` — assinatura idêntica em Task 6 (def) e Task 7 (3 call sites: `_get_team_id`, `_get_player_id`, `_get_champion_id`). ✔
- `read(config) -> ReadResult` com `.rows` — Task 5 produz, Task 7 (`_load_fixture`) e Task 8 consomem `.rows`, `.rows_total`, `.dropped_*`. ✔
- `LoadReport.inserted: dict[str, int]` — Task 7 produz, Task 8 itera `report.inserted.items()`. ✔
- `OEConfig` campos — Task 4 define; Task 5/7/8 constroem com `data_dir`/`leagues`/`years`. ✔
- Migration rev `0005` / `down_revision '0004'` — consistente com a cadeia existente (0001→0004). ✔

Ajuste aplicado no self-review: Task 4 Step 5 dizia "import `field` por consistência" e depois "não importar se não usado" — contraditório; **fica `from dataclasses import dataclass` só**.
