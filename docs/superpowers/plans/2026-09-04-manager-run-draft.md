# Run + Draft (sub-projeto M2) — Plano de Implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** O jogador começa uma run, monta um elenco de 5 cartas (uma por role) abrindo pacotes de 3 e escolhendo, com 3 re-rolls de orçamento; run e elenco persistidos.

**Architecture:** Novo bounded context `manager`. `DraftMachine` (domínio puro, seedado) gera os pacotes deterministicamente; `RunService` (application) orquestra start/pick/reroll; 2 tabelas novas (`manager_runs`, `manager_run_slots`); router `/runs`. Pacote nunca é persistido — `GET /runs/{id}` regenera de `(seed, role, reroll_count)`.

**Tech Stack:** Python 3.12, SQLAlchemy 2.0, Alembic, FastAPI, numpy, pytest.

**Spec:** `docs/superpowers/specs/2026-09-04-manager-run-draft-design.md`

## Global Constraints

- Python 3.12; SQLAlchemy 2.0 declarativo (`Mapped[...]`, `mapped_column`, `from __future__ import annotations`).
- `src/manager/domain/draft.py` **NÃO importa** SQLAlchemy nem FastAPI — só stdlib + numpy + `src.shared_kernel.value_objects.Role`.
- Models são a fonte de verdade; migration `0007` autogerada de `Base.metadata` e revisada à mão; `alembic check` limpo depois.
- `role_enum` (`src.shared_kernel.sql_types`) REUSADO, nunca re-criado: na migration `postgresql.ENUM(..., name='role_type', create_type=False)` e **sem** `.create()`.
- `manager_runs.status` é `String(16)`, não enum PG. Valores: `DRAFTING`, `ROSTER_LOCKED`, `ABANDONED`.
- `DraftMachine.draft_pack` é **puro e determinístico entre processos** — usar hash estável (`hashlib`), NUNCA `hash()` do Python.
- Pacote nunca persistido — `RunService._view` / `get_run` regeneram.
- `RunService` nunca commita; `RunRepo.save` faz `flush`, não `commit` (o `get_session` do router commita — padrão do projeto).
- `POST /runs` abandona a run `DRAFTING` ativa (status → `ABANDONED`) antes de criar a nova. Uma run `ROSTER_LOCKED` NÃO é abandonada (fica no histórico).
- Endpoints novos: `raise HTTPException(...) from None`.
- `backend/alembic/env.py` ganha `import src.manager.domain.entities  # noqa: F401,E402`.
- Não quebrar nada. Testes com Postgres: `@pytest.mark.db`. Rodar tudo de `backend/`.
- Sem linter — seguir estilo dos vizinhos (aspas duplas, `from __future__ import annotations` no topo).

---

## File Structure

| Arquivo | Responsabilidade |
|---|---|
| `backend/src/manager/__init__.py` + `domain/__init__.py` + `application/__init__.py` + `infrastructure/__init__.py` + `infrastructure/sqlalchemy/__init__.py` | pacotes vazios |
| `backend/src/manager/domain/entities.py` | `ManagerRun`, `ManagerRunSlot` models |
| `backend/src/manager/domain/draft.py` | `PoolCard`, `draft_pack()` — puro |
| `backend/alembic/versions/0007_manager_run.py` | migration |
| `backend/alembic/env.py` | +1 import |
| `backend/src/manager/application/ports.py` | `CardPoolRepo`, `RunRepo` Protocols; `Card` dataclass |
| `backend/src/manager/application/run_service.py` | `RunService`, DTOs (`SlotView`, `RunView`, `RunSummary`), exceptions |
| `backend/src/manager/infrastructure/sqlalchemy/card_pool_repo.py` | `SqlAlchemyCardPoolRepo` |
| `backend/src/manager/infrastructure/sqlalchemy/run_repo.py` | `SqlAlchemyRunRepo` |
| `backend/interfaces/api/routers/manager.py` | router `/runs` (5 rotas) |
| `backend/interfaces/api/main.py` | `include_router(manager.router)` |
| `backend/tests/conftest.py` | +`manager_runs`, +`manager_run_slots` em `_ALL_TABLES` |
| `backend/tests/test_migrations.py` | +as 2 tabelas em `EXPECTED_TABLES` |
| `backend/tests/manager/domain/test_draft.py` | testes puros do `DraftMachine` |
| `backend/tests/manager/infrastructure/test_card_pool_repo.py` | testes do pool repo (`db`) |
| `backend/tests/manager/infrastructure/test_run_repo.py` | testes do run repo (`db`) |
| `backend/tests/manager/application/test_run_service.py` | testes do service (`db`) |
| `backend/tests/interfaces/test_manager_api.py` | smoke dos endpoints (`db`) |
| `docs/TECH_DEBT.md`, `CLAUDE.md`, `README.md` | TD-M2-1, comandos, contagem |

Todos os dirs de teste novos precisam de `__init__.py` (convenção do projeto).

---

### Task 1: Migration 0007 + models `ManagerRun` / `ManagerRunSlot`

**Files:**
- Create: `backend/src/manager/__init__.py`, `backend/src/manager/domain/__init__.py`, `backend/src/manager/application/__init__.py`, `backend/src/manager/infrastructure/__init__.py`, `backend/src/manager/infrastructure/sqlalchemy/__init__.py` (todos vazios)
- Create: `backend/src/manager/domain/entities.py`
- Create: `backend/alembic/versions/0007_manager_run.py`
- Modify: `backend/alembic/env.py`
- Modify: `backend/tests/conftest.py` (`_ALL_TABLES` + comentário)
- Modify: `backend/tests/test_migrations.py` (`EXPECTED_TABLES`)
- Test: `backend/tests/test_migrations.py`

**Interfaces:**
- Consumes: `src.shared_kernel.database.Base`, `src.shared_kernel.sql_types.role_enum`, `src.shared_kernel.value_objects.Role`
- Produces:
  - `ManagerRun` (tabela `manager_runs`): `id` PK, `seed` BigInteger, `status` String(16), `rerolls_remaining` SmallInteger, `created_at` DateTime(tz) server_default now; `relationship("ManagerRunSlot", ...)` chamado `slots` (lazy, cascade all/delete-orphan)
  - `ManagerRunSlot` (tabela `manager_run_slots`): PK `(run_id, role)`; `run_id` FK `manager_runs.id` ondelete CASCADE; `role` `role_enum`; `reroll_count` SmallInteger server_default "0"; `picked_player_season_id` FK `player_seasons.id` nullable

- [ ] **Step 1: Write the models**

Create `backend/src/manager/domain/entities.py`:

```python
"""Entidades do bounded context 'manager' — a run e seus 5 slots de draft."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    Integer,
    SmallInteger,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.shared_kernel.database import Base
from src.shared_kernel.sql_types import role_enum
from src.shared_kernel.value_objects import Role


class ManagerRun(Base):
    __tablename__ = "manager_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    seed: Mapped[int] = mapped_column(BigInteger)
    status: Mapped[str] = mapped_column(String(16))
    rerolls_remaining: Mapped[int] = mapped_column(SmallInteger)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    slots: Mapped[list["ManagerRunSlot"]] = relationship(
        back_populates="run",
        cascade="all, delete-orphan",
        order_by="ManagerRunSlot.role",
    )


class ManagerRunSlot(Base):
    __tablename__ = "manager_run_slots"

    run_id: Mapped[int] = mapped_column(
        ForeignKey("manager_runs.id", ondelete="CASCADE"), primary_key=True
    )
    role: Mapped[Role] = mapped_column(role_enum, primary_key=True)
    reroll_count: Mapped[int] = mapped_column(SmallInteger, server_default="0")
    picked_player_season_id: Mapped[int | None] = mapped_column(
        ForeignKey("player_seasons.id"), nullable=True
    )

    run: Mapped[ManagerRun] = relationship(back_populates="slots")
```

- [ ] **Step 2: env.py**

`backend/alembic/env.py` — após `import src.shared_kernel.identity`:

```python
import src.manager.domain.entities  # noqa: F401,E402
```

- [ ] **Step 3: Write the migration**

Create `backend/alembic/versions/0007_manager_run.py`:

```python
"""manager_run — run do Modo Manager + seus 5 slots de draft

manager_runs: uma run de draft (seed, status DRAFTING/ROSTER_LOCKED/ABANDONED,
orçamento de re-rolls). manager_run_slots: 5 linhas por run, uma por role, com
o pacote atual (reroll_count) e a carta escolhida (picked_player_season_id).
Reusa o ENUM role_type da 0001 (create_type=False, sem .create()).
Autogerada de Base.metadata e revisada à mão.

Revision ID: 0007
Revises: 0006
Create Date: 2026-09-04 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '0007'
down_revision: Union[str, Sequence[str], None] = '0006'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

role_type = postgresql.ENUM(
    'TOP', 'JUNGLE', 'MID', 'ADC', 'SUPPORT',
    name='role_type', create_type=False,
)


def upgrade() -> None:
    op.create_table(
        'manager_runs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('seed', sa.BigInteger(), nullable=False),
        sa.Column('status', sa.String(length=16), nullable=False),
        sa.Column('rerolls_remaining', sa.SmallInteger(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True),
                  server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_manager_runs')),
    )
    op.create_table(
        'manager_run_slots',
        sa.Column('run_id', sa.Integer(), nullable=False),
        sa.Column('role', role_type, nullable=False),
        sa.Column('reroll_count', sa.SmallInteger(),
                  server_default=sa.text('0'), nullable=False),
        sa.Column('picked_player_season_id', sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ['run_id'], ['manager_runs.id'], ondelete='CASCADE',
            name=op.f('fk_manager_run_slots_run_id_manager_runs')),
        sa.ForeignKeyConstraint(
            ['picked_player_season_id'], ['player_seasons.id'],
            name=op.f('fk_manager_run_slots_picked_player_season_id_player_seasons')),
        sa.PrimaryKeyConstraint('run_id', 'role', name=op.f('pk_manager_run_slots')),
    )


def downgrade() -> None:
    op.drop_table('manager_run_slots')
    op.drop_table('manager_runs')
```

- [ ] **Step 4: conftest + test_migrations**

`backend/tests/conftest.py`: bump the comment count (`20` → `22`); add `"manager_run_slots",` and `"manager_runs",` at the top of `_ALL_TABLES` (slots first — FK; `CASCADE` also covers).

`backend/tests/test_migrations.py`: add `"manager_runs"` and `"manager_run_slots"` to `EXPECTED_TABLES`.

- [ ] **Step 5: Run migration + tests**

```
cd backend && alembic upgrade head
cd backend && alembic check          # -> "No new upgrade operations detected."
cd backend && alembic downgrade 0006 && alembic upgrade head
cd backend && python -m pytest tests/test_migrations.py -q
cd backend && python -m pytest -q     # 221 -> 221 (nada novo aqui)
```

- [ ] **Step 6: Commit**

```bash
git add backend/src/manager/ backend/alembic/versions/0007_manager_run.py backend/alembic/env.py backend/tests/conftest.py backend/tests/test_migrations.py
git commit -m "feat(manager): tabelas manager_runs + manager_run_slots + migration 0007"
```

---

### Task 2: `DraftMachine` — `draft_pack()` puro

**Files:**
- Create: `backend/src/manager/domain/draft.py`
- Create: `backend/tests/manager/__init__.py`, `backend/tests/manager/domain/__init__.py`
- Test: `backend/tests/manager/domain/test_draft.py`

**Interfaces:**
- Consumes: `src.shared_kernel.value_objects.Role`
- Produces:
  - `PoolCard` (frozen dataclass): `player_season_id: int`, `player_id: int`, `overall: float`
  - `draft_pack(seed: int, role: Role, reroll_count: int, pool: list[PoolCard]) -> list[int]` — os player_season_ids do pacote atual (≤ 3)

- [ ] **Step 1: Write the failing test**

Create `backend/tests/manager/domain/test_draft.py`:

```python
from __future__ import annotations

from src.manager.domain.draft import PoolCard, draft_pack
from src.shared_kernel.value_objects import Role


def _pool(n: int, start: int = 1) -> list[PoolCard]:
    # n cartas, 1 player_season por player (player_id == player_season_id)
    return [PoolCard(player_season_id=i, player_id=i, overall=50.0 + i)
            for i in range(start, start + n)]


def test_pack_is_three_distinct():
    pack = draft_pack(seed=15, role=Role.MID, reroll_count=0, pool=_pool(20))
    assert len(pack) == 3
    assert len(set(pack)) == 3
    assert all(pid in {c.player_season_id for c in _pool(20)} for pid in pack)


def test_deterministic_across_calls():
    a = draft_pack(15, Role.MID, 0, _pool(20))
    b = draft_pack(15, Role.MID, 0, _pool(20))
    assert a == b


def test_reroll_changes_pack_and_dedups_by_player():
    pool = _pool(20)
    p0 = draft_pack(15, Role.MID, 0, pool)
    p1 = draft_pack(15, Role.MID, 1, pool)
    assert p0 != p1
    # dedup por role: nenhum player_id do pacote 0 aparece no pacote 1
    seen0 = {c.player_id for c in pool if c.player_season_id in p0}
    seen1 = {c.player_id for c in pool if c.player_season_id in p1}
    assert seen0.isdisjoint(seen1)


def test_roles_are_independent():
    mid = draft_pack(15, Role.MID, 0, _pool(20))
    adc = draft_pack(15, Role.ADC, 0, _pool(20))
    assert mid != adc  # seed de role diferente


def test_pool_smaller_than_three_returns_what_is_left():
    assert len(draft_pack(15, Role.TOP, 0, _pool(2))) == 2
    assert draft_pack(15, Role.TOP, 0, []) == []


def test_reroll_exhausts_small_pool_gracefully():
    pool = _pool(4)             # 4 players
    p0 = draft_pack(15, Role.TOP, 0, pool)      # 3 vistos
    p1 = draft_pack(15, Role.TOP, 1, pool)      # 1 sobra
    assert len(p0) == 3 and len(p1) == 1
    p2 = draft_pack(15, Role.TOP, 2, pool)      # 0 sobra
    assert p2 == []
```

- [ ] **Step 2: Run test to verify it fails**

```
cd backend && python -m pytest tests/manager/domain/test_draft.py -q
```
Expected: FAIL — `ModuleNotFoundError: ...manager.domain.draft`

- [ ] **Step 3: Implement `draft.py`**

Create `backend/src/manager/domain/draft.py`:

```python
"""DraftMachine — geração determinística dos pacotes de draft.

Puro: sem I/O, sem SQLAlchemy. O pacote de um role é função de
(run.seed, role, reroll_count) + o pool daquele role. Regenera os pacotes
0..reroll_count em sequência pra aplicar o dedup por role.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass

import numpy as np

from src.shared_kernel.value_objects import Role

_PACK_SIZE = 3


@dataclass(frozen=True)
class PoolCard:
    player_season_id: int
    player_id: int
    overall: float


def _seed_for(seed: int, role: Role) -> int:
    h = hashlib.sha256(f"{seed}:{role.value}".encode()).digest()
    return int.from_bytes(h[:8], "big")


def draft_pack(
    seed: int, role: Role, reroll_count: int, pool: list[PoolCard]
) -> list[int]:
    rng = np.random.default_rng(_seed_for(seed, role))
    ordered = sorted(pool, key=lambda c: c.player_season_id)
    seen_players: set[int] = set()
    pack: list[PoolCard] = []
    for _ in range(reroll_count + 1):
        available = [c for c in ordered if c.player_id not in seen_players]
        if not available:
            pack = []
            continue
        k = min(_PACK_SIZE, len(available))
        idx = rng.choice(len(available), size=k, replace=False)
        pack = [available[int(i)] for i in idx]
        seen_players.update(c.player_id for c in pack)
    return [c.player_season_id for c in pack]
```

- [ ] **Step 4: Run tests to verify they pass**

```
cd backend && python -m pytest tests/manager/domain/test_draft.py -q
```
Expected: PASS (6)

```
cd backend && python -m pytest -m "not db" -q
```
Expected: verde.

- [ ] **Step 5: Commit**

```bash
git add backend/src/manager/domain/draft.py backend/tests/manager/
git commit -m "feat(manager): DraftMachine — draft_pack() puro e determinístico"
```

---

### Task 3: `manager/application/ports.py` + adapters SQLAlchemy

**Files:**
- Create: `backend/src/manager/application/ports.py`
- Create: `backend/src/manager/infrastructure/sqlalchemy/card_pool_repo.py`
- Create: `backend/src/manager/infrastructure/sqlalchemy/run_repo.py`
- Create: `backend/tests/manager/infrastructure/__init__.py`
- Test: `backend/tests/manager/infrastructure/test_card_pool_repo.py`, `backend/tests/manager/infrastructure/test_run_repo.py`

**Interfaces:**
- Consumes: `PoolCard` (Task 2); `ManagerRun`, `ManagerRunSlot` (Task 1); `src.performance.domain.entities.PlayerSeasonProfile`; `src.roster.domain.entities.Player, TeamSeason, Team, Season, Region`; `src.rating.domain.entities.PlayerSeasonOverall`; `src.shared_kernel.value_objects.Role`
- Produces:
  - `Card` (frozen dataclass): `player_season_id: int`, `handle: str`, `role: Role`, `overall: float`, `cohort_size: int`, `team_name: str`, `season_year: int`, `season_split: str`, `region_code: str`
  - `CardPoolRepo` Protocol: `pool_for_role(role: Role) -> list[PoolCard]`, `cards_by_ids(player_season_ids: list[int]) -> dict[int, Card]`
  - `RunRepo` Protocol: `active_drafting() -> ManagerRun | None`, `create(seed: int) -> ManagerRun`, `get(run_id: int) -> ManagerRun | None`, `list_all() -> list[ManagerRun]`, `save(run: ManagerRun) -> None`
  - `SqlAlchemyCardPoolRepo`, `SqlAlchemyRunRepo`
  - `ROLES: tuple[Role, ...]` — ordem canônica (TOP, JUNGLE, MID, ADC, SUPPORT); definir aqui ou reusar de `rating.domain.services` (import). **Definir local em `ports.py`** pra não acoplar `manager` → `rating` só por isso.

- [ ] **Step 1: Write the ports**

Create `backend/src/manager/application/ports.py`:

```python
"""Portas do bounded context 'manager'."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable

from src.manager.domain.draft import PoolCard
from src.manager.domain.entities import ManagerRun
from src.shared_kernel.value_objects import Role

ROLES: tuple[Role, ...] = (Role.TOP, Role.JUNGLE, Role.MID, Role.ADC, Role.SUPPORT)


@dataclass(frozen=True)
class Card:
    player_season_id: int
    handle: str
    role: Role
    overall: float
    cohort_size: int
    team_name: str
    season_year: int
    season_split: str
    region_code: str


@runtime_checkable
class CardPoolRepo(Protocol):
    def pool_for_role(self, role: Role) -> list[PoolCard]: ...
    def cards_by_ids(self, player_season_ids: list[int]) -> dict[int, Card]: ...


@runtime_checkable
class RunRepo(Protocol):
    def active_drafting(self) -> ManagerRun | None: ...
    def create(self, seed: int) -> ManagerRun: ...
    def get(self, run_id: int) -> ManagerRun | None: ...
    def list_all(self) -> list[ManagerRun]: ...
    def save(self, run: ManagerRun) -> None: ...
```

- [ ] **Step 2: Write the failing tests**

Create `backend/tests/manager/infrastructure/test_card_pool_repo.py`:

```python
from __future__ import annotations

import pytest
from sqlalchemy import func, select

from scripts.recompute_card_overalls.__main__ import run as recompute_cards
from scripts.seed.config import SeedConfig
from scripts.seed.generate import generate
from scripts.seed.load import load
from src.manager.application.ports import Card
from src.manager.infrastructure.sqlalchemy.card_pool_repo import SqlAlchemyCardPoolRepo
from src.performance.domain.entities import PlayerSeasonProfile
from src.rating.domain.entities import PlayerSeasonOverall
from src.shared_kernel.value_objects import Role

pytestmark = pytest.mark.db

SMALL = SeedConfig(regions=("KR", "EU"), seasons_per_league=2, teams_per_season=3,
                   champions=6, pro_pool_size=3, rng_seed=7)


def _seed_and_rate(db_session):
    load(db_session, generate(SMALL))
    db_session.flush()
    recompute_cards(db_session, None)
    db_session.flush()


def test_pool_for_role_only_rated_cards(db_session):
    _seed_and_rate(db_session)
    repo = SqlAlchemyCardPoolRepo(db_session)
    mids = repo.pool_for_role(Role.MID)

    rated_mid = db_session.scalar(
        select(func.count()).select_from(PlayerSeasonProfile)
        .join(PlayerSeasonOverall,
              PlayerSeasonOverall.player_season_id == PlayerSeasonProfile.id)
        .where(PlayerSeasonProfile.role == Role.MID)
    )
    assert len(mids) == rated_mid
    assert all(c.player_season_id > 0 and c.player_id > 0 for c in mids)


def test_pool_excludes_unrated(db_session):
    load(db_session, generate(SMALL))
    db_session.flush()
    # sem recompute -> nenhuma carta avaliada -> pool vazio
    assert SqlAlchemyCardPoolRepo(db_session).pool_for_role(Role.TOP) == []


def test_cards_by_ids_hydrates(db_session):
    _seed_and_rate(db_session)
    repo = SqlAlchemyCardPoolRepo(db_session)
    pool = repo.pool_for_role(Role.ADC)
    ids = [pool[0].player_season_id, pool[1].player_season_id]

    cards = repo.cards_by_ids(ids)
    assert set(cards) == set(ids)
    c = cards[ids[0]]
    assert isinstance(c, Card)
    assert c.role == Role.ADC
    assert c.handle and c.team_name and c.region_code
    assert 0.0 <= c.overall <= 100.0
    assert c.season_year > 0

    assert repo.cards_by_ids([]) == {}
```

Create `backend/tests/manager/infrastructure/test_run_repo.py`:

```python
from __future__ import annotations

import pytest
from sqlalchemy import func, select

from src.manager.domain.entities import ManagerRun, ManagerRunSlot
from src.manager.infrastructure.sqlalchemy.run_repo import SqlAlchemyRunRepo
from src.shared_kernel.value_objects import Role

pytestmark = pytest.mark.db


def test_create_makes_run_and_five_slots(db_session):
    repo = SqlAlchemyRunRepo(db_session)
    run = repo.create(seed=15)
    db_session.flush()

    assert run.status == "DRAFTING"
    assert run.rerolls_remaining == 3
    assert run.seed == 15
    slots = db_session.scalars(
        select(ManagerRunSlot).where(ManagerRunSlot.run_id == run.id)
    ).all()
    assert {s.role for s in slots} == set(Role)
    assert all(s.reroll_count == 0 and s.picked_player_season_id is None for s in slots)


def test_active_drafting_finds_only_drafting(db_session):
    repo = SqlAlchemyRunRepo(db_session)
    r1 = repo.create(seed=1)
    db_session.flush()
    assert repo.active_drafting().id == r1.id

    r1.status = "ABANDONED"
    repo.save(r1)
    db_session.flush()
    assert repo.active_drafting() is None


def test_get_and_list(db_session):
    repo = SqlAlchemyRunRepo(db_session)
    a = repo.create(seed=1); db_session.flush()
    b = repo.create(seed=2); db_session.flush()

    assert repo.get(a.id).seed == 1
    assert repo.get(999999) is None
    ids = [r.id for r in repo.list_all()]
    assert a.id in ids and b.id in ids
```

- [ ] **Step 3: Run tests to verify they fail**

```
cd backend && python -m pytest tests/manager/infrastructure/ -q
```
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 4: Write `SqlAlchemyCardPoolRepo`**

Create `backend/src/manager/infrastructure/sqlalchemy/card_pool_repo.py`:

```python
"""Implementação SQLAlchemy de CardPoolRepo — só player_seasons com overall."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.manager.application.ports import Card
from src.manager.domain.draft import PoolCard
from src.performance.domain.entities import PlayerSeasonProfile
from src.rating.domain.entities import PlayerSeasonOverall
from src.roster.domain.entities import Player, Region, Season, Team, TeamSeason
from src.shared_kernel.value_objects import Role


class SqlAlchemyCardPoolRepo:
    def __init__(self, session: Session) -> None:
        self._session = session

    def pool_for_role(self, role: Role) -> list[PoolCard]:
        stmt = (
            select(
                PlayerSeasonProfile.id,
                PlayerSeasonProfile.player_id,
                PlayerSeasonOverall.overall,
            )
            .join(
                PlayerSeasonOverall,
                PlayerSeasonOverall.player_season_id == PlayerSeasonProfile.id,
            )
            .where(PlayerSeasonProfile.role == role)
            .order_by(PlayerSeasonProfile.id)
        )
        return [
            PoolCard(player_season_id=r[0], player_id=r[1], overall=float(r[2]))
            for r in self._session.execute(stmt)
        ]

    def cards_by_ids(self, player_season_ids: list[int]) -> dict[int, Card]:
        if not player_season_ids:
            return {}
        stmt = (
            select(
                PlayerSeasonProfile.id,
                Player.handle,
                PlayerSeasonProfile.role,
                PlayerSeasonOverall.overall,
                PlayerSeasonOverall.cohort_size,
                Team.name,
                Season.year,
                Season.split_name,
                Region.code,
            )
            .join(Player, Player.id == PlayerSeasonProfile.player_id)
            .join(
                PlayerSeasonOverall,
                PlayerSeasonOverall.player_season_id == PlayerSeasonProfile.id,
            )
            .join(TeamSeason, TeamSeason.id == PlayerSeasonProfile.team_season_id)
            .join(Team, Team.id == TeamSeason.team_id)
            .join(Region, Region.id == Team.region_id)
            .join(Season, Season.id == TeamSeason.season_id)
            .where(PlayerSeasonProfile.id.in_(player_season_ids))
        )
        out: dict[int, Card] = {}
        for r in self._session.execute(stmt):
            out[r[0]] = Card(
                player_season_id=r[0],
                handle=r[1],
                role=r[2],
                overall=float(r[3]),
                cohort_size=r[4],
                team_name=r[5],
                season_year=r[6],
                season_split=r[7],
                region_code=r[8],
            )
        return out
```

- [ ] **Step 5: Write `SqlAlchemyRunRepo`**

Create `backend/src/manager/infrastructure/sqlalchemy/run_repo.py`:

```python
"""Implementação SQLAlchemy de RunRepo."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from src.manager.application.ports import ROLES
from src.manager.domain.entities import ManagerRun, ManagerRunSlot

_INITIAL_REROLLS = 3


class SqlAlchemyRunRepo:
    def __init__(self, session: Session) -> None:
        self._session = session

    def active_drafting(self) -> ManagerRun | None:
        return self._session.scalar(
            select(ManagerRun)
            .where(ManagerRun.status == "DRAFTING")
            .order_by(ManagerRun.id.desc())
            .options(selectinload(ManagerRun.slots))
            .limit(1)
        )

    def create(self, seed: int) -> ManagerRun:
        run = ManagerRun(
            seed=seed, status="DRAFTING", rerolls_remaining=_INITIAL_REROLLS,
            slots=[ManagerRunSlot(role=role, reroll_count=0) for role in ROLES],
        )
        self._session.add(run)
        self._session.flush()
        return run

    def get(self, run_id: int) -> ManagerRun | None:
        return self._session.scalar(
            select(ManagerRun)
            .where(ManagerRun.id == run_id)
            .options(selectinload(ManagerRun.slots))
        )

    def list_all(self) -> list[ManagerRun]:
        return list(
            self._session.scalars(
                select(ManagerRun).order_by(ManagerRun.created_at.desc(), ManagerRun.id.desc())
            )
        )

    def save(self, run: ManagerRun) -> None:
        self._session.flush()
```

**Nota:** `save` só faz `flush` porque `run` e seus `slots` já estão na sessão (attached) — mutações no objeto são rastreadas. `create` já faz `add` + `flush`.

- [ ] **Step 6: Run tests**

```
cd backend && python -m pytest tests/manager/infrastructure/ -q
```
Expected: PASS (6).

```
cd backend && python -m pytest -q
```
Expected: verde (221 + 6).

- [ ] **Step 7: Commit**

```bash
git add backend/src/manager/application/ports.py backend/src/manager/infrastructure/ backend/tests/manager/infrastructure/
git commit -m "feat(manager): CardPoolRepo + RunRepo (portas + adapters SQLAlchemy)"
```

---

### Task 4: `RunService`

**Files:**
- Create: `backend/src/manager/application/run_service.py`
- Create: `backend/tests/manager/application/__init__.py`
- Test: `backend/tests/manager/application/test_run_service.py`

**Interfaces:**
- Consumes: `CardPoolRepo`, `RunRepo`, `Card`, `ROLES` (Task 3); `draft_pack`, `PoolCard` (Task 2); `ManagerRun`, `ManagerRunSlot` (Task 1); `Role`
- Produces:
  - Exceptions: `RunNotFound`, `RunNotDrafting`, `SlotAlreadyPicked`, `NoRerollsLeft`, `CardNotInPack`
  - `SlotView` (frozen): `role: Role`, `picked: Card | None`, `pack: list[Card] | None`
  - `RunView` (frozen): `id: int`, `seed: int`, `status: str`, `rerolls_remaining: int`, `slots: list[SlotView]`
  - `RunSummary` (frozen): `id: int`, `seed: int`, `status: str`, `created_at: datetime`
  - `RunService(runs, pool)` with `.start_run(seed: int | None) -> RunView`, `.get_run(run_id) -> RunView`, `.pick(run_id, role, player_season_id) -> RunView`, `.reroll(run_id, role) -> RunView`, `.list_runs() -> list[RunSummary]`

- [ ] **Step 1: Write the failing test**

Create `backend/tests/manager/application/test_run_service.py`:

```python
from __future__ import annotations

import pytest

from scripts.recompute_card_overalls.__main__ import run as recompute_cards
from scripts.seed.config import SeedConfig
from scripts.seed.generate import generate
from scripts.seed.load import load
from src.manager.application.run_service import (
    CardNotInPack,
    NoRerollsLeft,
    RunNotDrafting,
    RunNotFound,
    RunService,
    SlotAlreadyPicked,
)
from src.manager.infrastructure.sqlalchemy.card_pool_repo import SqlAlchemyCardPoolRepo
from src.manager.infrastructure.sqlalchemy.run_repo import SqlAlchemyRunRepo
from src.shared_kernel.value_objects import Role

pytestmark = pytest.mark.db

SMALL = SeedConfig(regions=("KR", "EU"), seasons_per_league=2, teams_per_season=3,
                   champions=6, pro_pool_size=3, rng_seed=7)


@pytest.fixture
def svc(db_session):
    load(db_session, generate(SMALL))
    db_session.flush()
    recompute_cards(db_session, None)
    db_session.flush()
    return RunService(SqlAlchemyRunRepo(db_session), SqlAlchemyCardPoolRepo(db_session))


def _draft_all(svc, view):
    for slot in view.slots:
        if slot.picked is None:
            view = svc.pick(view.id, slot.role, slot.pack[0].player_season_id)
    return view


def test_start_run_creates_and_abandons_previous(svc, db_session):
    v1 = svc.start_run(seed=15)
    assert v1.status == "DRAFTING"
    assert v1.rerolls_remaining == 3
    assert len(v1.slots) == 5

    v2 = svc.start_run(seed=16)
    assert v2.id != v1.id
    assert svc.get_run(v1.id).status == "ABANDONED"


def test_get_run_hydrates_packs(svc):
    v = svc.start_run(seed=15)
    for slot in v.slots:
        assert slot.picked is None
        assert slot.pack is not None and 1 <= len(slot.pack) <= 3
        assert all(c.handle and c.role == slot.role for c in slot.pack)


def test_get_run_404(svc):
    with pytest.raises(RunNotFound):
        svc.get_run(999999)


def test_pick_sets_slot_and_locks_on_fifth(svc):
    v = svc.start_run(seed=15)
    mid_pack = next(s.pack for s in v.slots if s.role == Role.MID)
    v = svc.pick(v.id, Role.MID, mid_pack[0].player_season_id)
    mid_slot = next(s for s in v.slots if s.role == Role.MID)
    assert mid_slot.picked is not None
    assert mid_slot.picked.player_season_id == mid_pack[0].player_season_id
    assert mid_slot.pack is None

    v = _draft_all(svc, v)
    assert v.status == "ROSTER_LOCKED"


def test_pick_card_not_in_pack(svc):
    v = svc.start_run(seed=15)
    with pytest.raises(CardNotInPack):
        svc.pick(v.id, Role.TOP, 999999)


def test_pick_already_picked_slot(svc):
    v = svc.start_run(seed=15)
    top_pack = next(s.pack for s in v.slots if s.role == Role.TOP)
    svc.pick(v.id, Role.TOP, top_pack[0].player_season_id)
    with pytest.raises(SlotAlreadyPicked):
        svc.pick(v.id, Role.TOP, top_pack[0].player_season_id)


def test_pick_on_locked_run(svc):
    v = svc.start_run(seed=15)
    v = _draft_all(svc, v)
    with pytest.raises(RunNotDrafting):
        svc.pick(v.id, Role.TOP, 1)


def test_reroll_spends_budget_and_changes_pack(svc):
    v = svc.start_run(seed=15)
    top_before = next(s.pack for s in v.slots if s.role == Role.TOP)
    v = svc.reroll(v.id, Role.TOP)
    assert v.rerolls_remaining == 2
    top_after = next(s.pack for s in v.slots if s.role == Role.TOP)
    assert [c.player_season_id for c in top_after] != [c.player_season_id for c in top_before]


def test_reroll_exhausts_budget(svc):
    v = svc.start_run(seed=15)
    svc.reroll(v.id, Role.TOP)
    svc.reroll(v.id, Role.MID)
    svc.reroll(v.id, Role.ADC)
    with pytest.raises(NoRerollsLeft):
        svc.reroll(v.id, Role.SUPPORT)


def test_reroll_picked_slot(svc):
    v = svc.start_run(seed=15)
    top_pack = next(s.pack for s in v.slots if s.role == Role.TOP)
    svc.pick(v.id, Role.TOP, top_pack[0].player_season_id)
    with pytest.raises(SlotAlreadyPicked):
        svc.reroll(v.id, Role.TOP)


def test_list_runs(svc):
    svc.start_run(seed=1)
    svc.start_run(seed=2)
    runs = svc.list_runs()
    assert len(runs) >= 2
    assert runs[0].created_at >= runs[-1].created_at
```

- [ ] **Step 2: Run test to verify it fails**

```
cd backend && python -m pytest tests/manager/application/test_run_service.py -q
```
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Write `run_service.py`**

Create `backend/src/manager/application/run_service.py`:

```python
"""RunService — orquestra o loop de draft: start / get / pick / reroll / list.

Nunca commita (RunRepo.save faz flush; o get_session do router commita). O
pacote de cada slot aberto é regenerado por draft_pack — nunca persistido.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime

from src.manager.application.ports import ROLES, Card, CardPoolRepo, RunRepo
from src.manager.domain.draft import draft_pack
from src.manager.domain.entities import ManagerRun, ManagerRunSlot
from src.shared_kernel.value_objects import Role

_DRAFTING = "DRAFTING"
_ROSTER_LOCKED = "ROSTER_LOCKED"
_ABANDONED = "ABANDONED"


class RunNotFound(Exception):
    def __init__(self, run_id: int) -> None:
        super().__init__(f"run {run_id} não existe")


class RunNotDrafting(Exception):
    def __init__(self, run_id: int, status: str) -> None:
        super().__init__(f"run {run_id} não está em DRAFTING (status={status})")


class SlotAlreadyPicked(Exception):
    def __init__(self, role: Role) -> None:
        super().__init__(f"slot {role.value} já tem carta escolhida")


class NoRerollsLeft(Exception):
    def __init__(self) -> None:
        super().__init__("sem re-rolls no orçamento")


class CardNotInPack(Exception):
    def __init__(self, player_season_id: int, role: Role) -> None:
        super().__init__(
            f"carta {player_season_id} não está no pacote atual de {role.value}"
        )


@dataclass(frozen=True)
class SlotView:
    role: Role
    picked: Card | None
    pack: list[Card] | None


@dataclass(frozen=True)
class RunView:
    id: int
    seed: int
    status: str
    rerolls_remaining: int
    slots: list[SlotView]


@dataclass(frozen=True)
class RunSummary:
    id: int
    seed: int
    status: str
    created_at: datetime


class RunService:
    def __init__(self, runs: RunRepo, pool: CardPoolRepo) -> None:
        self._runs = runs
        self._pool = pool

    # --- comandos --------------------------------------------------------

    def start_run(self, seed: int | None) -> RunView:
        active = self._runs.active_drafting()
        if active is not None:
            active.status = _ABANDONED
            self._runs.save(active)
        real_seed = seed if seed is not None else int.from_bytes(os.urandom(8), "big")
        run = self._runs.create(real_seed)
        return self._view(run)

    def get_run(self, run_id: int) -> RunView:
        return self._view(self._require(run_id))

    def pick(self, run_id: int, role: Role, player_season_id: int) -> RunView:
        run = self._require(run_id)
        if run.status != _DRAFTING:
            raise RunNotDrafting(run_id, run.status)
        slot = self._slot(run, role)
        if slot.picked_player_season_id is not None:
            raise SlotAlreadyPicked(role)
        pack_ids = self._pack_ids(run.seed, role, slot.reroll_count)
        if player_season_id not in pack_ids:
            raise CardNotInPack(player_season_id, role)
        slot.picked_player_season_id = player_season_id
        if all(s.picked_player_season_id is not None for s in run.slots):
            run.status = _ROSTER_LOCKED
        self._runs.save(run)
        return self._view(run)

    def reroll(self, run_id: int, role: Role) -> RunView:
        run = self._require(run_id)
        if run.status != _DRAFTING:
            raise RunNotDrafting(run_id, run.status)
        slot = self._slot(run, role)
        if slot.picked_player_season_id is not None:
            raise SlotAlreadyPicked(role)
        if run.rerolls_remaining <= 0:
            raise NoRerollsLeft()
        slot.reroll_count += 1
        run.rerolls_remaining -= 1
        self._runs.save(run)
        return self._view(run)

    def list_runs(self) -> list[RunSummary]:
        return [
            RunSummary(id=r.id, seed=r.seed, status=r.status, created_at=r.created_at)
            for r in self._runs.list_all()
        ]

    # --- helpers --------------------------------------------------------

    def _require(self, run_id: int) -> ManagerRun:
        run = self._runs.get(run_id)
        if run is None:
            raise RunNotFound(run_id)
        return run

    def _slot(self, run: ManagerRun, role: Role) -> ManagerRunSlot:
        for s in run.slots:
            if s.role == role:
                return s
        raise CardNotInPack(-1, role)  # inalcançável: toda run tem os 5 slots

    def _pack_ids(self, seed: int, role: Role, reroll_count: int) -> list[int]:
        return draft_pack(seed, role, reroll_count, self._pool.pool_for_role(role))

    def _view(self, run: ManagerRun) -> RunView:
        # 1. colher todos os player_season_ids necessários (picks + pacotes abertos)
        needed: set[int] = set()
        slot_packs: dict[Role, list[int]] = {}
        for s in _ordered_slots(run):
            if s.picked_player_season_id is not None:
                needed.add(s.picked_player_season_id)
            else:
                ids = self._pack_ids(run.seed, s.role, s.reroll_count)
                slot_packs[s.role] = ids
                needed.update(ids)
        cards = self._pool.cards_by_ids(list(needed)) if needed else {}

        slots: list[SlotView] = []
        for s in _ordered_slots(run):
            if s.picked_player_season_id is not None:
                slots.append(SlotView(
                    role=s.role, picked=cards.get(s.picked_player_season_id), pack=None
                ))
            else:
                ids = slot_packs[s.role]
                slots.append(SlotView(
                    role=s.role, picked=None,
                    pack=[cards[i] for i in ids if i in cards],
                ))
        return RunView(
            id=run.id, seed=run.seed, status=run.status,
            rerolls_remaining=run.rerolls_remaining, slots=slots,
        )


def _ordered_slots(run: ManagerRun) -> list[ManagerRunSlot]:
    by_role = {s.role: s for s in run.slots}
    return [by_role[r] for r in ROLES]
```

**Nota pro implementador:** `_view` chama `pool_for_role` uma vez por slot aberto
(via `_pack_ids`). Aceitável no MVP (5 roles). Se o revisor pedir, memoizar
`pool_for_role` num dict local por `_view`.

- [ ] **Step 4: Run tests**

```
cd backend && python -m pytest tests/manager/application/test_run_service.py -q
```
Expected: PASS.

```
cd backend && python -m pytest tests/manager/ -q
```
Expected: verde.

- [ ] **Step 5: Commit**

```bash
git add backend/src/manager/application/run_service.py backend/tests/manager/application/
git commit -m "feat(manager): RunService — start/get/pick/reroll/list do draft"
```

---

### Task 5: Router `/runs` + registro

**Files:**
- Create: `backend/interfaces/api/routers/manager.py`
- Modify: `backend/interfaces/api/main.py`
- Create: `backend/tests/interfaces/__init__.py` (se não existir — provável que exista)
- Test: `backend/tests/interfaces/test_manager_api.py`

**Interfaces:**
- Consumes: `RunService` + DTOs + exceptions (Task 4); `SqlAlchemyRunRepo`, `SqlAlchemyCardPoolRepo` (Task 3); `get_session`; `src.shared_kernel.value_objects.Role`
- Produces: 5 rotas sob `/runs` (ver spec §7); router registrado em `main.py`

- [ ] **Step 1: Write the failing test**

Create `backend/tests/interfaces/test_manager_api.py`:

```python
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from interfaces.api.deps import get_session
from interfaces.api.main import app
from scripts.recompute_card_overalls.__main__ import run as recompute_cards
from scripts.seed.config import SeedConfig
from scripts.seed.generate import generate
from scripts.seed.load import load

pytestmark = pytest.mark.db

SMALL = SeedConfig(regions=("KR", "EU"), seasons_per_league=2, teams_per_season=3,
                   champions=6, pro_pool_size=3, rng_seed=7)


@pytest.fixture
def client(db_session):
    load(db_session, generate(SMALL))
    db_session.flush()
    recompute_cards(db_session, None)
    db_session.flush()
    app.dependency_overrides[get_session] = lambda: db_session
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_full_draft_flow(client):
    r = client.post("/runs", json={"seed": 15})
    assert r.status_code == 200
    run = r.json()
    assert run["status"] == "DRAFTING"
    assert run["rerolls_remaining"] == 3
    assert len(run["slots"]) == 5
    rid = run["id"]

    # re-roll TOP
    r = client.post(f"/runs/{rid}/slots/TOP/reroll")
    assert r.status_code == 200
    assert r.json()["rerolls_remaining"] == 2

    # draftar os 5
    run = client.get(f"/runs/{rid}").json()
    for slot in run["slots"]:
        pid = slot["pack"][0]["player_season_id"]
        r = client.post(f"/runs/{rid}/slots/{slot['role']}/pick",
                        json={"player_season_id": pid})
        assert r.status_code == 200
        run = r.json()
    assert run["status"] == "ROSTER_LOCKED"


def test_errors(client):
    assert client.get("/runs/999999").status_code == 404
    rid = client.post("/runs", json={}).json()["id"]
    assert client.post(f"/runs/{rid}/slots/TOP/pick",
                       json={"player_season_id": 999999}).status_code == 422
    assert client.post(f"/runs/{rid}/slots/NOTAROLE/reroll").status_code == 422
    assert client.post("/runs", json={"seed": -1}).status_code == 422


def test_new_run_abandons_previous(client):
    a = client.post("/runs", json={"seed": 1}).json()["id"]
    client.post("/runs", json={"seed": 2})
    assert client.get(f"/runs/{a}").json()["status"] == "ABANDONED"


def test_list_runs(client):
    client.post("/runs", json={"seed": 1})
    client.post("/runs", json={"seed": 2})
    runs = client.get("/runs").json()
    assert len(runs) >= 2 and "created_at" in runs[0]
```

- [ ] **Step 2: Run test to verify it fails**

```
cd backend && python -m pytest tests/interfaces/test_manager_api.py -q
```
Expected: FAIL — 404 (rota não existe).

- [ ] **Step 3: Write the router**

Create `backend/interfaces/api/routers/manager.py`:

```python
"""Router do bounded context 'manager' — o loop de draft da run."""
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from interfaces.api.deps import get_session
from src.manager.application.run_service import (
    CardNotInPack,
    NoRerollsLeft,
    RunNotDrafting,
    RunNotFound,
    RunService,
    RunView,
    SlotAlreadyPicked,
)
from src.manager.infrastructure.sqlalchemy.card_pool_repo import SqlAlchemyCardPoolRepo
from src.manager.infrastructure.sqlalchemy.run_repo import SqlAlchemyRunRepo
from src.shared_kernel.value_objects import Role

router = APIRouter(prefix="/runs", tags=["manager"])


class StartRunIn(BaseModel):
    seed: int | None = Field(default=None, ge=0, lt=2**63)


class PickIn(BaseModel):
    player_season_id: int


class CardOut(BaseModel):
    player_season_id: int
    handle: str
    role: str
    overall: float
    cohort_size: int
    team_name: str
    season_year: int
    season_split: str
    region_code: str


class SlotOut(BaseModel):
    role: str
    picked: CardOut | None
    pack: list[CardOut] | None


class RunOut(BaseModel):
    id: int
    seed: int
    status: str
    rerolls_remaining: int
    slots: list[SlotOut]


class RunSummaryOut(BaseModel):
    id: int
    seed: int
    status: str
    created_at: datetime


def _service(session: Session) -> RunService:
    return RunService(SqlAlchemyRunRepo(session), SqlAlchemyCardPoolRepo(session))


def _card_out(c) -> CardOut | None:
    if c is None:
        return None
    return CardOut(
        player_season_id=c.player_season_id, handle=c.handle, role=c.role.value,
        overall=c.overall, cohort_size=c.cohort_size, team_name=c.team_name,
        season_year=c.season_year, season_split=c.season_split,
        region_code=c.region_code,
    )


def _run_out(v: RunView) -> RunOut:
    return RunOut(
        id=v.id, seed=v.seed, status=v.status, rerolls_remaining=v.rerolls_remaining,
        slots=[
            SlotOut(
                role=s.role.value,
                picked=_card_out(s.picked),
                pack=None if s.pack is None else [_card_out(c) for c in s.pack],
            )
            for s in v.slots
        ],
    )


@router.post("", response_model=RunOut)
def start_run(body: StartRunIn, session: Session = Depends(get_session)) -> RunOut:
    return _run_out(_service(session).start_run(body.seed))


@router.get("", response_model=list[RunSummaryOut])
def list_runs(session: Session = Depends(get_session)) -> list[RunSummaryOut]:
    return [
        RunSummaryOut(id=r.id, seed=r.seed, status=r.status, created_at=r.created_at)
        for r in _service(session).list_runs()
    ]


@router.get("/{run_id}", response_model=RunOut)
def get_run(run_id: int, session: Session = Depends(get_session)) -> RunOut:
    try:
        return _run_out(_service(session).get_run(run_id))
    except RunNotFound:
        raise HTTPException(status_code=404, detail="run não existe") from None


@router.post("/{run_id}/slots/{role}/pick", response_model=RunOut)
def pick(
    run_id: int, role: Role, body: PickIn, session: Session = Depends(get_session)
) -> RunOut:
    try:
        return _run_out(_service(session).pick(run_id, role, body.player_season_id))
    except RunNotFound:
        raise HTTPException(status_code=404, detail="run não existe") from None
    except (RunNotDrafting, SlotAlreadyPicked) as e:
        raise HTTPException(status_code=409, detail=str(e)) from None
    except CardNotInPack as e:
        raise HTTPException(status_code=422, detail=str(e)) from None


@router.post("/{run_id}/slots/{role}/reroll", response_model=RunOut)
def reroll(
    run_id: int, role: Role, session: Session = Depends(get_session)
) -> RunOut:
    try:
        return _run_out(_service(session).reroll(run_id, role))
    except RunNotFound:
        raise HTTPException(status_code=404, detail="run não existe") from None
    except (RunNotDrafting, SlotAlreadyPicked, NoRerollsLeft) as e:
        raise HTTPException(status_code=409, detail=str(e)) from None
```

**Nota:** `role: Role` como path param — FastAPI valida contra os valores do enum
`Role` (`TOP|JUNGLE|MID|ADC|SUPPORT`); valor inválido → 422 automático. Confirmar
que `Role` é `str, Enum` (é — `value_objects.py`).

- [ ] **Step 4: Register in main.py**

`backend/interfaces/api/main.py`:

```python
from interfaces.api.routers import competition, manager, rating, roster, simulation
...
app.include_router(manager.router)
```

- [ ] **Step 5: Run tests**

```
cd backend && python -m pytest tests/interfaces/test_manager_api.py -q
```
Expected: PASS (4).

```
cd backend && python -m pytest -q
```
Expected: full suite verde (~221 + 6 + N + 4 ≈ 240).

- [ ] **Step 6: Commit**

```bash
git add backend/interfaces/api/routers/manager.py backend/interfaces/api/main.py backend/tests/interfaces/test_manager_api.py
git commit -m "feat(api): router /runs — start, get, list, pick, reroll do draft"
```

---

### Task 6: Docs

**Files:**
- Modify: `docs/TECH_DEBT.md`
- Modify: `CLAUDE.md`
- Modify: `README.md`

- [ ] **Step 1: `docs/TECH_DEBT.md`**

- Bump `Última atualização:` → `2026-09-04 (após spec/plano de M2)`.
- Add under `## ⚪ Cosmético / higiene`:
  `- **TD-M2-1** — `DraftMachine.draft_pack` (`src/manager/domain/draft.py`) sorteia uniforme sobre o pool do role. Melhorar pra faixas de raridade por overall (comum <75 / raro 75-85 / lendário >85, com pesos) — dá progressão de "abrir pacote". **Origem:** sub-projeto M2, brainstorm.`
- **TD-13**: append a line to its body: `M2 adicionou `manager_run_slots` com PK composta `(run_id, role)` — coberta pela convenção `pk_`, sem `uq_` composto; TD-13 segue aberto pro primeiro `uq_` composto.`

- [ ] **Step 2: `CLAUDE.md`**

- `## Comandos`: nada novo de comando (o draft é via API). Mas na guidance de re-seed, o Modo Manager precisa de `recompute_card_overalls` — já está lá desde M1.
- `## Arquitetura`, seção "organizado por bounded context": trocar "Cinco contextos" / "Seis contextos" pelo número certo e adicionar:
  `- **`manager`** — o Modo Manager. `ManagerRun` + `ManagerRunSlot` (5 slots por run, um por role). `DraftMachine` (`domain/draft.py`, puro/seedado) gera os pacotes de 3 cartas deterministicamente de `(seed, role, reroll_count)` — nunca persistidos. `RunService` orquestra start/pick/reroll; `POST /runs` abandona a run `DRAFTING` ativa. Carta = `player_season` com overall (M1). Endpoints em `/runs`.`
- Contar os contextos: `roster`, `performance`, `rating`, `simulation`, `competition`, `manager` = 6. Ajustar o texto ("Cinco contextos em `src/`" → "Seis contextos").

- [ ] **Step 3: `README.md`**

- Schema line: `20 tabelas` → `22 tabelas`.

- [ ] **Step 4: Verify**

```
cd backend && python -m pytest -q
```
Expected: verde (docs-only).

- [ ] **Step 5: Commit**

```bash
git add docs/TECH_DEBT.md CLAUDE.md README.md
git commit -m "docs: M2 — contexto manager, TD-M2-1, schema 22 tabelas"
```

---

## Self-Review

**1. Spec coverage:**

| Spec § | Task |
|---|---|
| §2.1 contexto `manager` | Tasks 1-5 (estrutura) |
| §2.2 1 carta/player_season, pool = rated | Task 3 (`pool_for_role` INNER JOIN `player_season_overall`) |
| §2.3 pacote por role, ordem livre | Task 4 (`_view` sem `current_role`) |
| §2.4 3 re-rolls orçamento global | Task 1 (`rerolls_remaining`), Task 4 (`reroll`) |
| §2.5 pacote determinístico não persistido | Task 2 (`draft_pack`), Task 4 (`_view` regenera) |
| §2.6 dedup por role | Task 2 (`seen_players` acumulado por role) + `test_reroll_changes_pack_and_dedups_by_player` |
| §2.7 `POST /runs` abandona ativa | Task 4 (`start_run`) + `test_start_run_creates_and_abandons_previous` |
| §2.8 sorteio uniforme + TD-M2-1 | Task 2 + Task 6 |
| §3 schema 0007 | Task 1 |
| §4 DraftMachine | Task 2 |
| §5 Card payload | Task 3 |
| §6 ports + RunService | Tasks 3-4 |
| §7 endpoints | Task 5 |
| §8 TD-13 / TD-M2-1 | Task 6 |
| §9 Global Constraints | seção deste plano |
| §10 testes | cada task; ~20 total |
| §11 passos manuais | CLAUDE.md guidance (já cobre) |

Gap consciente: §3 fala de "5 linhas criadas junto com a run" — coberto por `RunRepo.create` (Task 3) via `slots=[ManagerRunSlot(role=r) for r in ROLES]` no construtor + cascade. Nenhum teste estrutural dedicado do model além de `test_migrations` + `test_create_makes_run_and_five_slots`.

**2. Placeholder scan:** `Create Date` zero-time na 0007 (padrão 0004-0006). `_slot` levanta `CardNotInPack(-1, role)` como "inalcançável" — feio; se o revisor reclamar, trocar por um `AssertionError` ou `KeyError`. Nenhum "TODO/TBD".

**3. Type consistency:**
- `PoolCard(player_season_id, player_id, overall)` — Task 2 define, Task 3 (`pool_for_role`) produz, Task 2 (`draft_pack`) consome. ✔
- `Card` (9 campos) — Task 3 define, Task 4 (`_view`) consome via `cards_by_ids`, Task 5 (`_card_out`) mapeia os 9. ✔
- `draft_pack(seed, role, reroll_count, pool) -> list[int]` — Task 2 define, Task 4 (`_pack_ids`) chama. ✔
- `RunRepo` 5 métodos — Task 3 define (`active_drafting`, `create`, `get`, `list_all`, `save`), Task 4 usa todos. ✔
- `CardPoolRepo` 2 métodos — Task 3 define, Task 4 usa `pool_for_role` + `cards_by_ids`. ✔
- `RunView`/`SlotView`/`RunSummary` — Task 4 define, Task 5 mapeia (`_run_out`). `SlotView.pack: list[Card] | None`, `picked: Card | None`. ✔
- `ROLES` — Task 3 define em `ports.py`, Task 3 (`run_repo`) e Task 4 (`_ordered_slots`) importam de `ports`. ✔
- migration `0007` / `down_revision '0006'` — cadeia 0001..0006 + 0007. ✔
- `ManagerRun.slots` relationship + `ManagerRunSlot.run` back_populates — Task 1 define os dois lados. ✔

Ajuste do self-review: `test_reroll_exhausts_budget` (Task 4) faz reroll em TOP, MID, ADC (3×) e espera o 4º (SUPPORT) levantar `NoRerollsLeft`. Confere: `rerolls_remaining` 3→2→1→0, 4º com 0 → erro. ✔ E `test_errors` (Task 5) manda `seed: -1` esperando 422 — `Field(ge=0)` do pydantic cobre. ✔
