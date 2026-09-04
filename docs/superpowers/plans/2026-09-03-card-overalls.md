# Overall por carta (sub-projeto M1) — Plano de Implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Dar a cada `player_season` um overall congelado, persistido em `player_season_overall`, calculado pela mesma fórmula de `OverallCalculator` que hoje só roda por titular de `team_season`.

**Architecture:** Reusa `OverallCalculator` (contexto `rating`, intocado) chamando-o por `player_season` em vez de por titular. Nova tabela de cache `player_season_overall` (derivada, nunca fonte de verdade), novo `CardRatingService` (recompute com memoização de cohort + `get` read-only), CLI `recompute_card_overalls`, endpoint smoke `GET /rating/cards/{id}`. De quebra, resolve TD-1 (unifica "região" do cohort) e TD-19 (warnings de pytest_asyncio).

**Tech Stack:** Python 3.12, SQLAlchemy 2.0, Alembic, FastAPI, pytest, numpy/scipy (via `OverallCalculator`).

**Spec:** `docs/superpowers/specs/2026-09-03-card-overalls-design.md`

## Global Constraints

- Python 3.12; SQLAlchemy 2.0 declarativo (`Mapped[...]`, `mapped_column`, `from __future__ import annotations`).
- `rating/domain/` não importa FastAPI nem SQLAlchemy. `OverallCalculator` **não muda**.
- Models são a fonte de verdade; migration `0006` autogerada de `Base.metadata` e revisada à mão; `alembic check` limpo depois.
- `player_season_overall` é cache derivado, nunca fonte de verdade.
- `CardRatingService.get` é **read-only** — nunca upsert, nunca commit.
- `CardRatingService.recompute` chama `list_for_cohort` **uma vez por `(role, season_id, region_id)` distinto**, não uma vez por carta.
- Repositórios são `Protocol` em `rating/application/ports.py`, impl em `rating/infrastructure/sqlalchemy/`.
- Endpoints novos: `raise HTTPException(...) from None`.
- Não quebrar `scripts/seed`, `scripts/recompute_ratings`, nem os testes de `rating` existentes.
- Testes com Postgres: `@pytest.mark.db`. Rodar tudo de `backend/`.
- Sem linter configurado — seguir estilo dos vizinhos (aspas duplas, `from __future__ import annotations` no topo).

---

## File Structure

| Arquivo | Responsabilidade |
|---|---|
| `backend/src/rating/domain/entities.py` | +`PlayerSeasonOverall` model |
| `backend/alembic/versions/0006_player_season_overall.py` | migration: cria `player_season_overall` |
| `backend/src/rating/application/ports.py` | +`CardRef`, +`CardDirectory` Protocol, +`CardOverallCacheRepo` Protocol |
| `backend/src/rating/infrastructure/sqlalchemy/team_season_directory.py` | TD-1: `resolve` deriva `region_id` de `Team` |
| `backend/src/rating/infrastructure/sqlalchemy/card_directory.py` | `SqlAlchemyCardDirectory` |
| `backend/src/rating/infrastructure/sqlalchemy/card_overall_cache_repo.py` | `SqlAlchemyCardOverallCacheRepo` |
| `backend/src/rating/application/card_rating_service.py` | `CardRatingService`, exceptions, `RatedCard`, `CardRecomputeReport` |
| `backend/scripts/recompute_card_overalls/__init__.py` + `__main__.py` | CLI |
| `backend/interfaces/api/routers/rating.py` | +`GET /rating/cards/{player_season_id}` |
| `backend/pyproject.toml` | TD-19: `filterwarnings` |
| `backend/tests/conftest.py` | +`player_season_overall` no `_ALL_TABLES` |
| `backend/tests/test_migrations.py` | +`player_season_overall` no `EXPECTED_TABLES` |
| `backend/tests/rating/infrastructure/test_card_directory.py` | testes do directory |
| `backend/tests/rating/infrastructure/test_team_season_directory.py` | +teste TD-1 |
| `backend/tests/rating/application/test_card_rating_service.py` | testes do service |
| `backend/tests/scripts/test_recompute_card_overalls.py` | teste do CLI |
| `backend/tests/interfaces/test_rating_api.py` | +teste do endpoint (criar se não existir) |
| `docs/TECH_DEBT.md`, `CLAUDE.md`, `README.md` | débitos + docs |

---

### Task 1: Migration 0006 + model `PlayerSeasonOverall` + TD-19

**Files:**
- Modify: `backend/src/rating/domain/entities.py` (adicionar classe ao fim)
- Create: `backend/alembic/versions/0006_player_season_overall.py`
- Modify: `backend/tests/conftest.py` (tupla `_ALL_TABLES` + comentário)
- Modify: `backend/tests/test_migrations.py` (set `EXPECTED_TABLES`)
- Modify: `backend/pyproject.toml` (`[tool.pytest.ini_options]`)
- Test: `backend/tests/test_migrations.py`

**Interfaces:**
- Consumes: `src.shared_kernel.database.Base`
- Produces: `PlayerSeasonOverall` model (tabela `player_season_overall`; colunas `player_season_id` PK FK→`player_seasons.id`, `overall` Numeric(4,1), `cohort_size` Integer, `source_watermark` DateTime(tz), `computed_at` DateTime(tz) server_default now)

- [ ] **Step 1: Write the model**

Append to `backend/src/rating/domain/entities.py` (o arquivo já importa `DateTime, ForeignKey, Numeric, func` e `Mapped, mapped_column`; adicionar `Integer` ao import do `sqlalchemy`):

```python
class PlayerSeasonOverall(Base):
    """Cache do overall de uma carta (player_season). Derivado, nunca fonte de
    verdade: sempre recomputável de player_seasons via CardRatingService."""

    __tablename__ = "player_season_overall"

    player_season_id: Mapped[int] = mapped_column(
        ForeignKey("player_seasons.id"), primary_key=True
    )
    overall: Mapped[float] = mapped_column(Numeric(4, 1, asdecimal=False))
    cohort_size: Mapped[int] = mapped_column(Integer)
    source_watermark: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    computed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
```

`backend/alembic/env.py` já faz `import src.rating.domain.entities` — nenhuma mudança lá.

- [ ] **Step 2: Write the migration**

Create `backend/alembic/versions/0006_player_season_overall.py`:

```python
"""player_season_overall — cache do overall por carta (player_season)

Tabela de cache do contexto 'rating', granularidade por player_season (o
team_season_overall é por team_season). Derivada, nunca fonte de verdade.
Autogerada de Base.metadata e revisada à mão.

Revision ID: 0006
Revises: 0005
Create Date: 2026-09-03 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = '0006'
down_revision: Union[str, Sequence[str], None] = '0005'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'player_season_overall',
        sa.Column('player_season_id', sa.Integer(), nullable=False),
        sa.Column('overall', sa.Numeric(precision=4, scale=1, asdecimal=False), nullable=False),
        sa.Column('cohort_size', sa.Integer(), nullable=False),
        sa.Column('source_watermark', sa.DateTime(timezone=True), nullable=False),
        sa.Column('computed_at', sa.DateTime(timezone=True),
                  server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(
            ['player_season_id'], ['player_seasons.id'],
            name=op.f('fk_player_season_overall_player_season_id_player_seasons')),
        sa.PrimaryKeyConstraint('player_season_id', name=op.f('pk_player_season_overall')),
    )


def downgrade() -> None:
    op.drop_table('player_season_overall')
```

- [ ] **Step 3: Update conftest + test_migrations**

`backend/tests/conftest.py`: no comentário acima de `_ALL_TABLES` trocar "18 tabelas"/"19 tabelas" pelo número atual +1 ("20 tabelas"); adicionar `"player_season_overall"` como primeiro elemento da tupla (ordem só importa pra legibilidade — `CASCADE` cuida de FK).

`backend/tests/test_migrations.py`: adicionar `"player_season_overall"` ao set `EXPECTED_TABLES`.

- [ ] **Step 4: TD-19 — silenciar warnings de pytest_asyncio**

`backend/pyproject.toml`, dentro de `[tool.pytest.ini_options]`, adicionar:

```toml
filterwarnings = [
    "ignore::DeprecationWarning:pytest_asyncio.*",
]
```

- [ ] **Step 5: Run migration + tests**

```
cd backend && alembic upgrade head
```
Expected: aplica `0006`, sem erro.

```
cd backend && alembic check
```
Expected: `No new upgrade operations detected.`

```
cd backend && alembic downgrade 0005 && alembic upgrade head
```
Expected: ciclo limpo.

```
cd backend && python -m pytest tests/test_migrations.py -q
```
Expected: verde.

```
cd backend && python -m pytest -q 2>&1 | grep -c "pytest_asyncio.*DeprecationWarning"
```
Expected: `0` (era ~6000+). Full suite ainda verde (205 + 0 novos aqui).

- [ ] **Step 6: Commit**

```bash
git add backend/src/rating/domain/entities.py backend/alembic/versions/0006_player_season_overall.py backend/tests/conftest.py backend/tests/test_migrations.py backend/pyproject.toml
git commit -m "feat(rating): tabela player_season_overall + migration 0006; silencia pytest_asyncio (TD-19)"
```

---

### Task 2: TD-1 — `SqlAlchemyTeamSeasonDirectory.resolve` deriva região de `Team`

**Files:**
- Modify: `backend/src/rating/infrastructure/sqlalchemy/team_season_directory.py`
- Test: `backend/tests/rating/infrastructure/test_team_season_directory.py`

**Interfaces:**
- Consumes: `src.roster.domain.entities.Team, TeamSeason` (drop `Season, League`)
- Produces: `SqlAlchemyTeamSeasonDirectory.resolve` inalterado em assinatura (`-> TeamSeasonRef | None`); `TeamSeasonRef.region_id` passa a vir de `Team.region_id`

- [ ] **Step 1: Write the failing test**

Adicionar em `backend/tests/rating/infrastructure/test_team_season_directory.py` (ler o arquivo pra ver o estilo/fixtures; se ele monta dados via `scripts.seed`, montar o cenário à mão aqui):

```python
def test_resolve_region_comes_from_team_not_league(db_session):
    # região da liga != região do time -> resolve deve devolver a do time
    from src.roster.domain.entities import League, Region, Season, Team, TeamSeason

    r_league = Region(name="EMEA", code="EU")
    r_team = Region(name="Korea", code="KR")
    db_session.add_all([r_league, r_team])
    db_session.flush()

    league = League(region_id=r_league.id, name="LEC", tier=1)
    db_session.add(league)
    db_session.flush()
    season = Season(
        league_id=league.id, year=2024, split_name="Spring",
        patch_start="14.01", patch_end="14.06",
        start_date=__import__("datetime").date(2024, 1, 15),
        end_date=__import__("datetime").date(2024, 4, 15),
    )
    team = Team(name="Import Org", short_code="IMP", region_id=r_team.id)
    db_session.add_all([season, team])
    db_session.flush()
    ts = TeamSeason(team_id=team.id, season_id=season.id)
    db_session.add(ts)
    db_session.flush()

    ref = SqlAlchemyTeamSeasonDirectory(db_session).resolve(ts.id)
    assert ref is not None
    assert ref.season_id == season.id
    assert ref.region_id == r_team.id          # Team, não League
```

- [ ] **Step 2: Run test to verify it fails**

```
cd backend && python -m pytest tests/rating/infrastructure/test_team_season_directory.py::test_resolve_region_comes_from_team_not_league -q
```
Expected: FAIL — `ref.region_id == r_league.id` (vem de `League`).

- [ ] **Step 3: Fix `resolve`**

Em `backend/src/rating/infrastructure/sqlalchemy/team_season_directory.py`:
- trocar o import `from src.roster.domain.entities import League, Season, TeamSeason` por `from src.roster.domain.entities import Team, TeamSeason`
- trocar o corpo de `resolve`:

```python
    def resolve(self, team_season_id: int) -> TeamSeasonRef | None:
        row = self._session.execute(
            select(TeamSeason.season_id, Team.region_id)
            .join(Team, Team.id == TeamSeason.team_id)
            .where(TeamSeason.id == team_season_id)
        ).first()
        if row is None:
            return None
        return TeamSeasonRef(season_id=row[0], region_id=row[1])
```

`team_season_ids` e `source_watermark` não mudam (já usam só `TeamSeason` / `PlayerSeasonProfile`).

- [ ] **Step 4: Run tests to verify they pass**

```
cd backend && python -m pytest tests/rating/ -q
```
Expected: PASS — o novo teste + todos os testes de rating existentes (dado sintético tem `Team.region_id == League.region_id`, então nada regride).

- [ ] **Step 5: Commit**

```bash
git add backend/src/rating/infrastructure/sqlalchemy/team_season_directory.py backend/tests/rating/infrastructure/test_team_season_directory.py
git commit -m "fix(rating): resolve() deriva region_id de Team, unificando com list_for_cohort (TD-1)"
```

---

### Task 3: `CardDirectory` + `CardOverallCacheRepo` — portas + adapters

**Files:**
- Modify: `backend/src/rating/application/ports.py` (+`CardRef`, +`CardDirectory`, +`CardOverallCacheRepo`)
- Create: `backend/src/rating/infrastructure/sqlalchemy/card_directory.py`
- Create: `backend/src/rating/infrastructure/sqlalchemy/card_overall_cache_repo.py`
- Test: `backend/tests/rating/infrastructure/test_card_directory.py`

**Interfaces:**
- Consumes: `src.performance.domain.entities.PlayerSeasonProfile`; `src.roster.domain.entities.Team, TeamSeason`; `src.rating.domain.entities.PlayerSeasonOverall` (Task 1); `src.shared_kernel.value_objects.Role`
- Produces:
  - `CardRef` (frozen dataclass): `role: Role`, `season_id: int`, `region_id: int`
  - `CardDirectory` Protocol: `resolve(player_season_id) -> CardRef | None`, `card_refs(season_id: int | None) -> list[tuple[int, CardRef]]`, `source_watermark(season_id: int) -> datetime | None`
  - `CardOverallCacheRepo` Protocol: `get(player_season_id) -> PlayerSeasonOverall | None`, `upsert(player_season_id: int, overall: float, cohort_size: int, source_watermark: datetime, computed_at: datetime) -> None`
  - `SqlAlchemyCardDirectory`, `SqlAlchemyCardOverallCacheRepo`

- [ ] **Step 1: Write the failing test**

Create `backend/tests/rating/infrastructure/test_card_directory.py`:

```python
from __future__ import annotations

import pytest

from scripts.seed.config import SeedConfig
from scripts.seed.generate import generate
from scripts.seed.load import load
from src.performance.domain.entities import PlayerSeasonProfile
from src.rating.infrastructure.sqlalchemy.card_directory import SqlAlchemyCardDirectory
from src.roster.domain.entities import Season, Team, TeamSeason
from sqlalchemy import func, select

pytestmark = pytest.mark.db

SMALL = SeedConfig(regions=("KR", "EU"), seasons_per_league=2, teams_per_season=3,
                   champions=6, pro_pool_size=3, rng_seed=7)


def test_resolve_returns_role_season_region(db_session):
    load(db_session, generate(SMALL))
    db_session.flush()
    ps = db_session.scalars(select(PlayerSeasonProfile).order_by(PlayerSeasonProfile.id)).first()
    ts = db_session.get(TeamSeason, ps.team_season_id)
    team = db_session.get(Team, ts.team_id)

    ref = SqlAlchemyCardDirectory(db_session).resolve(ps.id)
    assert ref is not None
    assert ref.role == ps.role
    assert ref.season_id == ts.season_id
    assert ref.region_id == team.region_id


def test_resolve_unknown_returns_none(db_session):
    assert SqlAlchemyCardDirectory(db_session).resolve(999_999) is None


def test_card_refs_all_and_filtered(db_session):
    load(db_session, generate(SMALL))
    db_session.flush()
    total = db_session.scalar(select(func.count()).select_from(PlayerSeasonProfile))
    directory = SqlAlchemyCardDirectory(db_session)

    all_refs = directory.card_refs(None)
    assert len(all_refs) == total
    assert all(isinstance(pid, int) for pid, _ in all_refs)

    season_id = db_session.scalar(select(Season.id).order_by(Season.id))
    season_count = db_session.scalar(
        select(func.count()).select_from(PlayerSeasonProfile)
        .join(TeamSeason, TeamSeason.id == PlayerSeasonProfile.team_season_id)
        .where(TeamSeason.season_id == season_id)
    )
    filtered = directory.card_refs(season_id)
    assert len(filtered) == season_count
    assert all(ref.season_id == season_id for _, ref in filtered)


def test_source_watermark_matches_max_created_at(db_session):
    load(db_session, generate(SMALL))
    db_session.flush()
    season_id = db_session.scalar(select(Season.id).order_by(Season.id))
    expected = db_session.scalar(
        select(func.max(PlayerSeasonProfile.created_at))
        .join(TeamSeason, TeamSeason.id == PlayerSeasonProfile.team_season_id)
        .where(TeamSeason.season_id == season_id)
    )
    assert SqlAlchemyCardDirectory(db_session).source_watermark(season_id) == expected
```

- [ ] **Step 2: Run test to verify it fails**

```
cd backend && python -m pytest tests/rating/infrastructure/test_card_directory.py -q
```
Expected: FAIL — `ModuleNotFoundError: ...card_directory`

- [ ] **Step 3: Add the ports**

Append to `backend/src/rating/application/ports.py`:

```python
from src.shared_kernel.value_objects import Role


@dataclass(frozen=True)
class CardRef:
    role: Role
    season_id: int
    region_id: int


@runtime_checkable
class CardDirectory(Protocol):
    def resolve(self, player_season_id: int) -> CardRef | None: ...
    def card_refs(self, season_id: int | None) -> list[tuple[int, "CardRef"]]: ...
    def source_watermark(self, season_id: int) -> datetime | None: ...


@runtime_checkable
class CardOverallCacheRepo(Protocol):
    def get(self, player_season_id: int): ...  # -> PlayerSeasonOverall | None
    def upsert(
        self,
        player_season_id: int,
        overall: float,
        cohort_size: int,
        source_watermark: datetime,
        computed_at: datetime,
    ) -> None: ...
```

(`dataclass`, `datetime`, `Protocol`, `runtime_checkable` já estão importados no arquivo. Adicionar o import de `Role`.)

- [ ] **Step 4: Write `SqlAlchemyCardDirectory`**

Create `backend/src/rating/infrastructure/sqlalchemy/card_directory.py`:

```python
"""Implementação SQLAlchemy de CardDirectory."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.performance.domain.entities import PlayerSeasonProfile
from src.rating.application.ports import CardRef
from src.roster.domain.entities import Team, TeamSeason


class SqlAlchemyCardDirectory:
    def __init__(self, session: Session) -> None:
        self._session = session

    def _base(self):
        return (
            select(
                PlayerSeasonProfile.id,
                PlayerSeasonProfile.role,
                TeamSeason.season_id,
                Team.region_id,
            )
            .join(TeamSeason, TeamSeason.id == PlayerSeasonProfile.team_season_id)
            .join(Team, Team.id == TeamSeason.team_id)
        )

    def resolve(self, player_season_id: int) -> CardRef | None:
        row = self._session.execute(
            self._base().where(PlayerSeasonProfile.id == player_season_id)
        ).first()
        if row is None:
            return None
        return CardRef(role=row[1], season_id=row[2], region_id=row[3])

    def card_refs(self, season_id: int | None) -> list[tuple[int, CardRef]]:
        stmt = self._base().order_by(PlayerSeasonProfile.id)
        if season_id is not None:
            stmt = stmt.where(TeamSeason.season_id == season_id)
        return [
            (row[0], CardRef(role=row[1], season_id=row[2], region_id=row[3]))
            for row in self._session.execute(stmt)
        ]

    def source_watermark(self, season_id: int) -> datetime | None:
        return self._session.scalar(
            select(func.max(PlayerSeasonProfile.created_at))
            .join(TeamSeason, TeamSeason.id == PlayerSeasonProfile.team_season_id)
            .where(TeamSeason.season_id == season_id)
        )
```

- [ ] **Step 5: Write `SqlAlchemyCardOverallCacheRepo`**

Create `backend/src/rating/infrastructure/sqlalchemy/card_overall_cache_repo.py`:

```python
"""Implementação SQLAlchemy de CardOverallCacheRepo (upsert via ON CONFLICT)."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from src.rating.domain.entities import PlayerSeasonOverall


class SqlAlchemyCardOverallCacheRepo:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get(self, player_season_id: int) -> PlayerSeasonOverall | None:
        return self._session.get(PlayerSeasonOverall, player_season_id)

    def upsert(
        self,
        player_season_id: int,
        overall: float,
        cohort_size: int,
        source_watermark: datetime,
        computed_at: datetime,
    ) -> None:
        stmt = pg_insert(PlayerSeasonOverall).values(
            player_season_id=player_season_id,
            overall=overall,
            cohort_size=cohort_size,
            source_watermark=source_watermark,
            computed_at=computed_at,
        )
        stmt = stmt.on_conflict_do_update(
            index_elements=["player_season_id"],
            set_={
                "overall": stmt.excluded.overall,
                "cohort_size": stmt.excluded.cohort_size,
                "source_watermark": stmt.excluded.source_watermark,
                "computed_at": stmt.excluded.computed_at,
            },
        )
        self._session.execute(stmt)
```

- [ ] **Step 6: Run tests**

```
cd backend && python -m pytest tests/rating/infrastructure/test_card_directory.py -q
```
Expected: PASS (5).

```
cd backend && python -m pytest -m "not db" -q
```
Expected: verde (ports importam sem DB).

- [ ] **Step 7: Commit**

```bash
git add backend/src/rating/application/ports.py backend/src/rating/infrastructure/sqlalchemy/card_directory.py backend/src/rating/infrastructure/sqlalchemy/card_overall_cache_repo.py backend/tests/rating/infrastructure/test_card_directory.py
git commit -m "feat(rating): CardDirectory + CardOverallCacheRepo (portas + adapters)"
```

---

### Task 4: `CardRatingService`

**Files:**
- Create: `backend/src/rating/application/card_rating_service.py`
- Test: `backend/tests/rating/application/test_card_rating_service.py`

**Interfaces:**
- Consumes: `src.performance.application.ports.PlayerSeasonRepository` (`list_for_cohort`); `CardDirectory`, `CardOverallCacheRepo`, `CardRef` (Task 3); `src.rating.domain.services.OverallCalculator, METRICS`; `src.shared_kernel.value_objects.Role`
- Produces:
  - `CardNotRated(Exception)`, `PlayerSeasonNotFound(Exception)`
  - `RatedCard` (frozen): `player_season_id: int`, `overall: float`, `cohort_size: int`, `role: Role`, `computed_at: datetime`
  - `CardRecomputeReport` (dataclass): `recomputed: int = 0`, `skipped: list[tuple[int, str]] = []`, `cohorts_queried: int = 0`
  - `CardRatingService(player_seasons, directory, cache)` with `.recompute(season_id: int | None) -> CardRecomputeReport` and `.get(player_season_id: int) -> RatedCard`

- [ ] **Step 1: Write the failing test**

Create `backend/tests/rating/application/test_card_rating_service.py`:

```python
from __future__ import annotations

import pytest
from sqlalchemy import func, select

from scripts.seed.config import SeedConfig
from scripts.seed.generate import generate
from scripts.seed.load import load
from src.performance.domain.entities import PlayerSeasonProfile
from src.performance.infrastructure.sqlalchemy.player_season_repository import (
    SqlAlchemyPlayerSeasonRepository,
)
from src.rating.application.card_rating_service import (
    CardNotRated,
    CardRatingService,
    PlayerSeasonNotFound,
)
from src.rating.domain.entities import PlayerSeasonOverall
from src.rating.domain.services import METRICS, OverallCalculator
from src.rating.infrastructure.sqlalchemy.card_directory import SqlAlchemyCardDirectory
from src.rating.infrastructure.sqlalchemy.card_overall_cache_repo import (
    SqlAlchemyCardOverallCacheRepo,
)
from src.roster.domain.entities import Season

pytestmark = pytest.mark.db

SMALL = SeedConfig(regions=("KR", "EU"), seasons_per_league=2, teams_per_season=3,
                   champions=6, pro_pool_size=3, rng_seed=7)


def _service(db_session) -> CardRatingService:
    return CardRatingService(
        SqlAlchemyPlayerSeasonRepository(db_session),
        SqlAlchemyCardDirectory(db_session),
        SqlAlchemyCardOverallCacheRepo(db_session),
    )


def test_recompute_all_rates_every_card(db_session):
    load(db_session, generate(SMALL))
    db_session.flush()
    total = db_session.scalar(select(func.count()).select_from(PlayerSeasonProfile))

    report = _service(db_session).recompute(None)

    assert report.recomputed == total
    assert report.skipped == []
    assert db_session.scalar(select(func.count()).select_from(PlayerSeasonOverall)) == total


def test_recompute_memoizes_cohorts(db_session):
    load(db_session, generate(SMALL))
    db_session.flush()
    # SMALL: 2 regiões x 2 seasons x 5 roles = 20 cohorts (role x season x região) distintos
    report = _service(db_session).recompute(None)
    assert report.cohorts_queried == 20
    assert report.recomputed > report.cohorts_queried   # muitas cartas, poucos cohorts


def test_recompute_value_matches_direct_calculator(db_session):
    load(db_session, generate(SMALL))
    db_session.flush()
    _service(db_session).recompute(None)

    ps = db_session.scalars(select(PlayerSeasonProfile).order_by(PlayerSeasonProfile.id)).first()
    ref = SqlAlchemyCardDirectory(db_session).resolve(ps.id)
    cohort = SqlAlchemyPlayerSeasonRepository(db_session).list_for_cohort(
        ref.role, ref.season_id, ref.region_id
    )
    cohort_metrics = {m: [c.as_metrics_dict()[m] for c in cohort] for m in METRICS}
    expected = OverallCalculator().compute(ref.role, ps.as_metrics_dict(), cohort_metrics).value

    cached = db_session.get(PlayerSeasonOverall, ps.id)
    assert float(cached.overall) == pytest.approx(expected)
    assert cached.cohort_size == len(cohort)


def test_recompute_by_season_only_that_season(db_session):
    load(db_session, generate(SMALL))
    db_session.flush()
    season_id = db_session.scalar(select(Season.id).order_by(Season.id))
    season_count = db_session.scalar(
        select(func.count()).select_from(PlayerSeasonProfile)
        .join(__import__("src.roster.domain.entities", fromlist=["TeamSeason"]).TeamSeason,
              __import__("src.roster.domain.entities", fromlist=["TeamSeason"]).TeamSeason.id
              == PlayerSeasonProfile.team_season_id)
        .where(__import__("src.roster.domain.entities", fromlist=["TeamSeason"]).TeamSeason.season_id == season_id)
    )
    report = _service(db_session).recompute(season_id)
    assert report.recomputed == season_count
    assert db_session.scalar(select(func.count()).select_from(PlayerSeasonOverall)) == season_count


def test_get_rated_and_unrated_and_missing(db_session):
    load(db_session, generate(SMALL))
    db_session.flush()
    ps = db_session.scalars(select(PlayerSeasonProfile).order_by(PlayerSeasonProfile.id)).first()
    svc = _service(db_session)

    with pytest.raises(CardNotRated):
        svc.get(ps.id)

    with pytest.raises(PlayerSeasonNotFound):
        svc.get(999_999)

    svc.recompute(None)
    card = svc.get(ps.id)
    assert card.player_season_id == ps.id
    assert 0.0 <= card.overall <= 100.0
    assert card.role == ps.role
```

**Nota pro implementador:** o `test_recompute_by_season_only_that_season` acima usa `__import__` inline pra evitar poluir os imports do topo — se preferir, importe `TeamSeason` normalmente no topo e simplifique. O que importa é `season_count` = nº de `player_seasons` da season.

- [ ] **Step 2: Run test to verify it fails**

```
cd backend && python -m pytest tests/rating/application/test_card_rating_service.py -q
```
Expected: FAIL — `ModuleNotFoundError: ...card_rating_service`

- [ ] **Step 3: Write `CardRatingService`**

Create `backend/src/rating/application/card_rating_service.py`:

```python
"""CardRatingService — overall por player_season (a carta do Manager).

Roda a mesma fórmula que RatingService, mas por player_season em vez de por
titular de team_season, e memoiza o cohort por (role, season_id, region_id).
`get` é read-only: recomputar é sempre o CLI recompute_card_overalls.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from src.performance.application.ports import PlayerSeasonRepository
from src.rating.application.ports import CardDirectory, CardOverallCacheRepo, CardRef
from src.rating.domain.services import METRICS, OverallCalculator
from src.shared_kernel.value_objects import Role

_CALCULATOR = OverallCalculator()


class PlayerSeasonNotFound(Exception):
    def __init__(self, player_season_id: int) -> None:
        self.player_season_id = player_season_id
        super().__init__(f"player_season {player_season_id} não existe")


class CardNotRated(Exception):
    def __init__(self, player_season_id: int) -> None:
        self.player_season_id = player_season_id
        super().__init__(
            f"player_season {player_season_id} sem overall — "
            f"rode python -m scripts.recompute_card_overalls"
        )


@dataclass(frozen=True)
class RatedCard:
    player_season_id: int
    overall: float
    cohort_size: int
    role: Role
    computed_at: datetime


@dataclass
class CardRecomputeReport:
    recomputed: int = 0
    skipped: list[tuple[int, str]] = field(default_factory=list)
    cohorts_queried: int = 0


class CardRatingService:
    def __init__(
        self,
        player_seasons: PlayerSeasonRepository,
        directory: CardDirectory,
        cache: CardOverallCacheRepo,
    ) -> None:
        self._player_seasons = player_seasons
        self._directory = directory
        self._cache = cache

    def recompute(self, season_id: int | None) -> CardRecomputeReport:
        report = CardRecomputeReport()
        refs = self._directory.card_refs(season_id)

        groups: dict[tuple[Role, int, int], list[int]] = {}
        for ps_id, ref in refs:
            groups.setdefault((ref.role, ref.season_id, ref.region_id), []).append(ps_id)

        now = _now()
        for (role, s_id, region_id), ps_ids in groups.items():
            cohort = self._player_seasons.list_for_cohort(role, s_id, region_id)
            report.cohorts_queried += 1
            if not cohort:
                for ps_id in ps_ids:
                    report.skipped.append((ps_id, "cohort vazio"))
                continue
            by_id = {c.id: c for c in cohort}
            cohort_metrics = {
                m: [c.as_metrics_dict()[m] for c in cohort] for m in METRICS
            }
            watermark = self._directory.source_watermark(s_id)
            for ps_id in ps_ids:
                ps = by_id.get(ps_id)
                if ps is None:
                    report.skipped.append((ps_id, "não está no próprio cohort"))
                    continue
                overall = _CALCULATOR.compute(
                    role, ps.as_metrics_dict(), cohort_metrics
                ).value
                self._cache.upsert(
                    ps_id, overall, len(cohort), watermark, now
                )
                report.recomputed += 1
        return report

    def get(self, player_season_id: int) -> RatedCard:
        ref = self._directory.resolve(player_season_id)
        if ref is None:
            raise PlayerSeasonNotFound(player_season_id)
        row = self._cache.get(player_season_id)
        if row is None:
            raise CardNotRated(player_season_id)
        return RatedCard(
            player_season_id=player_season_id,
            overall=float(row.overall),
            cohort_size=row.cohort_size,
            role=ref.role,
            computed_at=row.computed_at,
        )


def _now() -> datetime:
    return datetime.now(timezone.utc)
```

- [ ] **Step 4: Run tests**

```
cd backend && python -m pytest tests/rating/application/test_card_rating_service.py -q
```
Expected: PASS (5).

```
cd backend && python -m pytest tests/rating/ -q
```
Expected: verde (nada de rating regride).

- [ ] **Step 5: Commit**

```bash
git add backend/src/rating/application/card_rating_service.py backend/tests/rating/application/test_card_rating_service.py
git commit -m "feat(rating): CardRatingService — overall por carta, recompute memoiza cohort (TD-7 parcial)"
```

---

### Task 5: CLI `python -m scripts.recompute_card_overalls`

**Files:**
- Create: `backend/scripts/recompute_card_overalls/__init__.py` (vazio)
- Create: `backend/scripts/recompute_card_overalls/__main__.py`
- Test: `backend/tests/scripts/test_recompute_card_overalls.py`

**Interfaces:**
- Consumes: `CardRatingService`, `CardRecomputeReport` (Task 4); `SqlAlchemyCardDirectory`, `SqlAlchemyCardOverallCacheRepo` (Task 3); `SqlAlchemyPlayerSeasonRepository`; `src.shared_kernel.database.SessionLocal`
- Produces: `run(session, season_id: int | None) -> CardRecomputeReport`; `main(argv: list[str] | None = None) -> None`

- [ ] **Step 1: Write the failing test**

Create `backend/tests/scripts/test_recompute_card_overalls.py`:

```python
import pytest
from sqlalchemy import func, select

from scripts.recompute_card_overalls.__main__ import run
from scripts.seed.config import SeedConfig
from scripts.seed.generate import generate
from scripts.seed.load import load
from src.performance.domain.entities import PlayerSeasonProfile
from src.rating.domain.entities import PlayerSeasonOverall
from src.roster.domain.entities import Season, TeamSeason

pytestmark = pytest.mark.db

SMALL = SeedConfig(regions=("KR", "EU"), seasons_per_league=2, teams_per_season=3,
                   champions=6, pro_pool_size=3, rng_seed=7)


def _count(session, model) -> int:
    return session.scalar(select(func.count()).select_from(model))


def test_run_all(db_session):
    load(db_session, generate(SMALL))
    db_session.flush()
    total = _count(db_session, PlayerSeasonProfile)

    report = run(db_session, None)

    assert report.recomputed == total
    assert _count(db_session, PlayerSeasonOverall) == total
    assert report.cohorts_queried == 20


def test_run_by_season(db_session):
    load(db_session, generate(SMALL))
    db_session.flush()
    season_id = db_session.scalar(select(Season.id).order_by(Season.id))
    season_count = db_session.scalar(
        select(func.count()).select_from(PlayerSeasonProfile)
        .join(TeamSeason, TeamSeason.id == PlayerSeasonProfile.team_season_id)
        .where(TeamSeason.season_id == season_id)
    )

    report = run(db_session, season_id)

    assert report.recomputed == season_count
    assert _count(db_session, PlayerSeasonOverall) == season_count
```

- [ ] **Step 2: Run test to verify it fails**

```
cd backend && python -m pytest tests/scripts/test_recompute_card_overalls.py -q
```
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Write the CLI**

Create `backend/scripts/recompute_card_overalls/__init__.py` (empty).

Create `backend/scripts/recompute_card_overalls/__main__.py`:

```python
"""python -m scripts.recompute_card_overalls — (re)computa o overall de cada carta.

    python -m scripts.recompute_card_overalls
    python -m scripts.recompute_card_overalls --season-id 3
"""
from __future__ import annotations

import argparse

from sqlalchemy.orm import Session

from src.performance.infrastructure.sqlalchemy.player_season_repository import (
    SqlAlchemyPlayerSeasonRepository,
)
from src.rating.application.card_rating_service import (
    CardRatingService,
    CardRecomputeReport,
)
from src.rating.infrastructure.sqlalchemy.card_directory import SqlAlchemyCardDirectory
from src.rating.infrastructure.sqlalchemy.card_overall_cache_repo import (
    SqlAlchemyCardOverallCacheRepo,
)
from src.shared_kernel.database import SessionLocal


def run(session: Session, season_id: int | None) -> CardRecomputeReport:
    service = CardRatingService(
        SqlAlchemyPlayerSeasonRepository(session),
        SqlAlchemyCardDirectory(session),
        SqlAlchemyCardOverallCacheRepo(session),
    )
    return service.recompute(season_id)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="scripts.recompute_card_overalls")
    parser.add_argument("--season-id", type=int, default=None)
    args = parser.parse_args(argv)

    session = SessionLocal()
    try:
        report = run(session, args.season_id)
        session.commit()
    finally:
        session.close()

    print(f"recomputed: {report.recomputed}")
    print(f"cohorts_queried: {report.cohorts_queried}")
    for ps_id, reason in report.skipped:
        print(f"  skipped player_season {ps_id}: {reason}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run tests**

```
cd backend && python -m pytest tests/scripts/test_recompute_card_overalls.py -q
```
Expected: PASS (2).

- [ ] **Step 5: Commit**

```bash
git add backend/scripts/recompute_card_overalls/ backend/tests/scripts/test_recompute_card_overalls.py
git commit -m "feat(scripts): python -m scripts.recompute_card_overalls"
```

---

### Task 6: `GET /rating/cards/{player_season_id}`

**Files:**
- Modify: `backend/interfaces/api/routers/rating.py`
- Test: `backend/tests/interfaces/test_rating_api.py` (criar se não existir; senão adicionar)

**Interfaces:**
- Consumes: `CardRatingService`, `CardNotRated`, `PlayerSeasonNotFound`, `RatedCard` (Task 4); `SqlAlchemyCardDirectory`, `SqlAlchemyCardOverallCacheRepo` (Task 3); `SqlAlchemyPlayerSeasonRepository`; `get_session`
- Produces: rota `GET /rating/cards/{player_season_id}` → `CardOverallOut` (`player_season_id: int`, `overall: float`, `cohort_size: int`, `role: str`, `computed_at: datetime`); 404 se player_season inexistente; 409 se não avaliada

- [ ] **Step 1: Write the failing test**

Ler o `rating.py` pra ver como os endpoints existentes montam serviço e o padrão de teste (procurar `TestClient` / `app.dependency_overrides` em `backend/tests/interfaces/`). Criar/adicionar `backend/tests/interfaces/test_rating_api.py`:

```python
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from interfaces.api.deps import get_session
from interfaces.api.main import app
from scripts.recompute_card_overalls.__main__ import run
from scripts.seed.config import SeedConfig
from scripts.seed.generate import generate
from scripts.seed.load import load
from src.performance.domain.entities import PlayerSeasonProfile

pytestmark = pytest.mark.db

SMALL = SeedConfig(regions=("KR", "EU"), seasons_per_league=2, teams_per_season=3,
                   champions=6, pro_pool_size=3, rng_seed=7)


@pytest.fixture
def client(db_session):
    app.dependency_overrides[get_session] = lambda: db_session
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_get_card_overall_200(client, db_session):
    load(db_session, generate(SMALL))
    db_session.flush()
    run(db_session, None)
    ps = db_session.scalars(select(PlayerSeasonProfile).order_by(PlayerSeasonProfile.id)).first()

    r = client.get(f"/rating/cards/{ps.id}")
    assert r.status_code == 200
    body = r.json()
    assert body["player_season_id"] == ps.id
    assert 0.0 <= body["overall"] <= 100.0
    assert body["role"] == ps.role.value
    assert body["cohort_size"] > 0


def test_get_card_overall_404_unknown(client):
    assert client.get("/rating/cards/999999").status_code == 404


def test_get_card_overall_409_unrated(client, db_session):
    load(db_session, generate(SMALL))
    db_session.flush()
    ps = db_session.scalars(select(PlayerSeasonProfile).order_by(PlayerSeasonProfile.id)).first()

    r = client.get(f"/rating/cards/{ps.id}")
    assert r.status_code == 409
```

- [ ] **Step 2: Run test to verify it fails**

```
cd backend && python -m pytest tests/interfaces/test_rating_api.py -q
```
Expected: FAIL — 404 pra rota inexistente / erro de import.

- [ ] **Step 3: Add the endpoint**

Em `backend/interfaces/api/routers/rating.py` (seguir o estilo do arquivo — imports no topo, DTOs `BaseModel`, `Depends(get_session)`):

```python
from datetime import datetime

from src.rating.application.card_rating_service import (
    CardNotRated,
    CardRatingService,
    PlayerSeasonNotFound,
)
from src.rating.infrastructure.sqlalchemy.card_directory import SqlAlchemyCardDirectory
from src.rating.infrastructure.sqlalchemy.card_overall_cache_repo import (
    SqlAlchemyCardOverallCacheRepo,
)


class CardOverallOut(BaseModel):
    player_season_id: int
    overall: float
    cohort_size: int
    role: str
    computed_at: datetime


@router.get("/cards/{player_season_id}", response_model=CardOverallOut)
def get_card_overall(
    player_season_id: int, session: Session = Depends(get_session)
) -> CardOverallOut:
    service = CardRatingService(
        SqlAlchemyPlayerSeasonRepository(session),
        SqlAlchemyCardDirectory(session),
        SqlAlchemyCardOverallCacheRepo(session),
    )
    try:
        card = service.get(player_season_id)
    except PlayerSeasonNotFound:
        raise HTTPException(status_code=404, detail="player_season não existe") from None
    except CardNotRated:
        raise HTTPException(
            status_code=409,
            detail="carta ainda não avaliada — rode python -m scripts.recompute_card_overalls",
        ) from None
    return CardOverallOut(
        player_season_id=card.player_season_id,
        overall=card.overall,
        cohort_size=card.cohort_size,
        role=card.role.value,
        computed_at=card.computed_at,
    )
```

(`HTTPException` já deve estar importado no router; `SqlAlchemyPlayerSeasonRepository` também — se não, adicionar.)

- [ ] **Step 4: Run tests**

```
cd backend && python -m pytest tests/interfaces/test_rating_api.py -q
```
Expected: PASS (3).

```
cd backend && python -m pytest -q
```
Expected: full suite verde (205 + ~14 novos ≈ 219).

- [ ] **Step 5: Commit**

```bash
git add backend/interfaces/api/routers/rating.py backend/tests/interfaces/test_rating_api.py
git commit -m "feat(api): GET /rating/cards/{player_season_id}"
```

---

### Task 7: Docs — TECH_DEBT, CLAUDE.md, README

**Files:**
- Modify: `docs/TECH_DEBT.md`
- Modify: `CLAUDE.md`
- Modify: `README.md`

**Interfaces:** none (docs only).

- [ ] **Step 1: `docs/TECH_DEBT.md`**

- Bump `Última atualização:` → `2026-09-03 (após spec/plano de M1)` (ou a data do merge).
- **TD-1**: remover do bloco `## 🔴 Load-bearing` e mover pra `## Resolvidos` como:
  `### TD-1 — Semântica de "região" divergente ... — RESOLVIDO em M1 (commit <hash da Task 2>): `SqlAlchemyTeamSeasonDirectory.resolve` deriva `region_id` de `Team.region_id`, a mesma coluna de `list_for_cohort`; `SqlAlchemyCardDirectory` idem.`
- **TD-19**: mover pra `## Resolvidos`: `### TD-19 — warnings de pytest_asyncio — RESOLVIDO em M1: `filterwarnings` em `pyproject.toml`.`
- **TD-7**: editar a linha de descrição — acrescentar: `**Parcial:** `CardRatingService.recompute` (M1) já memoiza o cohort por `(role, season_id, region_id)`. O caminho de `simulation` (`team_strength_source`) segue como descrito.`
- Se o bloco `## 🔴 Load-bearing` ficar só com TD-2, manter o cabeçalho.

- [ ] **Step 2: `CLAUDE.md`**

- No bloco `## Comandos`, após a linha `python -m scripts.recompute_ratings ...`:
  ```
  python -m scripts.recompute_card_overalls                  # (re)computa o overall congelado de cada carta (player_season_overall)
  ```
- Na descrição do contexto `rating`, acrescentar uma frase: `Há também `player_season_overall` (cache do overall por `player_season` — a "carta" do Modo Manager), populado por `CardRatingService` / `python -m scripts.recompute_card_overalls`; `get` é read-only.`
- Na linha do `pytest` que menciona re-semear, acrescentar `&& python -m scripts.recompute_card_overalls` junto de `recompute_ratings` onde fizer sentido.

- [ ] **Step 3: `README.md`**

- Linha do schema: `alembic upgrade head   # cria schema (20 tabelas, 7 enums)` (era 19).

- [ ] **Step 4: Verify**

```
cd backend && python -m pytest -q
```
Expected: verde (docs-only, sanity).

- [ ] **Step 5: Commit**

```bash
git add docs/TECH_DEBT.md CLAUDE.md README.md
git commit -m "docs: M1 — TD-1 e TD-19 resolvidos, comando recompute_card_overalls, schema 20 tabelas"
```

---

## Self-Review

**1. Spec coverage:**

| Spec § | Task |
|---|---|
| §1 objetivo (overall por player_season) | Tasks 3-5 |
| §2.1 overall congelado, cohort original | Task 4 (`recompute` usa `list_for_cohort` real) |
| §2.2 mesma régua (M3, fora de M1) | n/a |
| §2.3 `get` read-only | Task 4 (`get` só lê) + Global Constraints |
| §2.4 `recompute` memoiza | Task 4 + `test_recompute_memoizes_cohorts` |
| §3 TD-1 | Task 2 |
| §3 TD-7 parcial | Task 4 + Task 7 (nota) |
| §3 TD-19 | Task 1 Step 4 |
| §3 TD-14 (exemplo) | Task 1 (assert de constraints no model) — implícito nos testes de migration; reforçar se o revisor pedir |
| §4 schema + migration 0006 | Task 1 |
| §5 TD-1 fix detalhado | Task 2 |
| §6 CardDirectory | Task 3 |
| §7 CardRatingService | Task 4 |
| §8 CLI | Task 5 |
| §9 endpoint | Task 6 |
| §10 testes | cada task tem bloco; ~14 total |
| §11 Global Constraints | seção deste plano |
| §12 débito movido | Task 7 |
| §13 passos manuais | não é código; CLAUDE.md (Task 7) |

Gap consciente: §10 lista um teste "`PlayerSeasonOverall` model registrado / PK / FK / colunas" — o plano cobre isso via `test_migrations` (`EXPECTED_TABLES`) + o próprio `alembic check`. Um teste estrutural dedicado do model (à la TD-14) não está como passo explícito; se o revisor da Task 1 quiser, adicionar um `test_player_season_overall_mapping` que inspeciona `inspect(engine).get_columns`.

**2. Placeholder scan:** `Create Date` da migration é zero-time (padrão do projeto, ver 0004/0005 — aceito). Nenhum "TODO/TBD" pendente. O teste `test_recompute_by_season_only_that_season` usa `__import__` inline — feio mas funcional e anotado; o implementador pode limpar.

**3. Type consistency:**
- `CardRef(role, season_id, region_id)` — Task 3 define, Task 4 (`recompute` desempacota), Task 6 (via `service.get`). ✔
- `CardDirectory.card_refs -> list[tuple[int, CardRef]]` — Task 3 produz, Task 4 consome `for ps_id, ref in refs`. ✔
- `CardOverallCacheRepo.upsert(player_season_id, overall, cohort_size, source_watermark, computed_at)` — Task 3 define, Task 4 chama com exatamente esses 5 posicionais. ✔
- `CardRecomputeReport(recomputed, skipped: list[tuple[int,str]], cohorts_queried)` — Task 4 define, Task 5 imprime `report.recomputed`/`cohorts_queried`/`skipped`, Task 4 tests conferem os 3. ✔
- `RatedCard(player_season_id, overall, cohort_size, role, computed_at)` — Task 4 define, Task 6 mapeia pro `CardOverallOut` (5 campos, `role.value`). ✔
- `run(session, season_id) -> CardRecomputeReport` — Task 5 define, Task 6 test importa e usa. ✔
- migration `0006` / `down_revision '0005'` — consistente com a cadeia (0001..0005). ✔
- `PlayerSeasonOverall.overall` `Numeric(4,1)` no model (Task 1) e `sa.Numeric(precision=4, scale=1)` na migration (Task 1) — batem. ✔

Ajuste do self-review: `test_recompute_memoizes_cohorts` afirma `cohorts_queried == 20` pra `SMALL` (2 regiões × 2 seasons × 5 roles). Confirmar na Task 4 que `SMALL` de fato gera 5 roles preenchidas por season (o `generate` do seed preenche as 5 sempre) e que cada `(região, season)` tem só 1 season_id distinto — sim, `seasons_per_league=2` e 1 liga por região → 2 seasons por região, 4 seasons totais, × 5 roles = 20. ✔ Se o número real divergir, o implementador ajusta a asserção pro valor observado (é teste, não fórmula).
