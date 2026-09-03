# Sub-projeto C — Pipeline de rating — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ligar `OverallCalculator` (matemática validada) aos dados persistidos: montar cohort do banco, computar os 5 overalls de role + o geral de um `team_season`, servir por HTTP com cache read-through próprio do contexto `rating`.

**Architecture:** Contexto `rating` ganha `domain/entities.py` (só o model de cache `team_season_overall`), `application/` (`RatingService` + ports) e `infrastructure/sqlalchemy/` (directory + cache repo). O `RatingService` consome o port `performance.PlayerSeasonRepository` (já existe) para os cohorts, um `TeamSeasonDirectory` para resolver `team_season → (season_id, region_id)` e o watermark de staleness, e um `OverallCacheRepo` para o upsert. Read-through: cache fresco se `source_watermark >= MAX(player_seasons.created_at)` da season.

**Tech Stack:** Python 3.12+, SQLAlchemy 2.0, Alembic, PostgreSQL 16 (JSONB), FastAPI, pytest.

**Spec:** `docs/superpowers/specs/2026-09-02-pipeline-rating-design.md`

## Global Constraints

- SQLAlchemy 2.0 style (`Mapped[...]`, `mapped_column`). Models = entidades, em `src/<contexto>/domain/entities.py`, herdam `src.shared_kernel.database.Base`.
- Models são a fonte de verdade do schema. A migration `0002` é **autogerada** de `Base.metadata` e **revisada à mão**. `python -m alembic check` DEVE reportar "No new upgrade operations detected." ao fim da Task 1.
- Ports = `@runtime_checkable` `Protocol` em `<contexto>/application/ports.py`. **Esse arquivo não importa SQLAlchemy.**
- Sem `relationship()` cross-context. Joins cross-context por coluna FK explícita (`select(...).join(Model, Model.fk == Other.id)`).
- Colunas numéricas lidas como `float` pelo domínio: `Numeric(p, s, asdecimal=False)`.
- Testes que tocam Postgres: `@pytest.mark.db`, usam a fixture `db_session`. O fixture de sessão `_db_baseline` (já existe em `tests/conftest.py`) roda `alembic upgrade head` + TRUNCATE commitado uma vez por sessão. `pytest -m "not db"` DEVE passar sem Postgres.
- Testes de domínio/aplicação **puros** (Tasks 2 e 3) NÃO levam `@pytest.mark.db` — precisam cair no "passed" de `pytest -m "not db"`, não no "deselected".
- Todos os comandos rodam de `backend/`.
- **NÃO mudam:** `src/rating/domain/services.py:OverallCalculator` e suas constantes (`ROLE_WEIGHTS`, `METRICS`, `GLOBAL_BASELINE`, `SHRINKAGE_K`), `src/rating/domain/value_objects.py:{Overall, CohortStats}`, `backend/tests/rating/test_overall_calculator.py`. Task 2 só **acrescenta** símbolos novos a `services.py` e `value_objects.py`.
- Os 59 testes verdes atuais continuam verdes.
- Todo commit termina com o trailer:
  ```
  Co-Authored-By: Claude Sonnet 5 <noreply@anthropic.com>
  Claude-Session: https://claude.ai/code/session_01GgF2wd9Y6m2NitcE7peU1k
  ```

---

## File Structure

**Criados:**

| Arquivo | Responsabilidade |
|---|---|
| `backend/src/rating/domain/entities.py` | Model `TeamSeasonOverall` (cache/read-model) |
| `backend/src/rating/application/__init__.py` | (vazio) |
| `backend/src/rating/application/ports.py` | `TeamSeasonRef`, `TeamSeasonDirectory`, `OverallCacheRepo` (Protocol) |
| `backend/src/rating/application/rating_service.py` | `RatingService` + exceções + DTOs (`RatedTeam`, `RecomputeReport`, `SkippedTeamSeason`) |
| `backend/src/rating/infrastructure/sqlalchemy/__init__.py` | (vazio) |
| `backend/src/rating/infrastructure/sqlalchemy/team_season_directory.py` | `SqlAlchemyTeamSeasonDirectory` |
| `backend/src/rating/infrastructure/sqlalchemy/overall_cache_repo.py` | `SqlAlchemyOverallCacheRepo` |
| `backend/alembic/versions/0002_team_season_overall.py` | migration (autogerada + revisada) |
| `backend/scripts/recompute_ratings/__init__.py` | (vazio) |
| `backend/scripts/recompute_ratings/__main__.py` | `run(session, season_id)` + `main(argv)` — `python -m scripts.recompute_ratings` |
| `backend/interfaces/api/routers/rating.py` | `GET /rating/team-seasons/{id}`, `POST /rating/recompute` |
| `backend/tests/rating/domain/__init__.py`, `backend/tests/rating/application/__init__.py`, `backend/tests/rating/infrastructure/__init__.py` | (vazios) |
| `backend/tests/rating/domain/test_select_starters.py` | puro |
| `backend/tests/rating/domain/test_team_overall.py` | puro |
| `backend/tests/rating/application/test_rating_service.py` | puro (fakes in-memory) |
| `backend/tests/rating/infrastructure/test_team_season_directory.py` | `@pytest.mark.db` |
| `backend/tests/rating/infrastructure/test_overall_cache_repo.py` | `@pytest.mark.db` |
| `backend/tests/scripts/test_recompute_ratings.py` | `@pytest.mark.db` |
| `backend/tests/interfaces/test_rating_api.py` | `@pytest.mark.db` |

**Modificados:**

| Arquivo | Mudança |
|---|---|
| `backend/src/roster/domain/entities.py` | `TeamSeason` perde `overall_cache` + `overall_cache_updated_at`; import `Numeric` removido |
| `backend/src/rating/domain/services.py` | `+ ROLES`, `IncompleteRoster`, `select_starters` |
| `backend/src/rating/domain/value_objects.py` | `+ TeamOverall` |
| `backend/alembic/env.py` | `+ import src.rating.domain.entities` |
| `backend/interfaces/api/main.py` | `+ include_router(rating.router)` |
| `backend/tests/conftest.py` | `_ALL_TABLES` `+ "team_season_overall"` |
| `backend/tests/test_migrations.py` | `EXPECTED_TABLES` `+ "team_season_overall"`; novo teste de colunas dropadas |
| `README.md`, `CLAUDE.md` | comando `recompute_ratings`; contexto `rating` |

Não muda: `src/rating/domain/services.py:OverallCalculator`, `src/rating/domain/value_objects.py:{Overall,CohortStats}`, `src/performance/**`, `src/competition/**`, `tests/rating/test_overall_calculator.py`, sub-projeto A fora dos pontos acima.

---

## Task 1: Migration `0002` — tabela `team_season_overall`, dropa `team_seasons.overall_cache*`

**Files:**
- Create: `backend/src/rating/domain/entities.py`, `backend/alembic/versions/0002_team_season_overall.py`
- Modify: `backend/src/roster/domain/entities.py`, `backend/alembic/env.py`, `backend/tests/conftest.py`, `backend/tests/test_migrations.py`
- Test: `backend/tests/test_migrations.py`

**Interfaces:**
- Consumes: `src.shared_kernel.database.Base`
- Produces:
  - `src.rating.domain.entities.TeamSeasonOverall` — model, `__tablename__ = "team_season_overall"`, PK `team_season_id: int` (FK `team_seasons.id`), `geral: float`, `role_overalls: dict` (JSONB), `source_watermark: datetime`, `computed_at: datetime`
  - DB: 17 tabelas após `alembic upgrade head`; `team_seasons` sem `overall_cache` / `overall_cache_updated_at`

- [ ] **Step 1: `backend/src/rating/domain/entities.py`**

```python
"""Model do bounded context 'rating' — cache do overall por team_season.

TeamSeasonOverall NÃO é fonte de verdade: é sempre recomputável a partir de
player_seasons via RatingService. Existe só para servir reads sem refazer as
queries de cohort (ver docs/superpowers/specs/2026-09-02-pipeline-rating-design.md).
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Numeric, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from src.shared_kernel.database import Base


class TeamSeasonOverall(Base):
    __tablename__ = "team_season_overall"

    team_season_id: Mapped[int] = mapped_column(
        ForeignKey("team_seasons.id"), primary_key=True
    )
    geral: Mapped[float] = mapped_column(Numeric(6, 2, asdecimal=False))
    role_overalls: Mapped[dict] = mapped_column(JSONB)
    source_watermark: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    computed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
```

- [ ] **Step 2: Remover as 2 colunas de cache de `TeamSeason`**

Em `backend/src/roster/domain/entities.py`, a classe `TeamSeason` fica exatamente assim (remove `overall_cache` e `overall_cache_updated_at`):

```python
class TeamSeason(Base):
    """Âncora do roster — participação de um time numa season específica."""

    __tablename__ = "team_seasons"
    __table_args__ = (
        UniqueConstraint("team_id", "season_id"),
        Index("idx_team_seasons_season", "season_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"))
    season_id: Mapped[int] = mapped_column(ForeignKey("seasons.id"))
    final_standing: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    team: Mapped[Team] = relationship()
    season: Mapped[Season] = relationship()
```

No bloco de import do topo do arquivo, remover `Numeric` (nenhum outro model do roster usa). O import fica:

```python
from sqlalchemy import (
    Date,
    DateTime,
    ForeignKey,
    Index,
    SmallInteger,
    String,
    UniqueConstraint,
    func,
)
```

- [ ] **Step 3: Registrar o model de rating no Alembic**

Em `backend/alembic/env.py`, junto dos outros `import src.<contexto>.domain.entities`, adicionar:

```python
import src.rating.domain.entities  # noqa: F401,E402
```

- [ ] **Step 4: Subir o Postgres e autogerar a migration**

Run: `docker compose up -d db` (da raiz do repo) e aguardar `docker compose exec db pg_isready -U ff15`.
Run: `cd backend && python -m alembic upgrade head` (garante que 0001 está aplicada).
Run: `cd backend && python -m alembic revision --autogenerate -m "team_season_overall cache table" --rev-id 0002`
Expected: cria `backend/alembic/versions/0002_team_season_overall.py`.

- [ ] **Step 5: Revisar `0002_team_season_overall.py` à mão**

Conferir e ajustar até que `upgrade()` contenha exatamente:
1. `op.create_table("team_season_overall", ...)` com: `team_season_id` PK + FK `team_seasons.id`; `geral` `sa.Numeric(6, 2)`; `role_overalls` `postgresql.JSONB(...)` **não** `sa.JSON`; `source_watermark` `sa.DateTime(timezone=True)`; `computed_at` `sa.DateTime(timezone=True)` com `server_default=sa.text("now()")`.
2. `op.drop_column("team_seasons", "overall_cache")`
3. `op.drop_column("team_seasons", "overall_cache_updated_at")`

E `downgrade()` o espelho, em ordem inversa:
```python
def downgrade() -> None:
    op.add_column(
        "team_seasons",
        sa.Column("overall_cache_updated_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "team_seasons",
        sa.Column("overall_cache", sa.Numeric(precision=6, scale=2), nullable=True),
    )
    op.drop_table("team_season_overall")
```

Se o autogenerate tiver emitido `sa.JSON` para `role_overalls`, trocar por `postgresql.JSONB(astext_type=sa.Text())` e garantir o import `from sqlalchemy.dialects import postgresql` no topo da migration.

- [ ] **Step 6: Aplicar e conferir no banco**

Run: `cd backend && python -m alembic upgrade head`
Run: `docker compose exec db psql -U ff15 -c "\dt"` — Expected: 17 tabelas + `alembic_version`.
Run: `docker compose exec db psql -U ff15 -c "\d team_seasons"` — Expected: sem `overall_cache`, sem `overall_cache_updated_at`.
Run: `cd backend && python -m alembic check`
Expected: `No new upgrade operations detected.` — se acusar diff, ajustar `0002` (ou o model, se a divergência for real) até limpar.
Run: `cd backend && python -m alembic downgrade base && python -m alembic upgrade head` — Expected: roundtrip sem erro.

- [ ] **Step 7: `tests/conftest.py` — TRUNCATE inclui a tabela nova**

Em `_ALL_TABLES`, adicionar `"team_season_overall"` como **primeiro** elemento (é filha de `team_seasons`):

```python
_ALL_TABLES = (
    "team_season_overall",
    "player_champion_pool_soloq", "player_champion_pool_pro",
    "player_soloq_snapshots", "player_seasons",
    "game_objectives", "game_player_timeline_snapshots", "game_player_stats",
    "games", "matches",
    "team_seasons", "seasons", "leagues", "teams",
    "players", "champions", "regions",
)
```

- [ ] **Step 8: `tests/test_migrations.py` — expectativa da tabela nova + colunas dropadas**

Editar `EXPECTED_TABLES` para incluir `"team_season_overall"` e adicionar o teste:

```python
EXPECTED_TABLES = {
    "regions", "leagues", "seasons", "teams", "team_seasons", "players",
    "champions", "player_seasons", "player_soloq_snapshots",
    "player_champion_pool_pro", "player_champion_pool_soloq",
    "matches", "games", "game_player_stats",
    "game_player_timeline_snapshots", "game_objectives",
    "team_season_overall",
}


def test_team_seasons_overall_cache_columns_dropped():
    from src.shared_kernel.database import engine

    cols = {c["name"] for c in inspect(engine).get_columns("team_seasons")}
    assert "overall_cache" not in cols
    assert "overall_cache_updated_at" not in cols
```

- [ ] **Step 9: Rodar os testes**

Run: `cd backend && python -m pytest tests/test_migrations.py -v`
Expected: 3 PASS (`test_upgrade_creates_every_table`, `test_expected_enums_exist`, `test_team_seasons_overall_cache_columns_dropped`).
Run: `cd backend && python -m pytest -q`
Expected: 60 passed (59 + 1 novo).
Run: `cd backend && python -m pytest -q -m "not db"`
Expected: 42 passed / 19 deselected (nenhum teste novo desta task é "not db").

- [ ] **Step 10: Commit**

```bash
git add backend/src/rating/domain/entities.py backend/src/roster/domain/entities.py \
  backend/alembic backend/tests/conftest.py backend/tests/test_migrations.py
git commit -m "feat(rating): migration 0002 — tabela de cache team_season_overall"
```

---

## Task 2: Domínio puro — `select_starters` + `IncompleteRoster` + `TeamOverall`

**Files:**
- Modify: `backend/src/rating/domain/services.py`, `backend/src/rating/domain/value_objects.py`
- Test: `backend/tests/rating/domain/test_select_starters.py`, `backend/tests/rating/domain/test_team_overall.py`

**Interfaces:**
- Consumes: `src.shared_kernel.value_objects.Role`, `src.rating.domain.value_objects.Overall`
- Produces (em `src.rating.domain.services`):
  - `ROLES: tuple[Role, ...]` = `(TOP, JUNGLE, MID, ADC, SUPPORT)`
  - `IncompleteRoster(Exception)` com atributo `.missing_roles: list[Role]`
  - `select_starters(rows: list[_StarterRow]) -> dict[Role, _StarterRow]` — `_StarterRow` é um `Protocol` com `.role: Role`, `.games_played: int`, `.id: int`
- Produces (em `src.rating.domain.value_objects`):
  - `TeamOverall` — `@dataclass(frozen=True)` com `team_season_id: int`, `role_overalls: dict[Role, Overall]`, `geral: Overall`; classmethod `from_role_overalls(team_season_id, role_overalls) -> TeamOverall`

- [ ] **Step 1: Escrever `tests/rating/domain/test_select_starters.py`**

```python
from dataclasses import dataclass

import pytest

from src.rating.domain.services import IncompleteRoster, select_starters
from src.shared_kernel.value_objects import Role


@dataclass
class Row:
    id: int
    role: Role
    games_played: int


def _full(**overrides):
    rows = [
        Row(id=1, role=Role.TOP, games_played=18),
        Row(id=2, role=Role.JUNGLE, games_played=18),
        Row(id=3, role=Role.MID, games_played=18),
        Row(id=4, role=Role.ADC, games_played=18),
        Row(id=5, role=Role.SUPPORT, games_played=18),
    ]
    return rows


def test_picks_the_5_roles():
    starters = select_starters(_full())
    assert set(starters) == {Role.TOP, Role.JUNGLE, Role.MID, Role.ADC, Role.SUPPORT}
    assert starters[Role.MID].id == 3


def test_starter_is_most_games_played():
    rows = _full() + [Row(id=88, role=Role.MID, games_played=3)]
    assert select_starters(rows)[Role.MID].id == 3  # 18 > 3


def test_tie_breaks_on_lowest_id():
    rows = _full() + [Row(id=90, role=Role.MID, games_played=18)]  # empata com id 3
    assert select_starters(rows)[Role.MID].id == 3


def test_missing_role_raises():
    rows = [r for r in _full() if r.role != Role.SUPPORT]
    with pytest.raises(IncompleteRoster) as exc:
        select_starters(rows)
    assert exc.value.missing_roles == [Role.SUPPORT]


def test_empty_raises_all_five_missing():
    with pytest.raises(IncompleteRoster) as exc:
        select_starters([])
    assert exc.value.missing_roles == [Role.TOP, Role.JUNGLE, Role.MID, Role.ADC, Role.SUPPORT]
```

Criar `backend/tests/rating/domain/__init__.py` vazio.

- [ ] **Step 2: Rodar — falha**

Run: `cd backend && python -m pytest tests/rating/domain/test_select_starters.py -v`
Expected: FAIL (`ImportError: cannot import name 'select_starters'`).

- [ ] **Step 3: Acrescentar a `backend/src/rating/domain/services.py`**

No topo do arquivo, adicionar aos imports:

```python
from typing import Protocol
```

No fim do arquivo, adicionar:

```python
ROLES: tuple[Role, ...] = (Role.TOP, Role.JUNGLE, Role.MID, Role.ADC, Role.SUPPORT)


class IncompleteRoster(Exception):
    """Um team_season não tem player_season para alguma das 5 roles."""

    def __init__(self, missing_roles: list[Role]) -> None:
        self.missing_roles = missing_roles
        super().__init__(
            f"roster incompleto, faltam roles: {[r.value for r in missing_roles]}"
        )


class _StarterRow(Protocol):
    id: int
    role: Role
    games_played: int


def select_starters(rows: list[_StarterRow]) -> dict[Role, _StarterRow]:
    """Por role, o titular = maior games_played (empate -> menor id).
    Levanta IncompleteRoster(missing) se faltar alguma das 5 roles de ROLES."""
    by_role: dict[Role, _StarterRow] = {}
    for row in sorted(rows, key=lambda r: (-r.games_played, r.id)):
        by_role.setdefault(row.role, row)
    missing = [r for r in ROLES if r not in by_role]
    if missing:
        raise IncompleteRoster(missing)
    return {r: by_role[r] for r in ROLES}
```

- [ ] **Step 4: Rodar — passa**

Run: `cd backend && python -m pytest tests/rating/domain/test_select_starters.py -v`
Expected: 5 PASS.

- [ ] **Step 5: Escrever `tests/rating/domain/test_team_overall.py`**

```python
from src.rating.domain.value_objects import Overall, TeamOverall
from src.shared_kernel.value_objects import Role

_ROLE_OVERALLS = {
    Role.TOP: Overall(80.0),
    Role.JUNGLE: Overall(70.0),
    Role.MID: Overall(60.0),
    Role.ADC: Overall(50.0),
    Role.SUPPORT: Overall(40.0),
}


def test_geral_is_mean_rounded_to_one_decimal():
    to = TeamOverall.from_role_overalls(7, _ROLE_OVERALLS)
    assert to.team_season_id == 7
    assert to.geral.value == 60.0  # média de 80,70,60,50,40


def test_geral_rounds():
    role_overalls = dict(_ROLE_OVERALLS)
    role_overalls[Role.TOP] = Overall(80.3)
    to = TeamOverall.from_role_overalls(7, role_overalls)
    assert to.geral.value == 60.1  # (80.3+70+60+50+40)/5 = 60.06 -> 60.1


def test_role_overalls_preserved():
    to = TeamOverall.from_role_overalls(7, _ROLE_OVERALLS)
    assert to.role_overalls[Role.MID].value == 60.0
    assert set(to.role_overalls) == set(_ROLE_OVERALLS)
```

- [ ] **Step 6: Rodar — falha**

Run: `cd backend && python -m pytest tests/rating/domain/test_team_overall.py -v`
Expected: FAIL (`ImportError: cannot import name 'TeamOverall'`).

- [ ] **Step 7: Acrescentar a `backend/src/rating/domain/value_objects.py`**

No topo, adicionar imports:

```python
from __future__ import annotations

from src.shared_kernel.value_objects import Role
```

No fim do arquivo:

```python
@dataclass(frozen=True)
class TeamOverall:
    """Overall de um team_season: os 5 overalls de role + a média simples."""

    team_season_id: int
    role_overalls: dict[Role, Overall]
    geral: Overall

    @classmethod
    def from_role_overalls(
        cls, team_season_id: int, role_overalls: dict[Role, Overall]
    ) -> TeamOverall:
        mean_value = round(
            sum(o.value for o in role_overalls.values()) / len(role_overalls), 1
        )
        return cls(team_season_id, dict(role_overalls), Overall(mean_value))
```

- [ ] **Step 8: Rodar — passa**

Run: `cd backend && python -m pytest tests/rating/domain -v`
Expected: 8 PASS.

- [ ] **Step 9: Suíte completa**

Run: `cd backend && python -m pytest -q`
Expected: 68 passed.
Run: `cd backend && python -m pytest -q -m "not db"`
Expected: 50 passed / 19 deselected (os 8 testes novos entram no "passed").

- [ ] **Step 10: Commit**

```bash
git add backend/src/rating/domain backend/tests/rating/domain
git commit -m "feat(rating): select_starters + TeamOverall (domínio puro)"
```

---

## Task 3: `RatingService` + ports (application)

**Files:**
- Create: `backend/src/rating/application/__init__.py`, `backend/src/rating/application/ports.py`, `backend/src/rating/application/rating_service.py`
- Test: `backend/tests/rating/application/__init__.py`, `backend/tests/rating/application/test_rating_service.py`

**Interfaces:**
- Consumes:
  - `src.performance.application.ports.PlayerSeasonRepository` (`list_for_cohort(role, season_id, region_id)`, `list_for_team_season(team_season_id)`)
  - `src.rating.domain.services.{METRICS, OverallCalculator, IncompleteRoster, select_starters}`
  - `src.rating.domain.value_objects.{Overall, TeamOverall}`
  - `src.rating.domain.entities.TeamSeasonOverall`
- Produces (em `src.rating.application.ports`):
  - `TeamSeasonRef` — `@dataclass(frozen=True)` `season_id: int`, `region_id: int`
  - `TeamSeasonDirectory(Protocol)` — `resolve(team_season_id) -> TeamSeasonRef | None`, `team_season_ids(season_id: int | None) -> list[int]`, `source_watermark(season_id) -> datetime | None`
  - `OverallCacheRepo(Protocol)` — `get(team_season_id) -> TeamSeasonOverall | None`, `upsert(team_season_id, geral: float, role_overalls: dict[str, float], source_watermark: datetime, computed_at: datetime) -> None`
- Produces (em `src.rating.application.rating_service`):
  - `RatingService(player_seasons, directory, cache)` — `compute(team_season_id) -> TeamOverall`, `get(team_season_id) -> RatedTeam`, `recompute(season_id: int | None) -> RecomputeReport`
  - `TeamSeasonNotFound(Exception)` (`.team_season_id`), `SeasonHasNoData(Exception)` (`.season_id`)
  - `RatedTeam` — `@dataclass(frozen=True)` `overall: TeamOverall`, `from_cache: bool`
  - `SkippedTeamSeason` — `@dataclass(frozen=True)` `team_season_id: int`, `reason: str`
  - `RecomputeReport` — `@dataclass` `recomputed: int = 0`, `skipped: list[SkippedTeamSeason]`

- [ ] **Step 1: `backend/src/rating/application/ports.py`**

```python
"""Portas do bounded context 'rating' — sem import de SQLAlchemy."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol, runtime_checkable

from src.rating.domain.entities import TeamSeasonOverall


@dataclass(frozen=True)
class TeamSeasonRef:
    season_id: int
    region_id: int


@runtime_checkable
class TeamSeasonDirectory(Protocol):
    def resolve(self, team_season_id: int) -> TeamSeasonRef | None: ...
    def team_season_ids(self, season_id: int | None) -> list[int]: ...
    def source_watermark(self, season_id: int) -> datetime | None: ...


@runtime_checkable
class OverallCacheRepo(Protocol):
    def get(self, team_season_id: int) -> TeamSeasonOverall | None: ...
    def upsert(
        self,
        team_season_id: int,
        geral: float,
        role_overalls: dict[str, float],
        source_watermark: datetime,
        computed_at: datetime,
    ) -> None: ...
```

Criar `backend/src/rating/application/__init__.py` vazio.

- [ ] **Step 2: Escrever `tests/rating/application/test_rating_service.py`**

```python
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from src.rating.application.ports import TeamSeasonRef
from src.rating.application.rating_service import (
    RatingService,
    SeasonHasNoData,
    TeamSeasonNotFound,
)
from src.rating.domain.services import GLOBAL_BASELINE, METRICS
from src.shared_kernel.value_objects import Role

_ROLES = (Role.TOP, Role.JUNGLE, Role.MID, Role.ADC, Role.SUPPORT)
_T0 = datetime(2024, 1, 1, tzinfo=timezone.utc)


def _profile(pid, role, games_played=18, offset=0.0):
    """PlayerSeasonProfile-like: só precisa de .id, .role, .games_played, .as_metrics_dict()."""
    metrics = {m: GLOBAL_BASELINE[m][0] + offset * GLOBAL_BASELINE[m][1] for m in METRICS}
    return SimpleNamespace(
        id=pid, role=role, games_played=games_played,
        as_metrics_dict=lambda metrics=metrics: dict(metrics),
    )


class FakeDirectory:
    def __init__(self, refs, watermarks, ids):
        self._refs = refs           # {ts_id: TeamSeasonRef}
        self._watermarks = watermarks  # {season_id: datetime | None}
        self._ids = ids             # {season_id | None: [ts_id]}

    def resolve(self, ts_id):
        return self._refs.get(ts_id)

    def source_watermark(self, season_id):
        return self._watermarks.get(season_id)

    def team_season_ids(self, season_id):
        return list(self._ids.get(season_id, self._ids.get(None, [])))


class SpyPlayerSeasons:
    def __init__(self, by_team, by_cohort):
        self._by_team = by_team       # {ts_id: [profiles]}
        self._by_cohort = by_cohort   # {(role, season_id, region_id): [profiles]}
        self.cohort_calls = 0

    def list_for_team_season(self, ts_id):
        return list(self._by_team.get(ts_id, []))

    def list_for_cohort(self, role, season_id, region_id):
        self.cohort_calls += 1
        return list(self._by_cohort[(role, season_id, region_id)])


class FakeCache:
    def __init__(self):
        self.rows = {}

    def get(self, ts_id):
        return self.rows.get(ts_id)

    def upsert(self, ts_id, geral, role_overalls, source_watermark, computed_at):
        self.rows[ts_id] = SimpleNamespace(
            team_season_id=ts_id, geral=geral, role_overalls=role_overalls,
            source_watermark=source_watermark, computed_at=computed_at,
        )


def _one_team_setup(watermark=_T0):
    """1 team_season (id 1) na season 10, região 5; roster completo; cohort = 3 por role."""
    starters = [_profile(i + 1, role, offset=1.0) for i, role in enumerate(_ROLES)]
    by_cohort = {
        (role, 10, 5): [_profile(100 + j, role, offset=o) for j, o in enumerate((1.0, 0.0, -1.0))]
        for role in _ROLES
    }
    directory = FakeDirectory(
        refs={1: TeamSeasonRef(season_id=10, region_id=5)},
        watermarks={10: watermark},
        ids={None: [1], 10: [1]},
    )
    spy = SpyPlayerSeasons(by_team={1: starters}, by_cohort=by_cohort)
    return spy, directory, FakeCache()


def test_compute_returns_five_role_overalls_in_range():
    spy, directory, cache = _one_team_setup()
    result = RatingService(spy, directory, cache).compute(1)
    assert set(result.role_overalls) == set(_ROLES)
    assert all(0.0 <= o.value <= 100.0 for o in result.role_overalls.values())
    assert 0.0 <= result.geral.value <= 100.0
    assert spy.cohort_calls == 5


def test_compute_raises_team_season_not_found():
    spy, directory, cache = _one_team_setup()
    with pytest.raises(TeamSeasonNotFound):
        RatingService(spy, directory, cache).compute(999)


def test_get_computes_and_caches_when_cache_empty():
    spy, directory, cache = _one_team_setup()
    rated = RatingService(spy, directory, cache).get(1)
    assert rated.from_cache is False
    assert 1 in cache.rows
    assert cache.rows[1].source_watermark == _T0
    assert set(cache.rows[1].role_overalls) == {r.value for r in _ROLES}


def test_get_serves_cache_when_fresh_no_cohort_queries():
    spy, directory, cache = _one_team_setup()
    RatingService(spy, directory, cache).get(1)          # popula
    calls_after_first = spy.cohort_calls
    rated = RatingService(spy, directory, cache).get(1)  # segundo get
    assert rated.from_cache is True
    assert spy.cohort_calls == calls_after_first          # zero query nova


def test_get_recomputes_when_cache_stale():
    spy, directory, cache = _one_team_setup(watermark=_T0)
    RatingService(spy, directory, cache).get(1)
    calls_after_first = spy.cohort_calls
    directory._watermarks[10] = _T0 + timedelta(days=1)   # dado novo na season
    rated = RatingService(spy, directory, cache).get(1)
    assert rated.from_cache is False
    assert spy.cohort_calls == calls_after_first + 5


def test_get_raises_season_has_no_data():
    spy, directory, cache = _one_team_setup(watermark=None)
    with pytest.raises(SeasonHasNoData):
        RatingService(spy, directory, cache).get(1)


def test_recompute_skips_incomplete_roster_without_aborting():
    spy, directory, cache = _one_team_setup()
    # adiciona ts 2 na mesma season com só 4 roles
    directory._refs[2] = TeamSeasonRef(season_id=10, region_id=5)
    directory._ids[None] = [1, 2]
    directory._ids[10] = [1, 2]
    spy._by_team[2] = [_profile(200 + i, role) for i, role in enumerate(_ROLES[:4])]
    report = RatingService(spy, directory, cache).recompute(None)
    assert report.recomputed == 1
    assert [s.team_season_id for s in report.skipped] == [2]
    assert "roster incompleto" in report.skipped[0].reason


def test_recompute_by_season_vs_all():
    spy, directory, cache = _one_team_setup()
    directory._ids[10] = [1]
    directory._ids[None] = [1]
    assert RatingService(spy, directory, cache).recompute(10).recomputed == 1
    assert RatingService(spy, directory, cache).recompute(None).recomputed == 1
```

Criar `backend/tests/rating/application/__init__.py` vazio.

- [ ] **Step 3: Rodar — falha**

Run: `cd backend && python -m pytest tests/rating/application/test_rating_service.py -v`
Expected: FAIL (`ModuleNotFoundError: No module named 'src.rating.application.rating_service'`).

- [ ] **Step 4: `backend/src/rating/application/rating_service.py`**

```python
"""RatingService — orquestra cohort + OverallCalculator + cache read-through."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from src.performance.application.ports import PlayerSeasonRepository
from src.rating.application.ports import OverallCacheRepo, TeamSeasonDirectory
from src.rating.domain.entities import TeamSeasonOverall
from src.rating.domain.services import (
    METRICS,
    IncompleteRoster,
    OverallCalculator,
    select_starters,
)
from src.rating.domain.value_objects import Overall, TeamOverall
from src.shared_kernel.value_objects import Role

_CALCULATOR = OverallCalculator()


class TeamSeasonNotFound(Exception):
    def __init__(self, team_season_id: int) -> None:
        self.team_season_id = team_season_id
        super().__init__(f"team_season {team_season_id} não existe")


class SeasonHasNoData(Exception):
    def __init__(self, season_id: int) -> None:
        self.season_id = season_id
        super().__init__(f"season {season_id} não tem player_seasons")


@dataclass(frozen=True)
class RatedTeam:
    overall: TeamOverall
    from_cache: bool


@dataclass(frozen=True)
class SkippedTeamSeason:
    team_season_id: int
    reason: str


@dataclass
class RecomputeReport:
    recomputed: int = 0
    skipped: list[SkippedTeamSeason] = field(default_factory=list)


class RatingService:
    def __init__(
        self,
        player_seasons: PlayerSeasonRepository,
        directory: TeamSeasonDirectory,
        cache: OverallCacheRepo,
    ) -> None:
        self._player_seasons = player_seasons
        self._directory = directory
        self._cache = cache

    def compute(self, team_season_id: int) -> TeamOverall:
        ref = self._directory.resolve(team_season_id)
        if ref is None:
            raise TeamSeasonNotFound(team_season_id)
        starters = select_starters(
            self._player_seasons.list_for_team_season(team_season_id)
        )
        role_overalls: dict[Role, Overall] = {}
        for role, starter in starters.items():
            cohort = self._player_seasons.list_for_cohort(
                role, ref.season_id, ref.region_id
            )
            cohort_metrics = {
                m: [c.as_metrics_dict()[m] for c in cohort] for m in METRICS
            }
            role_overalls[role] = _CALCULATOR.compute(
                role, starter.as_metrics_dict(), cohort_metrics
            )
        return TeamOverall.from_role_overalls(team_season_id, role_overalls)

    def get(self, team_season_id: int) -> RatedTeam:
        ref = self._directory.resolve(team_season_id)
        if ref is None:
            raise TeamSeasonNotFound(team_season_id)
        watermark = self._directory.source_watermark(ref.season_id)
        if watermark is None:
            raise SeasonHasNoData(ref.season_id)
        cached = self._cache.get(team_season_id)
        if cached is not None and cached.source_watermark >= watermark:
            return RatedTeam(_from_cache(cached), from_cache=True)
        result = self.compute(team_season_id)
        self._cache.upsert(
            team_season_id,
            result.geral.value,
            {role.value: o.value for role, o in result.role_overalls.items()},
            watermark,
            _now(),
        )
        return RatedTeam(result, from_cache=False)

    def recompute(self, season_id: int | None) -> RecomputeReport:
        report = RecomputeReport()
        for team_season_id in self._directory.team_season_ids(season_id):
            ref = self._directory.resolve(team_season_id)
            if ref is None:
                continue
            watermark = self._directory.source_watermark(ref.season_id)
            if watermark is None:
                report.skipped.append(
                    SkippedTeamSeason(team_season_id, "season sem player_seasons")
                )
                continue
            try:
                result = self.compute(team_season_id)
            except IncompleteRoster as e:
                report.skipped.append(
                    SkippedTeamSeason(
                        team_season_id,
                        f"roster incompleto: {[r.value for r in e.missing_roles]}",
                    )
                )
                continue
            self._cache.upsert(
                team_season_id,
                result.geral.value,
                {role.value: o.value for role, o in result.role_overalls.items()},
                watermark,
                _now(),
            )
            report.recomputed += 1
        return report


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _from_cache(row: TeamSeasonOverall) -> TeamOverall:
    role_overalls = {Role(k): Overall(v) for k, v in row.role_overalls.items()}
    return TeamOverall(row.team_season_id, role_overalls, Overall(float(row.geral)))
```

- [ ] **Step 5: Rodar — passa**

Run: `cd backend && python -m pytest tests/rating/application/test_rating_service.py -v`
Expected: 8 PASS.

- [ ] **Step 6: Suíte completa**

Run: `cd backend && python -m pytest -q`
Expected: 76 passed.
Run: `cd backend && python -m pytest -q -m "not db"`
Expected: 58 passed / 19 deselected.

- [ ] **Step 7: Commit**

```bash
git add backend/src/rating/application backend/tests/rating/application
git commit -m "feat(rating): RatingService + ports (compute, read-through get, recompute)"
```

---

## Task 4: Infra — `SqlAlchemyTeamSeasonDirectory` + `SqlAlchemyOverallCacheRepo`

**Files:**
- Create: `backend/src/rating/infrastructure/sqlalchemy/__init__.py`, `backend/src/rating/infrastructure/sqlalchemy/team_season_directory.py`, `backend/src/rating/infrastructure/sqlalchemy/overall_cache_repo.py`
- Test: `backend/tests/rating/infrastructure/__init__.py`, `backend/tests/rating/infrastructure/test_team_season_directory.py`, `backend/tests/rating/infrastructure/test_overall_cache_repo.py`

**Interfaces:**
- Consumes: `db_session` fixture; models `TeamSeason`/`Season`/`League`/`Team`/`Region` (roster), `PlayerSeasonProfile` (performance), `TeamSeasonOverall` (rating); `TeamSeasonRef` (rating ports)
- Produces:
  - `src.rating.infrastructure.sqlalchemy.team_season_directory.SqlAlchemyTeamSeasonDirectory(session)` — satisfaz `TeamSeasonDirectory`
  - `src.rating.infrastructure.sqlalchemy.overall_cache_repo.SqlAlchemyOverallCacheRepo(session)` — satisfaz `OverallCacheRepo`

- [ ] **Step 1: `backend/src/rating/infrastructure/sqlalchemy/team_season_directory.py`**

```python
"""Implementação SQLAlchemy de TeamSeasonDirectory."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.performance.domain.entities import PlayerSeasonProfile
from src.rating.application.ports import TeamSeasonRef
from src.roster.domain.entities import League, Season, TeamSeason


class SqlAlchemyTeamSeasonDirectory:
    def __init__(self, session: Session) -> None:
        self._session = session

    def resolve(self, team_season_id: int) -> TeamSeasonRef | None:
        row = self._session.execute(
            select(TeamSeason.season_id, League.region_id)
            .join(Season, Season.id == TeamSeason.season_id)
            .join(League, League.id == Season.league_id)
            .where(TeamSeason.id == team_season_id)
        ).first()
        if row is None:
            return None
        return TeamSeasonRef(season_id=row[0], region_id=row[1])

    def team_season_ids(self, season_id: int | None) -> list[int]:
        stmt = select(TeamSeason.id).order_by(TeamSeason.id)
        if season_id is not None:
            stmt = stmt.where(TeamSeason.season_id == season_id)
        return list(self._session.scalars(stmt))

    def source_watermark(self, season_id: int) -> datetime | None:
        return self._session.scalar(
            select(func.max(PlayerSeasonProfile.created_at))
            .join(TeamSeason, TeamSeason.id == PlayerSeasonProfile.team_season_id)
            .where(TeamSeason.season_id == season_id)
        )
```

Criar `backend/src/rating/infrastructure/sqlalchemy/__init__.py` vazio.

- [ ] **Step 2: `backend/src/rating/infrastructure/sqlalchemy/overall_cache_repo.py`**

```python
"""Implementação SQLAlchemy de OverallCacheRepo (upsert via ON CONFLICT)."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from src.rating.domain.entities import TeamSeasonOverall


class SqlAlchemyOverallCacheRepo:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get(self, team_season_id: int) -> TeamSeasonOverall | None:
        return self._session.get(TeamSeasonOverall, team_season_id)

    def upsert(
        self,
        team_season_id: int,
        geral: float,
        role_overalls: dict[str, float],
        source_watermark: datetime,
        computed_at: datetime,
    ) -> None:
        stmt = pg_insert(TeamSeasonOverall).values(
            team_season_id=team_season_id,
            geral=geral,
            role_overalls=role_overalls,
            source_watermark=source_watermark,
            computed_at=computed_at,
        )
        stmt = stmt.on_conflict_do_update(
            index_elements=["team_season_id"],
            set_={
                "geral": stmt.excluded.geral,
                "role_overalls": stmt.excluded.role_overalls,
                "source_watermark": stmt.excluded.source_watermark,
                "computed_at": stmt.excluded.computed_at,
            },
        )
        self._session.execute(stmt)
```

- [ ] **Step 3: Escrever `tests/rating/infrastructure/test_team_season_directory.py`**

```python
import datetime as dt

import pytest

from src.performance.domain.entities import PlayerSeasonProfile
from src.rating.application.ports import TeamSeasonDirectory
from src.rating.infrastructure.sqlalchemy.team_season_directory import (
    SqlAlchemyTeamSeasonDirectory,
)
from src.roster.domain.entities import League, Player, Region, Season, Team, TeamSeason
from src.shared_kernel.value_objects import Role

pytestmark = pytest.mark.db

_UTC = dt.timezone.utc


@pytest.fixture
def scenario(db_session):
    kr = Region(name="Korea", code="KR")
    db_session.add(kr)
    db_session.flush()
    league = League(region_id=kr.id, name="LCK", tier=1)
    db_session.add(league)
    db_session.flush()
    s1 = Season(league_id=league.id, year=2024, split_name="Spring",
                patch_start="14.1", patch_end="14.8", start_date=dt.date(2024, 1, 15))
    s2 = Season(league_id=league.id, year=2024, split_name="Summer",
                patch_start="14.9", patch_end="14.19", start_date=dt.date(2024, 6, 1))
    team = Team(name="T1", short_code="T1", region_id=kr.id)
    db_session.add_all([s1, s2, team])
    db_session.flush()
    ts1 = TeamSeason(team_id=team.id, season_id=s1.id)
    ts2 = TeamSeason(team_id=team.id, season_id=s2.id)
    db_session.add_all([ts1, ts2])
    db_session.flush()
    p1, p2 = Player(handle="faker", home_region_id=kr.id), Player(handle="gumayusi", home_region_id=kr.id)
    db_session.add_all([p1, p2])
    db_session.flush()
    # 2 player_seasons na season s1 com created_at distintos
    db_session.add(PlayerSeasonProfile(
        player_id=p1.id, team_season_id=ts1.id, role=Role.MID, games_played=18,
        kda=3.0, cs_per_min=8.0, gold_share=0.2, kill_participation=0.6,
        damage_share=0.2, vision_score_per_min=1.0, consistency_score=70.0,
        created_at=dt.datetime(2024, 1, 20, tzinfo=_UTC)))
    db_session.add(PlayerSeasonProfile(
        player_id=p2.id, team_season_id=ts1.id, role=Role.ADC, games_played=18,
        kda=3.5, cs_per_min=9.0, gold_share=0.24, kill_participation=0.55,
        damage_share=0.28, vision_score_per_min=0.8, consistency_score=72.0,
        created_at=dt.datetime(2024, 3, 5, tzinfo=_UTC)))
    db_session.flush()
    return {"s1": s1.id, "s2": s2.id, "ts1": ts1.id, "ts2": ts2.id, "region": kr.id}


def test_satisfies_protocol(db_session):
    assert isinstance(SqlAlchemyTeamSeasonDirectory(db_session), TeamSeasonDirectory)


def test_resolve_returns_season_and_region(db_session, scenario):
    ref = SqlAlchemyTeamSeasonDirectory(db_session).resolve(scenario["ts1"])
    assert ref.season_id == scenario["s1"]
    assert ref.region_id == scenario["region"]


def test_resolve_missing_returns_none(db_session):
    assert SqlAlchemyTeamSeasonDirectory(db_session).resolve(999999) is None


def test_team_season_ids_all_vs_by_season(db_session, scenario):
    d = SqlAlchemyTeamSeasonDirectory(db_session)
    assert set(d.team_season_ids(None)) >= {scenario["ts1"], scenario["ts2"]}
    assert d.team_season_ids(scenario["s2"]) == [scenario["ts2"]]


def test_source_watermark_is_max_created_at(db_session, scenario):
    wm = SqlAlchemyTeamSeasonDirectory(db_session).source_watermark(scenario["s1"])
    assert wm == dt.datetime(2024, 3, 5, tzinfo=_UTC)


def test_source_watermark_none_for_season_without_player_seasons(db_session, scenario):
    assert SqlAlchemyTeamSeasonDirectory(db_session).source_watermark(scenario["s2"]) is None
```

Criar `backend/tests/rating/infrastructure/__init__.py` vazio.

- [ ] **Step 4: Escrever `tests/rating/infrastructure/test_overall_cache_repo.py`**

```python
import datetime as dt

import pytest
from sqlalchemy import func, select

from src.rating.application.ports import OverallCacheRepo
from src.rating.domain.entities import TeamSeasonOverall
from src.rating.infrastructure.sqlalchemy.overall_cache_repo import SqlAlchemyOverallCacheRepo
from src.roster.domain.entities import League, Region, Season, Team, TeamSeason

pytestmark = pytest.mark.db

_UTC = dt.timezone.utc
_WM = dt.datetime(2024, 1, 1, tzinfo=_UTC)
_NOW = dt.datetime(2024, 5, 1, tzinfo=_UTC)
_ROLES = {"TOP": 78.2, "JUNGLE": 71.0, "MID": 80.1, "ADC": 66.5, "SUPPORT": 60.0}


@pytest.fixture
def team_season_id(db_session):
    kr = Region(name="Korea", code="KR")
    db_session.add(kr)
    db_session.flush()
    league = League(region_id=kr.id, name="LCK", tier=1)
    db_session.add(league)
    db_session.flush()
    season = Season(league_id=league.id, year=2024, split_name="Spring",
                    patch_start="14.1", patch_end="14.8", start_date=dt.date(2024, 1, 15))
    team = Team(name="T1", short_code="T1", region_id=kr.id)
    db_session.add_all([season, team])
    db_session.flush()
    ts = TeamSeason(team_id=team.id, season_id=season.id)
    db_session.add(ts)
    db_session.flush()
    return ts.id


def test_satisfies_protocol(db_session):
    assert isinstance(SqlAlchemyOverallCacheRepo(db_session), OverallCacheRepo)


def test_upsert_inserts_then_get_returns_it(db_session, team_season_id):
    repo = SqlAlchemyOverallCacheRepo(db_session)
    repo.upsert(team_season_id, 71.2, _ROLES, _WM, _NOW)
    db_session.flush()
    row = repo.get(team_season_id)
    assert row is not None
    assert float(row.geral) == 71.2
    assert row.role_overalls["MID"] == 80.1
    assert row.source_watermark == _WM


def test_second_upsert_updates_not_duplicates(db_session, team_season_id):
    repo = SqlAlchemyOverallCacheRepo(db_session)
    repo.upsert(team_season_id, 71.2, _ROLES, _WM, _NOW)
    repo.upsert(team_season_id, 88.8, {"TOP": 90.0}, _WM, _NOW)
    db_session.flush()
    assert db_session.scalar(select(func.count()).select_from(TeamSeasonOverall)) == 1
    assert float(repo.get(team_season_id).geral) == 88.8


def test_get_missing_returns_none(db_session):
    assert SqlAlchemyOverallCacheRepo(db_session).get(999999) is None
```

- [ ] **Step 5: Rodar — passa (Postgres no ar)**

Run: `cd backend && python -m pytest tests/rating/infrastructure -v`
Expected: 10 PASS.

- [ ] **Step 6: Suíte completa**

Run: `cd backend && python -m pytest -q`
Expected: 86 passed.
Run: `cd backend && python -m pytest -q -m "not db"`
Expected: 58 passed / 29 deselected.

- [ ] **Step 7: Commit**

```bash
git add backend/src/rating/infrastructure backend/tests/rating/infrastructure
git commit -m "feat(rating): SqlAlchemyTeamSeasonDirectory + SqlAlchemyOverallCacheRepo"
```

---

## Task 5: CLI `python -m scripts.recompute_ratings`

**Files:**
- Create: `backend/scripts/recompute_ratings/__init__.py`, `backend/scripts/recompute_ratings/__main__.py`
- Test: `backend/tests/scripts/test_recompute_ratings.py`

**Interfaces:**
- Consumes: `RatingService` (Task 3), os 3 `SqlAlchemy*` (Task 4 + `SqlAlchemyPlayerSeasonRepository`), `SessionLocal`, `scripts.seed.{config,generate,load}`
- Produces:
  - `src.…`? Não — `from scripts.recompute_ratings.__main__ import run, main`
  - `run(session: Session, season_id: int | None) -> RecomputeReport` — faz o trabalho, NÃO commita nem fecha
  - `main(argv: list[str] | None = None) -> None` — `argparse` `--season-id`, abre `SessionLocal`, chama `run`, `commit`, `close`, imprime

- [ ] **Step 1: `backend/scripts/recompute_ratings/__main__.py`**

```python
"""python -m scripts.recompute_ratings — recomputa e cacheia o overall dos times."""
from __future__ import annotations

import argparse

from sqlalchemy.orm import Session

from src.performance.infrastructure.sqlalchemy.player_season_repository import (
    SqlAlchemyPlayerSeasonRepository,
)
from src.rating.application.rating_service import RatingService, RecomputeReport
from src.rating.infrastructure.sqlalchemy.overall_cache_repo import (
    SqlAlchemyOverallCacheRepo,
)
from src.rating.infrastructure.sqlalchemy.team_season_directory import (
    SqlAlchemyTeamSeasonDirectory,
)
from src.shared_kernel.database import SessionLocal


def run(session: Session, season_id: int | None) -> RecomputeReport:
    service = RatingService(
        SqlAlchemyPlayerSeasonRepository(session),
        SqlAlchemyTeamSeasonDirectory(session),
        SqlAlchemyOverallCacheRepo(session),
    )
    return service.recompute(season_id)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="scripts.recompute_ratings")
    parser.add_argument("--season-id", type=int, default=None)
    args = parser.parse_args(argv)

    session = SessionLocal()
    try:
        report = run(session, args.season_id)
        session.commit()
    finally:
        session.close()

    print(f"recomputed: {report.recomputed}")
    for s in report.skipped:
        print(f"  skipped team_season {s.team_season_id}: {s.reason}")


if __name__ == "__main__":
    main()
```

Criar `backend/scripts/recompute_ratings/__init__.py` vazio.

- [ ] **Step 2: Escrever `tests/scripts/test_recompute_ratings.py`**

```python
import pytest
from sqlalchemy import func, select

from scripts.recompute_ratings.__main__ import run
from scripts.seed.config import SeedConfig
from scripts.seed.generate import generate
from scripts.seed.load import load
from src.rating.domain.entities import TeamSeasonOverall
from src.roster.domain.entities import Season, TeamSeason

pytestmark = pytest.mark.db

SMALL = SeedConfig(regions=("KR", "EU"), seasons_per_league=2, teams_per_season=3,
                   champions=6, pro_pool_size=3, rng_seed=7)
# 2 regiões x 2 seasons x 3 times = 12 team_seasons


def _count(session, model) -> int:
    return session.scalar(select(func.count()).select_from(model))


def test_run_all_populates_cache_for_every_team_season(db_session):
    load(db_session, generate(SMALL))
    db_session.flush()

    report = run(db_session, None)

    assert report.recomputed == 12
    assert report.skipped == []
    assert _count(db_session, TeamSeasonOverall) == 12


def test_run_by_season_only_touches_that_season(db_session):
    load(db_session, generate(SMALL))
    db_session.flush()
    season_id = db_session.scalar(select(Season.id).order_by(Season.id))
    n_teams = db_session.scalar(
        select(func.count()).select_from(TeamSeason).where(TeamSeason.season_id == season_id)
    )

    report = run(db_session, season_id)

    assert report.recomputed == n_teams
    assert _count(db_session, TeamSeasonOverall) == n_teams
```

- [ ] **Step 3: Rodar — falha**

Run: `cd backend && python -m pytest tests/scripts/test_recompute_ratings.py -v`
Expected: FAIL (`ModuleNotFoundError: scripts.recompute_ratings`).

- [ ] **Step 4: (implementação já está no Step 1 — rodar de novo)**

Run: `cd backend && python -m pytest tests/scripts/test_recompute_ratings.py -v`
Expected: 2 PASS.

- [ ] **Step 5: Rodar o CLI de verdade contra o Postgres semeado**

Run: `cd backend && python -m alembic downgrade base && python -m alembic upgrade head && python -m scripts.seed && python -m scripts.recompute_ratings`
Expected: imprime `recomputed: 120` (4 regiões × 3 seasons × 10 times), `skipped` vazio.
Run: `cd backend && python -m alembic downgrade base && python -m alembic upgrade head` (deixa o banco limpo).

- [ ] **Step 6: Suíte completa**

Run: `cd backend && python -m pytest -q`
Expected: 88 passed.

- [ ] **Step 7: Commit**

```bash
git add backend/scripts/recompute_ratings backend/tests/scripts/test_recompute_ratings.py
git commit -m "feat(rating): CLI python -m scripts.recompute_ratings"
```

---

## Task 6: Router `/rating`

**Files:**
- Create: `backend/interfaces/api/routers/rating.py`
- Modify: `backend/interfaces/api/main.py`
- Test: `backend/tests/interfaces/test_rating_api.py`

**Interfaces:**
- Consumes: `interfaces.api.deps.get_session`; `RatingService` + exceções (Task 3); `IncompleteRoster` (Task 2); os 3 `SqlAlchemy*` (Task 4 + `SqlAlchemyPlayerSeasonRepository`)
- Produces: `interfaces.api.routers.rating.router` (`APIRouter`, prefix `/rating`) — `GET /rating/team-seasons/{team_season_id}` → `TeamOverallOut`; `POST /rating/recompute` → `RecomputeOut`

- [ ] **Step 1: `backend/interfaces/api/routers/rating.py`**

```python
"""Router do bounded context 'rating'."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from interfaces.api.deps import get_session
from src.performance.infrastructure.sqlalchemy.player_season_repository import (
    SqlAlchemyPlayerSeasonRepository,
)
from src.rating.application.rating_service import (
    RatingService,
    SeasonHasNoData,
    TeamSeasonNotFound,
)
from src.rating.domain.services import IncompleteRoster
from src.rating.infrastructure.sqlalchemy.overall_cache_repo import (
    SqlAlchemyOverallCacheRepo,
)
from src.rating.infrastructure.sqlalchemy.team_season_directory import (
    SqlAlchemyTeamSeasonDirectory,
)

router = APIRouter(prefix="/rating", tags=["rating"])


class TeamOverallOut(BaseModel):
    team_season_id: int
    geral: float
    role_overalls: dict[str, float]
    from_cache: bool


class RecomputeIn(BaseModel):
    season_id: int | None = None


class SkippedOut(BaseModel):
    team_season_id: int
    reason: str


class RecomputeOut(BaseModel):
    recomputed: int
    skipped: list[SkippedOut]


def _service(session: Session) -> RatingService:
    return RatingService(
        SqlAlchemyPlayerSeasonRepository(session),
        SqlAlchemyTeamSeasonDirectory(session),
        SqlAlchemyOverallCacheRepo(session),
    )


@router.get("/team-seasons/{team_season_id}", response_model=TeamOverallOut)
def get_team_season_overall(
    team_season_id: int, session: Session = Depends(get_session)
) -> TeamOverallOut:
    try:
        rated = _service(session).get(team_season_id)
    except TeamSeasonNotFound:
        raise HTTPException(
            status_code=404, detail=f"team_season {team_season_id} não existe"
        )
    except SeasonHasNoData:
        raise HTTPException(status_code=404, detail="season sem player_seasons")
    except IncompleteRoster as e:
        raise HTTPException(
            status_code=422, detail={"missing_roles": [r.value for r in e.missing_roles]}
        )
    session.commit()
    return TeamOverallOut(
        team_season_id=rated.overall.team_season_id,
        geral=rated.overall.geral.value,
        role_overalls={r.value: o.value for r, o in rated.overall.role_overalls.items()},
        from_cache=rated.from_cache,
    )


@router.post("/recompute", response_model=RecomputeOut)
def recompute(
    body: RecomputeIn, session: Session = Depends(get_session)
) -> RecomputeOut:
    report = _service(session).recompute(body.season_id)
    session.commit()
    return RecomputeOut(
        recomputed=report.recomputed,
        skipped=[
            SkippedOut(team_season_id=s.team_season_id, reason=s.reason)
            for s in report.skipped
        ],
    )
```

- [ ] **Step 2: Registrar em `backend/interfaces/api/main.py`**

O arquivo fica:

```python
"""Entry point da API FastAPI. Cada bounded context expõe seu próprio router
em interfaces/api/ — o domínio (src/) não conhece FastAPI diretamente."""
from fastapi import FastAPI

from interfaces.api.routers import rating, roster

app = FastAPI(
    title="FF15 API",
    description="Simulador de elencos e temporadas de League of Legends",
    version="0.1.0",
)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(roster.router)
app.include_router(rating.router)
```

- [ ] **Step 3: Escrever `tests/interfaces/test_rating_api.py`**

```python
import datetime as dt

import pytest
from fastapi.testclient import TestClient

from interfaces.api.deps import get_session
from interfaces.api.main import app
from src.performance.domain.entities import PlayerSeasonProfile
from src.roster.domain.entities import League, Player, Region, Season, Team, TeamSeason
from src.shared_kernel.value_objects import Role

pytestmark = pytest.mark.db

_UTC = dt.timezone.utc
_ROLES = (Role.TOP, Role.JUNGLE, Role.MID, Role.ADC, Role.SUPPORT)


@pytest.fixture
def client(db_session):
    app.dependency_overrides[get_session] = lambda: db_session
    yield TestClient(app)
    app.dependency_overrides.clear()


def _metrics(i):
    return dict(
        kda=3.0 + i * 0.1, cs_per_min=8.0, gold_share=0.2, kill_participation=0.6,
        damage_share=0.2, vision_score_per_min=1.0, consistency_score=70.0,
    )


@pytest.fixture
def season_with_two_teams(db_session):
    kr = Region(name="Korea", code="KR")
    db_session.add(kr)
    db_session.flush()
    league = League(region_id=kr.id, name="LCK", tier=1)
    db_session.add(league)
    db_session.flush()
    season = Season(league_id=league.id, year=2024, split_name="Spring",
                    patch_start="14.1", patch_end="14.8", start_date=dt.date(2024, 1, 15))
    db_session.add(season)
    db_session.flush()
    made = {}
    for label in ("A", "B"):
        team = Team(name=f"Team {label}", short_code=label, region_id=kr.id)
        db_session.add(team)
        db_session.flush()
        ts = TeamSeason(team_id=team.id, season_id=season.id)
        db_session.add(ts)
        db_session.flush()
        for i, role in enumerate(_ROLES):
            p = Player(handle=f"{label}-{role.value}", home_region_id=kr.id)
            db_session.add(p)
            db_session.flush()
            db_session.add(PlayerSeasonProfile(
                player_id=p.id, team_season_id=ts.id, role=role, games_played=18,
                created_at=dt.datetime(2024, 1, 20, tzinfo=_UTC), **_metrics(i)))
        made[label] = ts.id
    db_session.flush()
    return {"season_id": season.id, "region_id": kr.id, "ts_a": made["A"], "ts_b": made["B"]}


def test_get_computes_then_serves_cache(client, db_session, season_with_two_teams):
    ts_a = season_with_two_teams["ts_a"]

    r1 = client.get(f"/rating/team-seasons/{ts_a}")
    assert r1.status_code == 200
    body = r1.json()
    assert body["from_cache"] is False
    assert set(body["role_overalls"]) == {r.value for r in _ROLES}
    assert 0.0 <= body["geral"] <= 100.0

    r2 = client.get(f"/rating/team-seasons/{ts_a}")
    assert r2.json()["from_cache"] is True


def test_get_recomputes_after_newer_player_season(client, db_session, season_with_two_teams):
    ts_a = season_with_two_teams["ts_a"]
    client.get(f"/rating/team-seasons/{ts_a}")  # popula cache

    # nova player_season na season, mais nova que o watermark cacheado
    extra = Player(handle="rookie", home_region_id=season_with_two_teams["region_id"])
    db_session.add(extra)
    db_session.flush()
    db_session.add(PlayerSeasonProfile(
        player_id=extra.id, team_season_id=season_with_two_teams["ts_b"], role=Role.TOP,
        games_played=1, created_at=dt.datetime(2024, 9, 9, tzinfo=_UTC), **_metrics(9)))
    db_session.flush()

    assert client.get(f"/rating/team-seasons/{ts_a}").json()["from_cache"] is False


def test_get_unknown_team_season_404(client, season_with_two_teams):
    assert client.get("/rating/team-seasons/999999").status_code == 404


def test_get_incomplete_roster_422(client, db_session, season_with_two_teams):
    # team_season só com 4 roles
    kr_id = season_with_two_teams["region_id"]
    team = Team(name="Team C", short_code="C", region_id=kr_id)
    db_session.add(team)
    db_session.flush()
    ts = TeamSeason(team_id=team.id, season_id=season_with_two_teams["season_id"])
    db_session.add(ts)
    db_session.flush()
    for i, role in enumerate(_ROLES[:4]):
        p = Player(handle=f"C-{role.value}", home_region_id=kr_id)
        db_session.add(p)
        db_session.flush()
        db_session.add(PlayerSeasonProfile(
            player_id=p.id, team_season_id=ts.id, role=role, games_played=18,
            created_at=dt.datetime(2024, 1, 20, tzinfo=_UTC), **_metrics(i)))
    db_session.flush()

    r = client.get(f"/rating/team-seasons/{ts.id}")
    assert r.status_code == 422
    assert r.json()["detail"] == {"missing_roles": ["SUPPORT"]}


def test_recompute_by_season(client, season_with_two_teams):
    r = client.post("/rating/recompute", json={"season_id": season_with_two_teams["season_id"]})
    assert r.status_code == 200
    assert r.json()["recomputed"] == 2
    assert r.json()["skipped"] == []


def test_recompute_all(client, season_with_two_teams):
    r = client.post("/rating/recompute", json={})
    assert r.status_code == 200
    assert r.json()["recomputed"] >= 2
```

- [ ] **Step 4: Rodar — falha**

Run: `cd backend && python -m pytest tests/interfaces/test_rating_api.py -v`
Expected: FAIL (import de `rating` router / 404 nas rotas).

- [ ] **Step 5: (implementação nos Steps 1-2 — rodar de novo)**

Run: `cd backend && python -m pytest tests/interfaces/test_rating_api.py -v`
Expected: 7 PASS.

- [ ] **Step 6: Suíte completa + smoke**

Run: `cd backend && python -m pytest -q`
Expected: 95 passed.
Run: `cd backend && python -m pytest -q -m "not db"`
Expected: 58 passed / 37 deselected; `test_health_still_ok` continua no "passed".

- [ ] **Step 7: Commit**

```bash
git add backend/interfaces/api/routers/rating.py backend/interfaces/api/main.py backend/tests/interfaces/test_rating_api.py
git commit -m "feat(api): GET /rating/team-seasons/{id} + POST /rating/recompute"
```

---

## Task 7: Docs — README + CLAUDE.md

**Files:**
- Modify: `README.md`, `CLAUDE.md`

**Interfaces:** nenhuma (documentação).

- [ ] **Step 1: `CLAUDE.md` — bloco de comandos**

Após a linha `python -m scripts.seed ...` no bloco de comandos do backend, adicionar:

```bash
python -m scripts.recompute_ratings                  # recomputa/cacheia overall dos times (team_season_overall)
```

E na frase sobre re-semear, estender: "Re-semear: `alembic downgrade base && alembic upgrade head && python -m scripts.seed && python -m scripts.recompute_ratings`."

- [ ] **Step 2: `CLAUDE.md` — seção Arquitetura, contexto `rating`**

Substituir o bullet `- **`rating`** — ...` por:

```
- **`rating`** — `OverallCalculator.compute()` (`domain/services.py`): z-score da métrica dentro do cohort (role + season + região) → shrinkage para a `GLOBAL_BASELINE` quando o cohort é pequeno (`weight_local = n / (n + shrinkage_k)`, `shrinkage_k=15`) → soma ponderada por `ROLE_WEIGHTS[role]` → `norm.cdf` → escala 0-100. `RatingService` (`application/`) monta o cohort do banco via `PlayerSeasonRepository`, pega os titulares (`select_starters`: maior `games_played` por role), computa os 5 overalls + o geral (`TeamOverall`), e cacheia em `team_season_overall` com read-through (stale se `source_watermark < MAX(player_seasons.created_at)` da season). `POST /rating/recompute` / `python -m scripts.recompute_ratings` forçam o recompute.
```

- [ ] **Step 3: `CLAUDE.md` — seção Schema**

Na frase sobre `overall_cache`, trocar "`overall_cache` é derivado e sempre recalculável, nunca fonte de verdade" por "o overall do time é cache derivado (tabela `team_season_overall`, contexto `rating`), sempre recalculável, nunca fonte de verdade".

- [ ] **Step 4: `README.md` — "Rodando o backend"**

Após `python -m scripts.seed` no bloco, adicionar a linha:

```bash
python -m scripts.recompute_ratings   # popula o cache de overall (team_season_overall)
```

- [ ] **Step 5: `README.md` — seção Arquitetura**

Na lista de contextos, no bullet `rating`, acrescentar ao fim: "— `RatingService` liga a fórmula aos dados persistidos e serve `GET /rating/team-seasons/{id}` com cache read-through (`team_season_overall`)."

- [ ] **Step 6: Verificar que nada quebrou**

Run: `cd backend && python -m pytest -q`
Expected: 95 passed.

- [ ] **Step 7: Commit**

```bash
git add README.md CLAUDE.md
git commit -m "docs: pipeline de rating (recompute_ratings, /rating, cache read-through)"
```

---

## Self-Review

**1. Spec coverage:**

| Requisito do spec | Task |
|---|---|
| Tabela `team_season_overall` (geral, role_overalls JSONB, source_watermark, computed_at) | 1 |
| Model `rating/domain/entities.py::TeamSeasonOverall` | 1 |
| Dropa `team_seasons.overall_cache` + `overall_cache_updated_at` | 1 (Steps 2, 5) |
| `env.py` importa rating entities | 1 (Step 3) |
| migration autogerada + revisão manual + `alembic check` limpo | 1 (Steps 4-6) |
| `TeamSeason` model sem as 2 colunas | 1 (Step 2) |
| `_db_baseline` TRUNCATE + `team_season_overall` | 1 (Step 7) |
| `test_migrations` 17 tabelas + colunas dropadas | 1 (Step 8) |
| `select_starters` (maior games_played, empate menor id, IncompleteRoster) | 2 |
| `IncompleteRoster` com `.missing_roles` | 2 |
| `TeamOverall` + `from_role_overalls` (geral = média 1 casa) | 2 |
| `rating/application/ports.py` sem SQLAlchemy — `TeamSeasonDirectory`, `OverallCacheRepo`, `TeamSeasonRef` | 3 |
| `RatingService.compute` (cohort por role, cohort inclui titular) | 3 |
| `RatingService.get` read-through (staleness `source_watermark >= wm`; cache hit = 0 query de cohort) | 3 |
| `RatingService.recompute` (season / todas; `IncompleteRoster` vira skipped sem abortar) | 3 |
| Exceções `TeamSeasonNotFound`, `SeasonHasNoData` | 3 |
| `_now()` = `datetime.now(timezone.utc)` | 3 |
| `_CALCULATOR` const de módulo | 3 |
| `SqlAlchemyTeamSeasonDirectory` (resolve via join TeamSeason→Season→League; watermark = MAX(created_at)) | 4 |
| `SqlAlchemyOverallCacheRepo` (get + upsert on_conflict_do_update, sem commit) | 4 |
| Joins cross-context por FK explícita | 4 |
| CLI `python -m scripts.recompute_ratings [--season-id N]` | 5 |
| `run(session, season_id)` separado de `main` (testável) | 5 |
| `POST /rating/recompute` (`{season_id}` / `{}`) | 6 |
| `GET /rating/team-seasons/{id}` → `{team_season_id, geral, role_overalls, from_cache}` | 6 |
| GET faz `session.commit()` (read-through escreve) | 6 (Step 1) |
| 404 team_season inexistente; 404 season sem dados; 422 `{missing_roles}` | 6 |
| `main.py` registra `rating.router` | 6 (Step 2) |
| README + CLAUDE.md | 7 |
| `OverallCalculator` / `Overall` / `CohortStats` / `test_overall_calculator.py` intocados | verificado (Task 2 só acrescenta) |
| Critério de pronto (comandos finais) | 1, 5, 6 |

Sem lacunas.

**2. Placeholder scan:** nenhum "TBD"/"TODO"/"add error handling"/"similar to Task N". Todo step de código traz o código real. Os steps "implementação já está no Step 1" (Tasks 5/6) referem-se a arquivos criados no mesmo Task, alguns steps acima — não a outra Task.

**3. Type consistency:**
- `select_starters` retorna `dict[Role, _StarterRow]`; `RatingService.compute` itera `starters.items()` como `(role, starter)` e chama `starter.as_metrics_dict()` — `PlayerSeasonProfile` (o que o repo real devolve) tem `as_metrics_dict()` e `.role`/`.games_played`/`.id`, satisfaz `_StarterRow`. ✓
- `TeamSeasonDirectory.resolve -> TeamSeasonRef | None`; `RatingService` usa `ref.season_id` / `ref.region_id`. ✓
- `OverallCacheRepo.upsert(team_season_id, geral: float, role_overalls: dict[str, float], source_watermark, computed_at)` — a assinatura bate entre ports (Task 3), impl (Task 4), e as chamadas em `RatingService` (Task 3) `{role.value: o.value ...}` (dict[str, float]). ✓
- `OverallCacheRepo.get -> TeamSeasonOverall | None`; `_from_cache(row)` lê `row.role_overalls` (dict), `row.geral`, `row.team_season_id`, `row.source_watermark`. O fake `FakeCache` no teste usa `SimpleNamespace` com os mesmos campos. ✓
- `RatingService.get -> RatedTeam` (`.overall: TeamOverall`, `.from_cache: bool`); router lê `rated.overall.team_season_id`, `rated.overall.geral.value`, `rated.overall.role_overalls.items()`, `rated.from_cache`. ✓
- `recompute -> RecomputeReport` (`.recomputed: int`, `.skipped: list[SkippedTeamSeason]`); router e CLI leem `.recomputed` e `.skipped[].team_season_id`/`.reason`. ✓
- `RecomputeIn.season_id: int | None`; `recompute(body.season_id)` e `directory.team_season_ids(season_id: int | None)`. ✓
- Contagens de teste: Task 1 "60", Task 2 "68", Task 3 "76", Task 4 "86", Task 5 "88", Task 6 "95" — cada Task soma seus testes novos (1 / 8 / 8 / 10 / 2 / 7). Consistente (números exatos a confirmar na execução — os steps mandam rodar e conferir).

Corrigido inline: nenhum item.
