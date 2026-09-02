# Sub-projeto A — Persistência + seed sintético — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Dar ao FF15 uma camada de persistência PostgreSQL e um dataset sintético reprodutível, para o motor de simulação (matemática pura já validada) rodar ponta a ponta contra dados fluindo por um schema real, sem depender do ETL externo.

**Architecture:** Models SQLAlchemy 2.0 *são* as entidades de domínio (não há camada de conversão). Os models são a fonte de verdade do schema; a migration inicial do Alembic é autogerada a partir deles. Postgres roda via `docker-compose`; testes que tocam banco usam uma fixture transacional revertida no teardown e são marcados `@pytest.mark.db`. Repositórios são `Protocol` em `<contexto>/application/ports.py` com implementação SQLAlchemy em `<contexto>/infrastructure/sqlalchemy/`. O seed é um gerador puro (`generate()`, sem banco) separado de um loader (`load(session, data)`).

**Tech Stack:** Python 3.12, SQLAlchemy 2.0, Alembic, PostgreSQL 16, pydantic-settings, numpy, pytest, FastAPI/httpx.

**Spec:** `docs/superpowers/specs/2026-09-02-persistencia-seed-sintetico-design.md`

## Global Constraints

- **Python** `>=3.12`. Todos os comandos rodam de dentro de `backend/` (o `pyproject.toml` fixa `pythonpath = ["."]`).
- **SQLAlchemy 2.0 style**: `DeclarativeBase`, `Mapped[...]`, `mapped_column(...)`. Nunca a API 1.x (`Column` direto na classe, `declarative_base()`).
- **Models = entidades**: as classes ficam em `src/<contexto>/domain/entities.py` e herdam de `src.shared_kernel.database.Base`. Não criar classes ORM paralelas.
- **`__tablename__` e nomes de coluna idênticos** aos de `docs/reference/ff15_schema_v1.sql` (movido para lá na Task 5). Divergência quebra a rastreabilidade com o schema original.
- **Enums PostgreSQL nativos compartilhados**: um único objeto `SAEnum(..., name=..., metadata=Base.metadata)` por tipo, em `src/shared_kernel/sql_types.py` (exceto `objective_type`, local a `competition`). Nunca instanciar `SAEnum(Role, name="role_type")` duas vezes — gera `CREATE TYPE` duplicado.
- **Colunas numéricas de métrica**: `Numeric(p, s, asdecimal=False)` — o domínio e o scipy operam sobre `float`, não `Decimal`.
- **Testes que tocam Postgres**: marcados `@pytest.mark.db` e usam a fixture `db_session`. `pytest -m "not db"` DEVE passar sem Postgres no ar. Os 9 testes unitários atuais NÃO podem quebrar nem ganhar dependência de infra.
- **Dependência nova**: `pydantic-settings>=2.4` em `[project.optional-dependencies]`? Não — em `[project] dependencies` (é runtime). `alembic`, `httpx`, `numpy`, `scipy` já estão.
- **Cada commit** termina com o trailer:
  ```
  Co-Authored-By: Claude Sonnet 5 <noreply@anthropic.com>
  Claude-Session: https://claude.ai/code/session_01RWAVMMg7httT54r91TZgjP
  ```
- **Sem relacionamentos ORM entre bounded contexts.** `relationship()` só dentro do mesmo arquivo `entities.py`. Joins cross-contexto nos repositórios são explícitos via colunas FK.

---

## File Structure

**Criados:**

| Arquivo | Responsabilidade |
|---|---|
| `docker-compose.yml` (raiz do repo) | Serviço `db` = `postgres:16` |
| `backend/src/shared_kernel/config.py` | `Settings` (pydantic-settings), `get_settings()` |
| `backend/src/shared_kernel/database.py` | `Base` declarativa + `naming_convention`, `engine`, `SessionLocal` |
| `backend/src/shared_kernel/sql_types.py` | Objetos `SAEnum` compartilhados (`role_enum`, `data_source_enum`, `match_format_enum`, `side_enum`, `champion_class_enum`) |
| `backend/src/competition/__init__.py` + `domain/__init__.py` + `domain/entities.py` + `application/__init__.py` + `infrastructure/__init__.py` | Novo bounded context das tabelas de partida |
| `backend/src/roster/application/ports.py` | `SeasonRepository`, `RosterRepository` (Protocol) |
| `backend/src/roster/infrastructure/sqlalchemy/season_repository.py` | `SqlAlchemySeasonRepository` |
| `backend/src/roster/infrastructure/sqlalchemy/roster_repository.py` | `SqlAlchemyRosterRepository` |
| `backend/src/performance/application/ports.py` | `PlayerSeasonRepository` (Protocol) |
| `backend/src/performance/infrastructure/sqlalchemy/player_season_repository.py` | `SqlAlchemyPlayerSeasonRepository` |
| `backend/alembic.ini`, `backend/alembic/env.py`, `backend/alembic/script.py.mako`, `backend/alembic/versions/0001_initial.py` | Migrations |
| `backend/scripts/__init__.py`, `backend/scripts/seed/__init__.py` | Pacote de seed |
| `backend/scripts/seed/config.py` | `SeedConfig`, `DEFAULT_CONFIG` |
| `backend/scripts/seed/generate.py` | `SeedData`, `generate(config) -> SeedData` (puro) |
| `backend/scripts/seed/load.py` | `load(session, data)` + reset de sequences |
| `backend/scripts/seed/__main__.py` | `python -m scripts.seed` |
| `backend/interfaces/api/deps.py` | `get_session()` |
| `backend/interfaces/api/routers/__init__.py`, `backend/interfaces/api/routers/roster.py` | `GET /roster/seasons` |
| `backend/tests/conftest.py` | fixtures `engine`, `db_session` |
| `backend/tests/**/…` | testes por task (ver cada uma) |
| `docs/reference/ff15_schema_v1.sql` | schema original (movido de `backend/schema/`) |

**Modificados:**

| Arquivo | Mudança |
|---|---|
| `backend/pyproject.toml` | `+ pydantic-settings`; marker `db` |
| `backend/src/shared_kernel/value_objects.py` | `+ MatchFormat`, `Side`, `ChampionClass` |
| `backend/src/roster/domain/entities.py` | dataclasses → models |
| `backend/src/performance/domain/entities.py` | dataclasses → models; `ChampionPoolEntry` removido |
| `backend/interfaces/api/main.py` | registra `roster.router` |
| `README.md`, `CLAUDE.md` | regra de pureza do domínio; comandos de setup |

Não mudam: `src/rating/**`, `src/simulation/**`, os 9 testes atuais, `.gitignore`.

---

## Task 1: Fundação de infra (config, Base, enums, docker, deps)

**Files:**
- Create: `docker-compose.yml` (raiz), `backend/src/shared_kernel/config.py`, `backend/src/shared_kernel/database.py`, `backend/src/shared_kernel/sql_types.py`
- Modify: `backend/pyproject.toml`, `backend/src/shared_kernel/value_objects.py`
- Test: `backend/tests/shared_kernel/test_config.py`, `backend/tests/shared_kernel/test_sql_types.py`

**Interfaces:**
- Produces:
  - `src.shared_kernel.config.get_settings() -> Settings` com atributo `database_url: str`
  - `src.shared_kernel.database.Base` (`DeclarativeBase` com `metadata` que carrega `naming_convention`)
  - `src.shared_kernel.database.engine`, `src.shared_kernel.database.SessionLocal` (`sessionmaker`)
  - `src.shared_kernel.sql_types.role_enum`, `data_source_enum`, `match_format_enum`, `side_enum`, `champion_class_enum` (objetos `sqlalchemy.Enum`)
  - `src.shared_kernel.value_objects.MatchFormat`, `Side`, `ChampionClass` (`str`/`Enum`)

- [ ] **Step 1: Adicionar dependência e marker no `pyproject.toml`**

Em `[project] dependencies`, adicionar a linha `"pydantic-settings>=2.4",`. Substituir a seção de pytest por:

```toml
[tool.pytest.ini_options]
pythonpath = ["."]
testpaths = ["tests"]
markers = [
    "db: teste que precisa de PostgreSQL no ar (docker compose up -d db)",
]
```

- [ ] **Step 2: `docker-compose.yml` na raiz do repo**

```yaml
services:
  db:
    image: postgres:16
    environment:
      POSTGRES_USER: ff15
      POSTGRES_PASSWORD: ff15
      POSTGRES_DB: ff15
    ports:
      - "5432:5432"
    volumes:
      - ff15_pgdata:/var/lib/postgresql/data

volumes:
  ff15_pgdata:
```

- [ ] **Step 3: `backend/src/shared_kernel/config.py`**

```python
"""Configuração da aplicação — lê do ambiente / .env."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql://ff15:ff15@localhost:5432/ff15"


@lru_cache
def get_settings() -> Settings:
    return Settings()
```

- [ ] **Step 4: `backend/src/shared_kernel/database.py`**

```python
"""Base declarativa e fábrica de sessão do FF15.

Decisão de design: os models SQLAlchemy definidos em cada
`<contexto>/domain/entities.py` SÃO as entidades de domínio. Ver
docs/superpowers/specs/2026-09-02-persistencia-seed-sintetico-design.md.
"""
from sqlalchemy import MetaData, create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from src.shared_kernel.config import get_settings

NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


engine = create_engine(get_settings().database_url, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
```

- [ ] **Step 5: Novos enums em `value_objects.py`**

Adicionar ao fim de `backend/src/shared_kernel/value_objects.py`:

```python
class MatchFormat(str, Enum):
    """Espelha o ENUM match_format do schema."""
    BO1 = "BO1"
    BO3 = "BO3"
    BO5 = "BO5"


class Side(str, Enum):
    """Espelha o ENUM side_type do schema."""
    BLUE = "BLUE"
    RED = "RED"


class ChampionClass(str, Enum):
    """Espelha o ENUM champion_class do schema."""
    TANK = "TANK"
    FIGHTER = "FIGHTER"
    ASSASSIN = "ASSASSIN"
    MAGE = "MAGE"
    MARKSMAN = "MARKSMAN"
    SUPPORT = "SUPPORT"
```

- [ ] **Step 6: `backend/src/shared_kernel/sql_types.py`**

```python
"""Objetos de tipo ENUM PostgreSQL compartilhados entre models.

Um único objeto por tipo, ligado a Base.metadata — evita CREATE TYPE
duplicado quando várias tabelas referenciam o mesmo ENUM.
"""
from sqlalchemy import Enum as SAEnum

from src.shared_kernel.database import Base
from src.shared_kernel.value_objects import (
    ChampionClass,
    DataSource,
    MatchFormat,
    Role,
    Side,
)

role_enum = SAEnum(Role, name="role_type", metadata=Base.metadata)
data_source_enum = SAEnum(DataSource, name="data_source", metadata=Base.metadata)
match_format_enum = SAEnum(MatchFormat, name="match_format", metadata=Base.metadata)
side_enum = SAEnum(Side, name="side_type", metadata=Base.metadata)
champion_class_enum = SAEnum(ChampionClass, name="champion_class", metadata=Base.metadata)
```

- [ ] **Step 7: Escrever os testes**

`backend/tests/shared_kernel/test_config.py`:

```python
from src.shared_kernel.config import Settings


def test_settings_reads_database_url_from_env(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://x:y@host:5432/z")
    s = Settings()
    assert s.database_url == "postgresql://x:y@host:5432/z"


def test_settings_has_default_database_url(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    s = Settings(_env_file=None)
    assert s.database_url.startswith("postgresql://")
```

`backend/tests/shared_kernel/test_sql_types.py`:

```python
from src.shared_kernel import sql_types


def test_shared_enums_have_expected_pg_names():
    assert sql_types.role_enum.name == "role_type"
    assert sql_types.data_source_enum.name == "data_source"
    assert sql_types.match_format_enum.name == "match_format"
    assert sql_types.side_enum.name == "side_type"
    assert sql_types.champion_class_enum.name == "champion_class"


def test_shared_enums_bound_to_base_metadata():
    from src.shared_kernel.database import Base

    assert sql_types.role_enum.metadata is Base.metadata
```

Criar `backend/tests/shared_kernel/__init__.py` vazio.

- [ ] **Step 8: Rodar os testes**

Run: `cd backend && python -m pytest tests/shared_kernel -v`
Expected: 4 PASS.

- [ ] **Step 9: Verificar que a suíte antiga segue verde**

Run: `cd backend && python -m pytest -v`
Expected: 13 PASS (9 antigos + 4 novos), 0 fail.

- [ ] **Step 10: Commit**

```bash
git add docker-compose.yml backend/pyproject.toml backend/src/shared_kernel backend/tests/shared_kernel
git commit -m "feat(infra): config, Base declarativa, enums SQL compartilhados, docker-compose"
```

---

## Task 2: Models do bounded context `roster`

**Files:**
- Modify: `backend/src/roster/domain/entities.py` (reescrita completa)
- Test: `backend/tests/roster/domain/test_entities_mapping.py`

**Interfaces:**
- Consumes: `src.shared_kernel.database.Base`, `src.shared_kernel.sql_types.role_enum`
- Produces (todos em `src.roster.domain.entities`, herdando `Base`):
  - `Region(id, name, code, created_at)` — `__tablename__ = "regions"`
  - `League(id, region_id, name, tier, created_at)` + `.region` relationship — `"leagues"`
  - `Season(id, league_id, year, split_name, patch_start, patch_end, start_date, end_date, created_at)` + `.league` — `"seasons"`
  - `Team(id, name, short_code, region_id, founded_year, created_at)` + `.region` — `"teams"`
  - `TeamSeason(id, team_id, season_id, final_standing, overall_cache, overall_cache_updated_at, created_at)` + `.team`, `.season` — `"team_seasons"`
  - `Player(id, handle, real_name, country, home_region_id, birth_year, primary_role, debut_year, created_at)` — `"players"`

- [ ] **Step 1: Escrever o teste (falha porque entities ainda é dataclass)**

`backend/tests/roster/domain/test_entities_mapping.py`:

```python
from sqlalchemy import inspect

from src.roster.domain import entities as e
from src.shared_kernel.database import Base


def test_all_roster_tables_registered():
    tables = set(Base.metadata.tables)
    assert {"regions", "leagues", "seasons", "teams", "team_seasons", "players"} <= tables


def test_season_columns_and_fk():
    t = e.Season.__table__
    assert t.name == "seasons"
    assert {c.name for c in t.columns} == {
        "id", "league_id", "year", "split_name", "patch_start",
        "patch_end", "start_date", "end_date", "created_at",
    }
    assert any(fk.column.table.name == "leagues" for fk in t.c.league_id.foreign_keys)
    assert t.c.end_date.nullable is True


def test_team_seasons_unique_and_optional_standing():
    t = e.TeamSeason.__table__
    assert t.c.final_standing.nullable is True
    uniques = {tuple(sorted(c.name for c in con.columns))
               for con in t.constraints if con.__class__.__name__ == "UniqueConstraint"}
    assert ("season_id", "team_id") in uniques


def test_player_primary_role_uses_shared_role_enum():
    col = e.Player.__table__.c.primary_role
    assert col.type.name == "role_type"
    assert col.nullable is True


def test_region_relationship_navigable_on_league():
    assert inspect(e.League).relationships.keys() == {"region"}
```

- [ ] **Step 2: Rodar — deve falhar**

Run: `cd backend && python -m pytest tests/roster/domain/test_entities_mapping.py -v`
Expected: FAIL (`AttributeError: type object 'Season' has no attribute '__table__'`).

- [ ] **Step 3: Reescrever `backend/src/roster/domain/entities.py`**

```python
"""Entidades do bounded context 'roster' — estrutura competitiva.

As classes aqui são simultaneamente entidades de domínio e models
SQLAlchemy. Schema original comentado em docs/reference/ff15_schema_v1.sql.
"""
from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    Date,
    DateTime,
    ForeignKey,
    Numeric,
    SmallInteger,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.shared_kernel.database import Base
from src.shared_kernel.sql_types import role_enum
from src.shared_kernel.value_objects import Role


class Region(Base):
    __tablename__ = "regions"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(64))
    code: Mapped[str] = mapped_column(String(8), unique=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class League(Base):
    __tablename__ = "leagues"
    __table_args__ = (UniqueConstraint("region_id", "name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    region_id: Mapped[int] = mapped_column(ForeignKey("regions.id"))
    name: Mapped[str] = mapped_column(String(64))
    tier: Mapped[int] = mapped_column(SmallInteger, server_default="1")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    region: Mapped[Region] = relationship()


class Season(Base):
    __tablename__ = "seasons"
    __table_args__ = (UniqueConstraint("league_id", "year", "split_name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    league_id: Mapped[int] = mapped_column(ForeignKey("leagues.id"))
    year: Mapped[int] = mapped_column(SmallInteger)
    split_name: Mapped[str] = mapped_column(String(32))
    patch_start: Mapped[str] = mapped_column(String(16))
    patch_end: Mapped[str] = mapped_column(String(16))
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    league: Mapped[League] = relationship()


class Team(Base):
    __tablename__ = "teams"
    __table_args__ = (UniqueConstraint("short_code", "region_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(128))
    short_code: Mapped[str] = mapped_column(String(16))
    region_id: Mapped[int] = mapped_column(ForeignKey("regions.id"))
    founded_year: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    region: Mapped[Region] = relationship()


class TeamSeason(Base):
    """Âncora do roster — participação de um time numa season específica."""

    __tablename__ = "team_seasons"
    __table_args__ = (UniqueConstraint("team_id", "season_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"))
    season_id: Mapped[int] = mapped_column(ForeignKey("seasons.id"))
    final_standing: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    overall_cache: Mapped[float | None] = mapped_column(
        Numeric(6, 2, asdecimal=False), nullable=True
    )
    overall_cache_updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    team: Mapped[Team] = relationship()
    season: Mapped[Season] = relationship()


class Player(Base):
    __tablename__ = "players"
    __table_args__ = (UniqueConstraint("handle"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    handle: Mapped[str] = mapped_column(String(64))
    real_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    country: Mapped[str | None] = mapped_column(String(64), nullable=True)
    home_region_id: Mapped[int | None] = mapped_column(
        ForeignKey("regions.id"), nullable=True
    )
    birth_year: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    primary_role: Mapped[Role | None] = mapped_column(role_enum, nullable=True)
    debut_year: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
```

- [ ] **Step 4: Rodar — deve passar**

Run: `cd backend && python -m pytest tests/roster/domain/test_entities_mapping.py -v`
Expected: 5 PASS.

- [ ] **Step 5: Suíte inteira verde**

Run: `cd backend && python -m pytest -q`
Expected: 18 PASS.

- [ ] **Step 6: Commit**

```bash
git add backend/src/roster/domain/entities.py backend/tests/roster/domain
git commit -m "feat(roster): entidades como models SQLAlchemy"
```

---

## Task 3: Models do bounded context `performance`

**Files:**
- Modify: `backend/src/performance/domain/entities.py` (reescrita completa — remove `ChampionPoolEntry`)
- Test: `backend/tests/performance/domain/test_entities_mapping.py`

**Interfaces:**
- Consumes: `Base`, `role_enum`, `data_source_enum`, `champion_class_enum`, FK textuais `players.id` / `team_seasons.id` / `seasons.id` (tabelas de `roster`, resolvidas por estarem na mesma `Base.metadata`)
- Produces (em `src.performance.domain.entities`):
  - `Champion(id, name, primary_class, release_year, created_at)` — `"champions"`
  - `PlayerSeasonProfile(id, player_id, team_season_id, role, games_played, kda, cs_per_min, gold_share, kill_participation, damage_share, vision_score_per_min, consistency_score, source, created_at)` + método `as_metrics_dict() -> dict[str, float]` — `"player_seasons"`
  - `SoloQSnapshot(id, player_id, season_id, snapshot_date, server_region, rank_tier, lp, source, created_at)` — `"player_soloq_snapshots"`
  - `PlayerChampionPoolPro(id, player_season_id, champion_id, games, wins, patch_range)` + `.winrate` property — `"player_champion_pool_pro"`
  - `PlayerChampionPoolSoloq(id, player_soloq_snapshot_id, champion_id, games, wins, mastery_points)` + `.winrate` property — `"player_champion_pool_soloq"`

- [ ] **Step 1: Escrever o teste**

`backend/tests/performance/domain/test_entities_mapping.py`:

```python
from src.performance.domain import entities as e
from src.roster.domain import entities as roster  # garante FK targets registrados
from src.shared_kernel.database import Base


def test_all_performance_tables_registered():
    assert {
        "champions", "player_seasons", "player_soloq_snapshots",
        "player_champion_pool_pro", "player_champion_pool_soloq",
    } <= set(Base.metadata.tables)


def test_player_season_metrics_are_float_not_decimal():
    for name in ("kda", "cs_per_min", "gold_share", "damage_share",
                 "vision_score_per_min", "consistency_score", "kill_participation"):
        col = e.PlayerSeasonProfile.__table__.c[name]
        assert col.type.asdecimal is False, name


def test_player_season_role_and_fks():
    t = e.PlayerSeasonProfile.__table__
    assert t.c.role.type.name == "role_type"
    assert any(fk.column.table.name == "players" for fk in t.c.player_id.foreign_keys)
    assert any(fk.column.table.name == "team_seasons" for fk in t.c.team_season_id.foreign_keys)


def test_as_metrics_dict_shape():
    row = e.PlayerSeasonProfile(
        player_id=1, team_season_id=1, role="MID", games_played=18,
        kda=3.5, cs_per_min=8.0, gold_share=0.22, kill_participation=0.6,
        damage_share=0.24, vision_score_per_min=1.0, consistency_score=70.0,
    )
    d = row.as_metrics_dict()
    assert set(d) == {
        "kda", "cs_per_min", "gold_share", "kill_participation",
        "damage_share", "vision_score_per_min", "consistency_score",
    }
    assert d["kda"] == 3.5


def test_champion_pool_winrate():
    assert e.PlayerChampionPoolPro(games=10, wins=6).winrate == 0.6
    assert e.PlayerChampionPoolPro(games=0, wins=0).winrate == 0.0


def test_champion_pool_pro_unique():
    t = e.PlayerChampionPoolPro.__table__
    uniques = {tuple(sorted(c.name for c in con.columns))
               for con in t.constraints if con.__class__.__name__ == "UniqueConstraint"}
    assert ("champion_id", "player_season_id") in uniques


def test_champion_pool_entry_removed():
    assert not hasattr(e, "ChampionPoolEntry")
```

Criar `backend/tests/performance/domain/__init__.py` vazio.

- [ ] **Step 2: Rodar — deve falhar**

Run: `cd backend && python -m pytest tests/performance/domain/test_entities_mapping.py -v`
Expected: FAIL.

- [ ] **Step 3: Reescrever `backend/src/performance/domain/entities.py`**

```python
"""Entidades do bounded context 'performance' — estatísticas e champion pool.

Perfil PRO (`PlayerSeasonProfile`) e perfil SOLO QUEUE (`SoloQSnapshot`) são
sinais distintos do mesmo jogador. Schema em docs/reference/ff15_schema_v1.sql.
"""
from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    SmallInteger,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from src.shared_kernel.database import Base
from src.shared_kernel.sql_types import champion_class_enum, data_source_enum, role_enum
from src.shared_kernel.value_objects import ChampionClass, DataSource, Role


class Champion(Base):
    __tablename__ = "champions"
    __table_args__ = (UniqueConstraint("name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(64))
    primary_class: Mapped[ChampionClass] = mapped_column(champion_class_enum)
    release_year: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class PlayerSeasonProfile(Base):
    """Perfil PRO — uma linha por jogador por passagem num time numa season."""

    __tablename__ = "player_seasons"
    __table_args__ = (UniqueConstraint("player_id", "team_season_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"))
    team_season_id: Mapped[int] = mapped_column(ForeignKey("team_seasons.id"))
    role: Mapped[Role] = mapped_column(role_enum)
    games_played: Mapped[int] = mapped_column(SmallInteger, server_default="0")
    kda: Mapped[float] = mapped_column(Numeric(5, 2, asdecimal=False))
    cs_per_min: Mapped[float] = mapped_column(Numeric(4, 2, asdecimal=False))
    gold_share: Mapped[float] = mapped_column(Numeric(5, 4, asdecimal=False))
    kill_participation: Mapped[float] = mapped_column(Numeric(5, 4, asdecimal=False))
    damage_share: Mapped[float] = mapped_column(Numeric(5, 4, asdecimal=False))
    vision_score_per_min: Mapped[float] = mapped_column(Numeric(4, 2, asdecimal=False))
    consistency_score: Mapped[float] = mapped_column(Numeric(5, 2, asdecimal=False))
    source: Mapped[DataSource] = mapped_column(
        data_source_enum, server_default=DataSource.LEAGUEPEDIA.value
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    def as_metrics_dict(self) -> dict[str, float]:
        """Formato esperado por OverallCalculator.compute()."""
        return {
            "kda": self.kda,
            "cs_per_min": self.cs_per_min,
            "gold_share": self.gold_share,
            "kill_participation": self.kill_participation,
            "damage_share": self.damage_share,
            "vision_score_per_min": self.vision_score_per_min,
            "consistency_score": self.consistency_score,
        }


class SoloQSnapshot(Base):
    """Perfil SOLO QUEUE — snapshot datado, granularidade distinta do pro."""

    __tablename__ = "player_soloq_snapshots"

    id: Mapped[int] = mapped_column(primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"))
    season_id: Mapped[int | None] = mapped_column(ForeignKey("seasons.id"), nullable=True)
    snapshot_date: Mapped[date] = mapped_column(Date)
    server_region: Mapped[str] = mapped_column(String(8))
    rank_tier: Mapped[str | None] = mapped_column(String(32), nullable=True)
    lp: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source: Mapped[DataSource] = mapped_column(
        data_source_enum, server_default=DataSource.RIOT_API.value
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class PlayerChampionPoolPro(Base):
    __tablename__ = "player_champion_pool_pro"
    __table_args__ = (UniqueConstraint("player_season_id", "champion_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    player_season_id: Mapped[int] = mapped_column(ForeignKey("player_seasons.id"))
    champion_id: Mapped[int] = mapped_column(ForeignKey("champions.id"))
    games: Mapped[int] = mapped_column(SmallInteger, server_default="0")
    wins: Mapped[int] = mapped_column(SmallInteger, server_default="0")
    patch_range: Mapped[str | None] = mapped_column(String(32), nullable=True)

    @property
    def winrate(self) -> float:
        return self.wins / self.games if self.games else 0.0


class PlayerChampionPoolSoloq(Base):
    __tablename__ = "player_champion_pool_soloq"
    __table_args__ = (UniqueConstraint("player_soloq_snapshot_id", "champion_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    player_soloq_snapshot_id: Mapped[int] = mapped_column(
        ForeignKey("player_soloq_snapshots.id")
    )
    champion_id: Mapped[int] = mapped_column(ForeignKey("champions.id"))
    games: Mapped[int] = mapped_column(SmallInteger, server_default="0")
    wins: Mapped[int] = mapped_column(SmallInteger, server_default="0")
    mastery_points: Mapped[int | None] = mapped_column(Integer, nullable=True)

    @property
    def winrate(self) -> float:
        return self.wins / self.games if self.games else 0.0
```

- [ ] **Step 4: Rodar — deve passar**

Run: `cd backend && python -m pytest tests/performance/domain/test_entities_mapping.py -v`
Expected: 7 PASS.

- [ ] **Step 5: Suíte inteira**

Run: `cd backend && python -m pytest -q`
Expected: 25 PASS.

- [ ] **Step 6: Commit**

```bash
git add backend/src/performance/domain/entities.py backend/tests/performance/domain
git commit -m "feat(performance): entidades como models; remove ChampionPoolEntry"
```

---

## Task 4: Bounded context `competition` (tabelas de partida)

**Files:**
- Create: `backend/src/competition/__init__.py`, `backend/src/competition/domain/__init__.py`, `backend/src/competition/domain/entities.py`, `backend/src/competition/application/__init__.py`, `backend/src/competition/infrastructure/__init__.py`
- Test: `backend/tests/competition/__init__.py`, `backend/tests/competition/domain/__init__.py`, `backend/tests/competition/domain/test_entities_mapping.py`

**Interfaces:**
- Consumes: `Base`, `role_enum`, `side_enum`, `match_format_enum`; FK textuais `seasons.id`, `team_seasons.id`, `games.id`, `matches.id`, `players.id`, `champions.id`
- Produces (em `src.competition.domain.entities`):
  - `ObjectiveType` (`str`/`Enum`: DRAGON, HERALD, VOID_GRUB, BARON, TOWER) + `objective_type_enum` (`SAEnum`, `name="objective_type"`, ligado a `Base.metadata`)
  - `Match` — `"matches"`, com `CheckConstraint` `team_season_home_id <> team_season_away_id`
  - `Game` — `"games"`, unique `(match_id, game_number)`
  - `GamePlayerStats` — `"game_player_stats"`, unique `(game_id, player_id)`
  - `GamePlayerTimelineSnapshot` — `"game_player_timeline_snapshots"`, unique `(game_id, player_id, minute_mark)`
  - `GameObjective` — `"game_objectives"`

- [ ] **Step 1: Escrever o teste**

`backend/tests/competition/domain/test_entities_mapping.py`:

```python
from src.competition.domain import entities as e
from src.performance.domain import entities as perf  # FK targets
from src.roster.domain import entities as roster     # FK targets
from src.shared_kernel.database import Base


def test_all_competition_tables_registered():
    assert {
        "matches", "games", "game_player_stats",
        "game_player_timeline_snapshots", "game_objectives",
    } <= set(Base.metadata.tables)


def test_match_has_distinct_team_check():
    checks = [c for c in e.Match.__table__.constraints
              if c.__class__.__name__ == "CheckConstraint"]
    assert any("team_season_home_id" in str(c.sqltext) for c in checks)


def test_game_unique_match_number():
    t = e.Game.__table__
    uniques = {tuple(sorted(c.name for c in con.columns))
               for con in t.constraints if con.__class__.__name__ == "UniqueConstraint"}
    assert ("game_number", "match_id") in uniques


def test_objective_type_enum_name():
    assert e.objective_type_enum.name == "objective_type"
    assert e.GameObjective.__table__.c.objective_type.type.name == "objective_type"


def test_game_player_stats_side_enum():
    assert e.GamePlayerStats.__table__.c.side.type.name == "side_type"
```

- [ ] **Step 2: Rodar — deve falhar**

Run: `cd backend && python -m pytest tests/competition/domain/test_entities_mapping.py -v`
Expected: FAIL (`ModuleNotFoundError: src.competition`).

- [ ] **Step 3: Criar os `__init__.py` do pacote**

Criar vazios: `backend/src/competition/__init__.py`, `backend/src/competition/domain/__init__.py`, `backend/src/competition/application/__init__.py`, `backend/src/competition/infrastructure/__init__.py`.

- [ ] **Step 4: `backend/src/competition/domain/entities.py`**

```python
"""Entidades do bounded context 'competition' — séries, jogos e eventos.

`matches` é a série (Bo1/Bo3/Bo5); cada `game` carrega seu próprio patch/lado.
Timeline e objetivos suportam o carry-over de estado (fatores v2).
Schema em docs/reference/ff15_schema_v1.sql.
"""
from __future__ import annotations

from datetime import date, datetime
from enum import Enum

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Integer,
    SmallInteger,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from src.shared_kernel.database import Base
from src.shared_kernel.sql_types import match_format_enum, role_enum, side_enum
from src.shared_kernel.value_objects import MatchFormat, Role, Side


class ObjectiveType(str, Enum):
    """Espelha o ENUM objective_type do schema."""
    DRAGON = "DRAGON"
    HERALD = "HERALD"
    VOID_GRUB = "VOID_GRUB"
    BARON = "BARON"
    TOWER = "TOWER"


objective_type_enum = SAEnum(ObjectiveType, name="objective_type", metadata=Base.metadata)


class Match(Base):
    __tablename__ = "matches"
    __table_args__ = (
        CheckConstraint(
            "team_season_home_id <> team_season_away_id", name="teams_differ"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    season_id: Mapped[int] = mapped_column(ForeignKey("seasons.id"))
    team_season_home_id: Mapped[int] = mapped_column(ForeignKey("team_seasons.id"))
    team_season_away_id: Mapped[int] = mapped_column(ForeignKey("team_seasons.id"))
    match_date: Mapped[date] = mapped_column(Date)
    format: Mapped[MatchFormat] = mapped_column(
        match_format_enum, server_default=MatchFormat.BO3.value
    )
    winner_team_season_id: Mapped[int | None] = mapped_column(
        ForeignKey("team_seasons.id"), nullable=True
    )
    is_simulated: Mapped[bool] = mapped_column(Boolean, server_default="false")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class Game(Base):
    __tablename__ = "games"
    __table_args__ = (UniqueConstraint("match_id", "game_number"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    match_id: Mapped[int] = mapped_column(ForeignKey("matches.id"))
    game_number: Mapped[int] = mapped_column(SmallInteger)
    patch: Mapped[str] = mapped_column(String(16))
    duration_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    blue_side_team_season_id: Mapped[int] = mapped_column(ForeignKey("team_seasons.id"))
    winner_team_season_id: Mapped[int | None] = mapped_column(
        ForeignKey("team_seasons.id"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class GamePlayerStats(Base):
    __tablename__ = "game_player_stats"
    __table_args__ = (UniqueConstraint("game_id", "player_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    game_id: Mapped[int] = mapped_column(ForeignKey("games.id"))
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"))
    champion_id: Mapped[int] = mapped_column(ForeignKey("champions.id"))
    role: Mapped[Role] = mapped_column(role_enum)
    side: Mapped[Side] = mapped_column(side_enum)
    kills: Mapped[int] = mapped_column(SmallInteger, server_default="0")
    deaths: Mapped[int] = mapped_column(SmallInteger, server_default="0")
    assists: Mapped[int] = mapped_column(SmallInteger, server_default="0")
    cs: Mapped[int] = mapped_column(SmallInteger, server_default="0")
    gold: Mapped[int] = mapped_column(Integer, server_default="0")
    damage_dealt: Mapped[int] = mapped_column(Integer, server_default="0")
    vision_score: Mapped[int] = mapped_column(SmallInteger, server_default="0")


class GamePlayerTimelineSnapshot(Base):
    __tablename__ = "game_player_timeline_snapshots"
    __table_args__ = (UniqueConstraint("game_id", "player_id", "minute_mark"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    game_id: Mapped[int] = mapped_column(ForeignKey("games.id"))
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"))
    minute_mark: Mapped[int] = mapped_column(SmallInteger)
    gold: Mapped[int] = mapped_column(Integer)
    xp: Mapped[int] = mapped_column(Integer)
    cs: Mapped[int] = mapped_column(SmallInteger)


class GameObjective(Base):
    __tablename__ = "game_objectives"

    id: Mapped[int] = mapped_column(primary_key=True)
    game_id: Mapped[int] = mapped_column(ForeignKey("games.id"))
    objective_type: Mapped[ObjectiveType] = mapped_column(objective_type_enum)
    team_season_id: Mapped[int] = mapped_column(ForeignKey("team_seasons.id"))
    game_time_seconds: Mapped[int] = mapped_column(Integer)
    side_at_time: Mapped[Side] = mapped_column(side_enum)
```

- [ ] **Step 5: Rodar — deve passar**

Run: `cd backend && python -m pytest tests/competition/domain/test_entities_mapping.py -v`
Expected: 5 PASS.

- [ ] **Step 6: Suíte inteira**

Run: `cd backend && python -m pytest -q`
Expected: 30 PASS.

- [ ] **Step 7: Commit**

```bash
git add backend/src/competition backend/tests/competition
git commit -m "feat(competition): novo bounded context com models de partida"
```

---

## Task 5: Alembic + migration inicial + mover schema para docs/reference

**Files:**
- Create: `backend/alembic.ini`, `backend/alembic/env.py`, `backend/alembic/script.py.mako`, `backend/alembic/versions/0001_initial.py`, `backend/alembic/README`
- Move: `backend/schema/ff15_schema_v1.sql` → `docs/reference/ff15_schema_v1.sql` (e remover a pasta `backend/schema/` se ficar vazia)
- Test: `backend/tests/test_migrations.py`

**Interfaces:**
- Consumes: todos os models das Tasks 2–4
- Produces: um banco com 16 tabelas + 6 ENUMs após `alembic upgrade head`; `alembic check` sem diferenças

- [ ] **Step 1: Pré-requisito — subir o Postgres**

Run: `docker compose up -d db`
Run (aguarda o healthcheck básico): `docker compose exec db pg_isready -U ff15`
Expected: `accepting connections`.

- [ ] **Step 2: `alembic init`**

Run: `cd backend && python -m alembic init alembic`
Isso cria `alembic.ini`, `alembic/env.py`, `alembic/script.py.mako`, `alembic/versions/`, `alembic/README`.

- [ ] **Step 3: Editar `backend/alembic.ini`**

Na seção `[alembic]`, garantir `script_location = alembic` e deixar `sqlalchemy.url` vazio:

```ini
sqlalchemy.url =
```

(A URL é resolvida em `env.py`.)

- [ ] **Step 4: Substituir `backend/alembic/env.py`**

```python
"""Ambiente Alembic — metadata vem dos models; URL vem de Settings."""
from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from src.shared_kernel.config import get_settings
from src.shared_kernel.database import Base

# Importar todos os módulos de models registra as tabelas em Base.metadata.
import src.roster.domain.entities  # noqa: F401,E402
import src.performance.domain.entities  # noqa: F401,E402
import src.competition.domain.entities  # noqa: F401,E402

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

config.set_main_option("sqlalchemy.url", get_settings().database_url)
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
        compare_type=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
```

- [ ] **Step 5: Autogerar a migration inicial**

Run: `cd backend && python -m alembic revision --autogenerate -m "initial schema" --rev-id 0001`
Expected: cria `alembic/versions/0001_initial.py`.

- [ ] **Step 6: Revisar `0001_initial.py` à mão contra `backend/schema/ff15_schema_v1.sql`**

Conferir e ajustar se necessário:
1. As 16 tabelas presentes: `regions, leagues, seasons, teams, team_seasons, players, champions, player_seasons, player_soloq_snapshots, player_champion_pool_pro, player_champion_pool_soloq, matches, games, game_player_stats, game_player_timeline_snapshots, game_objectives`.
2. Os 6 ENUMs criados: `role_type, data_source, match_format, side_type, champion_class, objective_type`.
3. O `CheckConstraint` `teams_differ` em `matches`.
4. Índices de apoio do schema original — **adicionar manualmente** os que o autogenerate não infere (só cobre os implícitos de FK/unique). Acrescentar no fim do `upgrade()`:

```python
    op.create_index("idx_team_seasons_season", "team_seasons", ["season_id"])
    op.create_index("idx_player_seasons_team_season", "player_seasons", ["team_season_id"])
    op.create_index("idx_player_seasons_player", "player_seasons", ["player_id"])
    op.create_index(
        "idx_soloq_snapshots_player_date",
        "player_soloq_snapshots",
        ["player_id", "snapshot_date"],
        postgresql_ops={"snapshot_date": "DESC"},
    )
    op.create_index("idx_matches_season", "matches", ["season_id"])
    op.create_index("idx_games_match", "games", ["match_id"])
    op.create_index("idx_game_player_stats_player", "game_player_stats", ["player_id"])
    op.create_index(
        "idx_champion_pool_pro_player_season",
        "player_champion_pool_pro",
        ["player_season_id"],
    )
    op.create_index(
        "idx_timeline_snapshots_game_player",
        "game_player_timeline_snapshots",
        ["game_id", "player_id"],
    )
    op.create_index(
        "idx_game_objectives_team_season", "game_objectives", ["team_season_id"]
    )
    op.create_index("idx_players_home_region", "players", ["home_region_id"])
```

E o espelho no início de `downgrade()` (`op.drop_index(...)` para cada, em ordem inversa).

- [ ] **Step 7: Aplicar e conferir**

Run: `cd backend && python -m alembic upgrade head`
Run: `docker compose exec db psql -U ff15 -c "\dt"`
Expected: 16 tabelas + `alembic_version`.
Run: `docker compose exec db psql -U ff15 -c "\dT"`
Expected: 6 tipos ENUM.

- [ ] **Step 8: Confirmar que os models não divergem da migration**

Run: `cd backend && python -m alembic check`
Expected: `No new upgrade operations detected.`
Se acusar diferença, ajustar `0001_initial.py` (ou o model, se a divergência for um erro real) até `alembic check` passar limpo.

- [ ] **Step 9: Mover o schema original**

```bash
mkdir -p docs/reference
git mv backend/schema/ff15_schema_v1.sql docs/reference/ff15_schema_v1.sql
```

Adicionar no topo de `docs/reference/ff15_schema_v1.sql` um comentário:

```sql
-- NOTA: este arquivo é REFERÊNCIA HISTÓRICA. A fonte de verdade do schema
-- agora são os models SQLAlchemy em backend/src/**/domain/entities.py,
-- materializados via backend/alembic/versions/.
```

- [ ] **Step 10: Escrever o teste de migration**

`backend/tests/test_migrations.py`:

```python
import pytest
from sqlalchemy import inspect

pytestmark = pytest.mark.db

EXPECTED_TABLES = {
    "regions", "leagues", "seasons", "teams", "team_seasons", "players",
    "champions", "player_seasons", "player_soloq_snapshots",
    "player_champion_pool_pro", "player_champion_pool_soloq",
    "matches", "games", "game_player_stats",
    "game_player_timeline_snapshots", "game_objectives",
}


def test_upgrade_creates_every_table():
    from src.shared_kernel.database import engine

    tables = set(inspect(engine).get_table_names())
    assert EXPECTED_TABLES <= tables, EXPECTED_TABLES - tables


def test_expected_enums_exist():
    from sqlalchemy import text

    from src.shared_kernel.database import engine

    with engine.connect() as conn:
        rows = conn.execute(text("SELECT typname FROM pg_type WHERE typtype = 'e'"))
        names = {r[0] for r in rows}
    assert {
        "role_type", "data_source", "match_format",
        "side_type", "champion_class", "objective_type",
    } <= names
```

Criar `backend/tests/__init__.py` já existe; garantir que existe.

- [ ] **Step 11: Rodar o teste (Postgres já migrado no Step 7)**

Run: `cd backend && python -m pytest tests/test_migrations.py -v`
Expected: 2 PASS.

- [ ] **Step 12: `pytest -m "not db"` continua verde**

Run: `cd backend && python -m pytest -m "not db" -q`
Expected: 30 PASS (nenhum toca banco).

- [ ] **Step 13: Commit**

```bash
git add backend/alembic.ini backend/alembic backend/tests/test_migrations.py docs/reference/ff15_schema_v1.sql
git rm -r --cached backend/schema 2>/dev/null || true
git add -A backend/schema
git commit -m "feat(db): setup Alembic + migration inicial; schema vira referência"
```

---

## Task 6: Fixtures de teste transacionais (`conftest.py`)

**Files:**
- Create: `backend/tests/conftest.py`
- Test: `backend/tests/infra/test_db_session_fixture.py`

**Interfaces:**
- Consumes: `src.shared_kernel.database.engine`
- Produces:
  - fixture `db_session` (escopo de função) → `sqlalchemy.orm.Session` num savepoint revertido no teardown; faz `pytest.skip` se o Postgres não responder
  - constante de módulo `PG_AVAILABLE: bool`

- [ ] **Step 1: Escrever o teste de isolamento**

`backend/tests/infra/test_db_session_fixture.py`:

```python
import pytest

pytestmark = pytest.mark.db


def test_insert_is_visible_within_same_test(db_session):
    from src.roster.domain.entities import Region

    db_session.add(Region(name="Testland", code="TST"))
    db_session.flush()
    assert db_session.query(Region).filter_by(code="TST").count() == 1


def test_previous_insert_was_rolled_back(db_session):
    from src.roster.domain.entities import Region

    assert db_session.query(Region).filter_by(code="TST").count() == 0
```

Criar `backend/tests/infra/__init__.py` vazio.

- [ ] **Step 2: Rodar — deve falhar (sem fixture `db_session`)**

Run: `cd backend && python -m pytest tests/infra/test_db_session_fixture.py -v`
Expected: ERROR (`fixture 'db_session' not found`).

- [ ] **Step 3: `backend/tests/conftest.py`**

```python
"""Fixtures compartilhadas — banco transacional para testes @pytest.mark.db."""
import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from src.shared_kernel.database import engine


def _pg_available() -> bool:
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


PG_AVAILABLE = _pg_available()

_SKIP_REASON = (
    "PostgreSQL indisponível. Rode: docker compose up -d db "
    "&& (cd backend && python -m alembic upgrade head)"
)


@pytest.fixture
def db_session() -> Session:
    if not PG_AVAILABLE:
        pytest.skip(_SKIP_REASON)

    connection = engine.connect()
    trans = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        trans.rollback()
        connection.close()
```

- [ ] **Step 4: Rodar — deve passar (com Postgres migrado no ar)**

Run: `cd backend && python -m pytest tests/infra/test_db_session_fixture.py -v`
Expected: 2 PASS.

- [ ] **Step 5: Sem Postgres, os testes `db` são pulados (não falham)**

Run: `cd backend && python -m pytest -m "not db" -q`
Expected: 30 PASS.
(Opcional, se der pra parar o banco: `docker compose stop db && python -m pytest -q` → os `db` aparecem como SKIPPED, 0 fail; depois `docker compose start db`.)

- [ ] **Step 6: Commit**

```bash
git add backend/tests/conftest.py backend/tests/infra
git commit -m "test(infra): fixture db_session transacional com skip sem Postgres"
```

---

## Task 7: Repositórios do contexto `roster`

**Files:**
- Create: `backend/src/roster/application/ports.py`, `backend/src/roster/infrastructure/sqlalchemy/season_repository.py`, `backend/src/roster/infrastructure/sqlalchemy/roster_repository.py`
- Test: `backend/tests/roster/infrastructure/test_season_repository.py`, `backend/tests/roster/infrastructure/test_roster_repository.py`

**Interfaces:**
- Consumes: `db_session`, models de `roster` e `performance`
- Produces:
  - `src.roster.application.ports.SeasonRepository` (Protocol): `list_all() -> list[Season]`, `get(season_id: int) -> Season | None`
  - `src.roster.application.ports.RosterRepository` (Protocol): `team_seasons_for_season(season_id: int) -> list[TeamSeason]`, `players_for_team_season(team_season_id: int) -> list[Player]`
  - `src.roster.infrastructure.sqlalchemy.season_repository.SqlAlchemySeasonRepository(session: Session)`
  - `src.roster.infrastructure.sqlalchemy.roster_repository.SqlAlchemyRosterRepository(session: Session)`

- [ ] **Step 1: `backend/src/roster/application/ports.py`**

```python
"""Portas (interfaces) do bounded context 'roster'."""
from __future__ import annotations

from typing import Protocol, runtime_checkable

from src.roster.domain.entities import Player, Season, TeamSeason


@runtime_checkable
class SeasonRepository(Protocol):
    def list_all(self) -> list[Season]: ...
    def get(self, season_id: int) -> Season | None: ...


@runtime_checkable
class RosterRepository(Protocol):
    def team_seasons_for_season(self, season_id: int) -> list[TeamSeason]: ...
    def players_for_team_season(self, team_season_id: int) -> list[Player]: ...
```

- [ ] **Step 2: Escrever o teste de `SeasonRepository`**

`backend/tests/roster/infrastructure/test_season_repository.py`:

```python
import pytest

from src.roster.application.ports import SeasonRepository
from src.roster.domain.entities import League, Region, Season
from src.roster.infrastructure.sqlalchemy.season_repository import (
    SqlAlchemySeasonRepository,
)

pytestmark = pytest.mark.db


@pytest.fixture
def season_id(db_session) -> int:
    region = Region(name="Korea", code="KR")
    db_session.add(region)
    db_session.flush()
    league = League(region_id=region.id, name="LCK", tier=1)
    db_session.add(league)
    db_session.flush()
    season = Season(
        league_id=league.id, year=2024, split_name="Spring",
        patch_start="14.1", patch_end="14.8", start_date=__import__("datetime").date(2024, 1, 15),
    )
    db_session.add(season)
    db_session.flush()
    return season.id


def test_repository_satisfies_protocol(db_session):
    assert isinstance(SqlAlchemySeasonRepository(db_session), SeasonRepository)


def test_list_all_returns_seasons(db_session, season_id):
    repo = SqlAlchemySeasonRepository(db_session)
    seasons = repo.list_all()
    assert [s.id for s in seasons] == [season_id]
    assert seasons[0].league.region.code == "KR"


def test_get_returns_none_for_missing(db_session):
    assert SqlAlchemySeasonRepository(db_session).get(999999) is None
```

Criar `backend/tests/roster/infrastructure/__init__.py` vazio.

- [ ] **Step 3: Rodar — deve falhar**

Run: `cd backend && python -m pytest tests/roster/infrastructure/test_season_repository.py -v`
Expected: FAIL (`ModuleNotFoundError` no import do repositório).

- [ ] **Step 4: `backend/src/roster/infrastructure/sqlalchemy/season_repository.py`**

```python
"""Implementação SQLAlchemy de SeasonRepository."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.roster.domain.entities import Season


class SqlAlchemySeasonRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_all(self) -> list[Season]:
        return list(self._session.scalars(select(Season).order_by(Season.id)))

    def get(self, season_id: int) -> Season | None:
        return self._session.get(Season, season_id)
```

- [ ] **Step 5: Rodar — deve passar**

Run: `cd backend && python -m pytest tests/roster/infrastructure/test_season_repository.py -v`
Expected: 3 PASS.

- [ ] **Step 6: Escrever o teste de `RosterRepository`**

`backend/tests/roster/infrastructure/test_roster_repository.py`:

```python
import datetime as dt

import pytest

from src.roster.application.ports import RosterRepository
from src.roster.domain.entities import League, Player, Region, Season, Team, TeamSeason
from src.roster.infrastructure.sqlalchemy.roster_repository import (
    SqlAlchemyRosterRepository,
)

pytestmark = pytest.mark.db


@pytest.fixture
def scenario(db_session):
    kr = Region(name="Korea", code="KR")
    db_session.add(kr)
    db_session.flush()
    league = League(region_id=kr.id, name="LCK", tier=1)
    db_session.add(league)
    db_session.flush()
    season = Season(
        league_id=league.id, year=2024, split_name="Spring",
        patch_start="14.1", patch_end="14.8", start_date=dt.date(2024, 1, 15),
    )
    team = Team(name="T1", short_code="T1", region_id=kr.id)
    db_session.add_all([season, team])
    db_session.flush()
    ts = TeamSeason(team_id=team.id, season_id=season.id)
    db_session.add(ts)
    db_session.flush()
    players = [Player(handle=f"p{i}", country="KR", home_region_id=kr.id) for i in range(5)]
    db_session.add_all(players)
    db_session.flush()
    # liga jogadores ao team_season via player_seasons
    from src.performance.domain.entities import PlayerSeasonProfile

    for i, p in enumerate(players):
        db_session.add(PlayerSeasonProfile(
            player_id=p.id, team_season_id=ts.id, role="MID", games_played=18,
            kda=3.0, cs_per_min=8.0, gold_share=0.2, kill_participation=0.6,
            damage_share=0.2, vision_score_per_min=1.0, consistency_score=70.0,
        ))
    db_session.flush()
    return {"season_id": season.id, "team_season_id": ts.id, "player_ids": [p.id for p in players]}


def test_satisfies_protocol(db_session):
    assert isinstance(SqlAlchemyRosterRepository(db_session), RosterRepository)


def test_team_seasons_for_season(db_session, scenario):
    repo = SqlAlchemyRosterRepository(db_session)
    result = repo.team_seasons_for_season(scenario["season_id"])
    assert [ts.id for ts in result] == [scenario["team_season_id"]]


def test_players_for_team_season(db_session, scenario):
    repo = SqlAlchemyRosterRepository(db_session)
    players = repo.players_for_team_season(scenario["team_season_id"])
    assert sorted(p.id for p in players) == sorted(scenario["player_ids"])
```

- [ ] **Step 7: Rodar — deve falhar**

Run: `cd backend && python -m pytest tests/roster/infrastructure/test_roster_repository.py -v`
Expected: FAIL (import do repositório).

- [ ] **Step 8: `backend/src/roster/infrastructure/sqlalchemy/roster_repository.py`**

```python
"""Implementação SQLAlchemy de RosterRepository."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.performance.domain.entities import PlayerSeasonProfile
from src.roster.domain.entities import Player, TeamSeason


class SqlAlchemyRosterRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def team_seasons_for_season(self, season_id: int) -> list[TeamSeason]:
        stmt = (
            select(TeamSeason)
            .where(TeamSeason.season_id == season_id)
            .order_by(TeamSeason.id)
        )
        return list(self._session.scalars(stmt))

    def players_for_team_season(self, team_season_id: int) -> list[Player]:
        stmt = (
            select(Player)
            .join(PlayerSeasonProfile, PlayerSeasonProfile.player_id == Player.id)
            .where(PlayerSeasonProfile.team_season_id == team_season_id)
            .order_by(Player.id)
        )
        return list(self._session.scalars(stmt))
```

- [ ] **Step 9: Rodar — deve passar**

Run: `cd backend && python -m pytest tests/roster/infrastructure -v`
Expected: 6 PASS.

- [ ] **Step 10: Suíte inteira**

Run: `cd backend && python -m pytest -q`
Expected: 41 PASS (30 + 2 migration + 2 fixture + 6 repo; ajustar contagem conforme o real).

- [ ] **Step 11: Commit**

```bash
git add backend/src/roster/application backend/src/roster/infrastructure backend/tests/roster/infrastructure
git commit -m "feat(roster): portas e repositórios SQLAlchemy (Season, Roster)"
```

---

## Task 8: Repositório `PlayerSeasonRepository` (contexto `performance`)

**Files:**
- Create: `backend/src/performance/application/ports.py`, `backend/src/performance/infrastructure/sqlalchemy/player_season_repository.py`
- Test: `backend/tests/performance/infrastructure/test_player_season_repository.py`

**Interfaces:**
- Consumes: `db_session`, models de `roster` e `performance`, `src.shared_kernel.value_objects.Role`
- Produces:
  - `src.performance.application.ports.PlayerSeasonRepository` (Protocol): `list_for_cohort(role: Role, season_id: int, region_id: int) -> list[PlayerSeasonProfile]`, `list_for_team_season(team_season_id: int) -> list[PlayerSeasonProfile]`
  - `src.performance.infrastructure.sqlalchemy.player_season_repository.SqlAlchemyPlayerSeasonRepository(session: Session)`

- [ ] **Step 1: `backend/src/performance/application/ports.py`**

```python
"""Portas do bounded context 'performance'."""
from __future__ import annotations

from typing import Protocol, runtime_checkable

from src.performance.domain.entities import PlayerSeasonProfile
from src.shared_kernel.value_objects import Role


@runtime_checkable
class PlayerSeasonRepository(Protocol):
    def list_for_cohort(
        self, role: Role, season_id: int, region_id: int
    ) -> list[PlayerSeasonProfile]: ...

    def list_for_team_season(
        self, team_season_id: int
    ) -> list[PlayerSeasonProfile]: ...
```

- [ ] **Step 2: Escrever o teste**

`backend/tests/performance/infrastructure/test_player_season_repository.py`:

```python
import datetime as dt

import pytest

from src.performance.application.ports import PlayerSeasonRepository
from src.performance.domain.entities import PlayerSeasonProfile
from src.performance.infrastructure.sqlalchemy.player_season_repository import (
    SqlAlchemyPlayerSeasonRepository,
)
from src.roster.domain.entities import League, Player, Region, Season, Team, TeamSeason
from src.shared_kernel.value_objects import Role

pytestmark = pytest.mark.db


def _metrics(**over):
    base = dict(
        kda=3.0, cs_per_min=8.0, gold_share=0.2, kill_participation=0.6,
        damage_share=0.2, vision_score_per_min=1.0, consistency_score=70.0,
    )
    base.update(over)
    return base


@pytest.fixture
def two_regions(db_session):
    """KR e EU, cada uma com 1 season, 1 time, 1 MID + 1 TOP."""
    out = {}
    for code, year in (("KR", 2024), ("EU", 2024)):
        region = Region(name=code, code=code)
        db_session.add(region)
        db_session.flush()
        league = League(region_id=region.id, name=f"{code}L", tier=1)
        db_session.add(league)
        db_session.flush()
        season = Season(
            league_id=league.id, year=year, split_name="Spring",
            patch_start="14.1", patch_end="14.8", start_date=dt.date(year, 1, 15),
        )
        team = Team(name=f"{code}T", short_code=code, region_id=region.id)
        db_session.add_all([season, team])
        db_session.flush()
        ts = TeamSeason(team_id=team.id, season_id=season.id)
        db_session.add(ts)
        db_session.flush()
        for role in (Role.MID, Role.TOP):
            p = Player(handle=f"{code}_{role.value}", home_region_id=region.id)
            db_session.add(p)
            db_session.flush()
            db_session.add(PlayerSeasonProfile(
                player_id=p.id, team_season_id=ts.id, role=role, games_played=18,
                **_metrics(),
            ))
        db_session.flush()
        out[code] = {"season_id": season.id, "region_id": region.id, "team_season_id": ts.id}
    return out


def test_satisfies_protocol(db_session):
    assert isinstance(SqlAlchemyPlayerSeasonRepository(db_session), PlayerSeasonRepository)


def test_list_for_cohort_filters_by_role_season_region(db_session, two_regions):
    repo = SqlAlchemyPlayerSeasonRepository(db_session)
    kr = two_regions["KR"]
    cohort = repo.list_for_cohort(Role.MID, kr["season_id"], kr["region_id"])
    assert len(cohort) == 1
    assert all(ps.role == Role.MID for ps in cohort)
    # não vaza a região EU nem a role TOP
    assert repo.list_for_cohort(Role.MID, kr["season_id"], two_regions["EU"]["region_id"]) == []


def test_list_for_team_season(db_session, two_regions):
    repo = SqlAlchemyPlayerSeasonRepository(db_session)
    rows = repo.list_for_team_season(two_regions["EU"]["team_season_id"])
    assert {r.role for r in rows} == {Role.MID, Role.TOP}
```

Criar `backend/tests/performance/infrastructure/__init__.py` vazio.

- [ ] **Step 3: Rodar — deve falhar**

Run: `cd backend && python -m pytest tests/performance/infrastructure/test_player_season_repository.py -v`
Expected: FAIL (import).

- [ ] **Step 4: `backend/src/performance/infrastructure/sqlalchemy/player_season_repository.py`**

```python
"""Implementação SQLAlchemy de PlayerSeasonRepository."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.performance.domain.entities import PlayerSeasonProfile
from src.roster.domain.entities import Team, TeamSeason
from src.shared_kernel.value_objects import Role


class SqlAlchemyPlayerSeasonRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_for_cohort(
        self, role: Role, season_id: int, region_id: int
    ) -> list[PlayerSeasonProfile]:
        stmt = (
            select(PlayerSeasonProfile)
            .join(TeamSeason, TeamSeason.id == PlayerSeasonProfile.team_season_id)
            .join(Team, Team.id == TeamSeason.team_id)
            .where(
                PlayerSeasonProfile.role == role,
                TeamSeason.season_id == season_id,
                Team.region_id == region_id,
            )
            .order_by(PlayerSeasonProfile.id)
        )
        return list(self._session.scalars(stmt))

    def list_for_team_season(
        self, team_season_id: int
    ) -> list[PlayerSeasonProfile]:
        stmt = (
            select(PlayerSeasonProfile)
            .where(PlayerSeasonProfile.team_season_id == team_season_id)
            .order_by(PlayerSeasonProfile.id)
        )
        return list(self._session.scalars(stmt))
```

- [ ] **Step 5: Rodar — deve passar**

Run: `cd backend && python -m pytest tests/performance/infrastructure -v`
Expected: 4 PASS.

- [ ] **Step 6: Suíte inteira**

Run: `cd backend && python -m pytest -q`
Expected: todos verdes (≈45).

- [ ] **Step 7: Commit**

```bash
git add backend/src/performance/application backend/src/performance/infrastructure backend/tests/performance/infrastructure
git commit -m "feat(performance): PlayerSeasonRepository com query de cohort"
```

---

## Task 9: Gerador de seed puro (`config.py` + `generate.py`)

**Files:**
- Create: `backend/scripts/__init__.py`, `backend/scripts/seed/__init__.py`, `backend/scripts/seed/config.py`, `backend/scripts/seed/generate.py`
- Test: `backend/tests/scripts/__init__.py`, `backend/tests/scripts/test_generate.py`

**Interfaces:**
- Consumes: `numpy`, `src.rating.domain.services.GLOBAL_BASELINE` e `METRICS`, `src.shared_kernel.value_objects.{Role, DataSource, ChampionClass}`
- Produces:
  - `src.…`? Não — pacote `scripts`, importado como `from scripts.seed.config import SeedConfig, DEFAULT_CONFIG` e `from scripts.seed.generate import SeedData, generate`
  - `SeedConfig` (dataclass frozen) com os campos listados abaixo
  - `DEFAULT_CONFIG: SeedConfig`
  - `SeedData` (dataclass) com uma `list[dict]` por tabela + método `tables_in_fk_order() -> list[tuple[str, list[dict]]]`
  - `generate(config: SeedConfig = DEFAULT_CONFIG) -> SeedData` — puro, determinístico, sem I/O

- [ ] **Step 1: `backend/scripts/__init__.py` e `backend/scripts/seed/__init__.py`**

Ambos vazios.

- [ ] **Step 2: `backend/scripts/seed/config.py`**

```python
"""Parâmetros do dataset sintético."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SeedConfig:
    regions: tuple[str, ...] = ("LCK", "LEC", "LPL", "LTA-N")  # 1 liga tier 1 por região
    seasons_per_league: int = 3          # anos 2023, 2024, 2025
    teams_per_season: int = 10           # ~= número real numa liga tier 1
    roster_churn: float = 0.20           # fração do roster que troca entre seasons
    import_rate: float = 0.15            # fração de jogadores com home_region != região de competição
    champions: int = 10
    pro_pool_size: int = 4               # campeões no pool pro por player_season
    soloq_pool_extra: int = 3            # pool soloq = pro_pool_size + este extra
    rng_seed: int = 15


DEFAULT_CONFIG = SeedConfig()
```

- [ ] **Step 3: Escrever o teste**

`backend/tests/scripts/test_generate.py`:

```python
from collections import Counter

from scripts.seed.config import DEFAULT_CONFIG, SeedConfig
from scripts.seed.generate import SeedData, generate


def test_structural_counts_match_config():
    cfg = DEFAULT_CONFIG
    data = generate(cfg)
    n_regions = len(cfg.regions)
    n_seasons = n_regions * cfg.seasons_per_league
    n_team_seasons = n_seasons * cfg.teams_per_season
    assert len(data.regions) == n_regions
    assert len(data.leagues) == n_regions
    assert len(data.seasons) == n_seasons
    assert len(data.teams) == n_regions * cfg.teams_per_season
    assert len(data.team_seasons) == n_team_seasons
    assert len(data.player_seasons) == n_team_seasons * 5
    assert len(data.champions) == cfg.champions


def test_every_cohort_has_teams_per_season_players():
    cfg = DEFAULT_CONFIG
    data = generate(cfg)
    # cohort = (role, season_id, region_id via team)
    team_region = {t["id"]: t["region_id"] for t in data.teams}
    ts_region = {ts["id"]: team_region[ts["team_id"]] for ts in data.team_seasons}
    ts_season = {ts["id"]: ts["season_id"] for ts in data.team_seasons}
    cohorts = Counter(
        (ps["role"], ts_season[ps["team_season_id"]], ts_region[ps["team_season_id"]])
        for ps in data.player_seasons
    )
    assert set(cohorts.values()) == {cfg.teams_per_season}


def test_deterministic():
    a = generate(SeedConfig(rng_seed=99))
    b = generate(SeedConfig(rng_seed=99))
    assert a.player_seasons == b.player_seasons
    assert a.players == b.players


def test_different_seed_changes_data():
    a = generate(SeedConfig(rng_seed=1))
    b = generate(SeedConfig(rng_seed=2))
    assert a.player_seasons != b.player_seasons


def test_fk_order_has_parents_before_children():
    data = generate(DEFAULT_CONFIG)
    seen_tables = [name for name, _ in data.tables_in_fk_order()]
    assert seen_tables.index("regions") < seen_tables.index("leagues")
    assert seen_tables.index("seasons") < seen_tables.index("team_seasons")
    assert seen_tables.index("players") < seen_tables.index("player_seasons")
    assert seen_tables.index("champions") < seen_tables.index("player_champion_pool_pro")
    assert seen_tables.index("player_soloq_snapshots") < seen_tables.index(
        "player_champion_pool_soloq"
    )


def test_pool_pro_unique_per_player_season():
    data = generate(DEFAULT_CONFIG)
    pairs = [(r["player_season_id"], r["champion_id"]) for r in data.player_champion_pool_pro]
    assert len(pairs) == len(set(pairs))


def test_some_players_are_imports():
    data = generate(DEFAULT_CONFIG)
    region_of_league = {}
    for lg in data.leagues:
        region_of_league[lg["id"]] = lg["region_id"]
    # pelo menos um jogador tem home_region_id != região onde compete
    ts_by_id = {ts["id"]: ts for ts in data.team_seasons}
    season_region = {}
    for s in data.seasons:
        season_region[s["id"]] = region_of_league[s["league_id"]]
    imports = 0
    for ps in data.player_seasons:
        comp_region = season_region[ts_by_id[ps["team_season_id"]]["season_id"]]
        player = next(p for p in data.players if p["id"] == ps["player_id"])
        if player["home_region_id"] != comp_region:
            imports += 1
    assert imports > 0
```

Criar `backend/tests/scripts/__init__.py` vazio.

- [ ] **Step 4: Rodar — deve falhar**

Run: `cd backend && python -m pytest tests/scripts/test_generate.py -v`
Expected: FAIL (`ModuleNotFoundError: scripts.seed.generate`).

- [ ] **Step 5: `backend/scripts/seed/generate.py`**

```python
"""Gerador de dataset sintético — puro, determinístico, sem I/O.

Toda aleatoriedade vem de um único numpy Generator semeado por
config.rng_seed. Mesma config -> saída idêntica.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field

import numpy as np

from scripts.seed.config import DEFAULT_CONFIG, SeedConfig
from src.rating.domain.services import GLOBAL_BASELINE, METRICS
from src.shared_kernel.value_objects import ChampionClass, DataSource, Role

ROLES: tuple[Role, ...] = (Role.TOP, Role.JUNGLE, Role.MID, Role.ADC, Role.SUPPORT)
ARCHETYPES = ("carry", "mediano", "fraco")
ARCHETYPE_OFFSET = {"carry": 1.8, "mediano": 0.0, "fraco": -1.8}
ARCHETYPE_P = (0.30, 0.40, 0.30)
TIER_BY_ARCHETYPE = {"carry": "CHALLENGER", "mediano": "GRANDMASTER", "fraco": "MASTER"}
YEARS = (2023, 2024, 2025)


@dataclass
class SeedData:
    regions: list[dict] = field(default_factory=list)
    leagues: list[dict] = field(default_factory=list)
    seasons: list[dict] = field(default_factory=list)
    teams: list[dict] = field(default_factory=list)
    team_seasons: list[dict] = field(default_factory=list)
    players: list[dict] = field(default_factory=list)
    champions: list[dict] = field(default_factory=list)
    player_seasons: list[dict] = field(default_factory=list)
    player_champion_pool_pro: list[dict] = field(default_factory=list)
    player_soloq_snapshots: list[dict] = field(default_factory=list)
    player_champion_pool_soloq: list[dict] = field(default_factory=list)

    def tables_in_fk_order(self) -> list[tuple[str, list[dict]]]:
        return [
            ("regions", self.regions),
            ("leagues", self.leagues),
            ("seasons", self.seasons),
            ("teams", self.teams),
            ("team_seasons", self.team_seasons),
            ("players", self.players),
            ("champions", self.champions),
            ("player_seasons", self.player_seasons),
            ("player_champion_pool_pro", self.player_champion_pool_pro),
            ("player_soloq_snapshots", self.player_soloq_snapshots),
            ("player_champion_pool_soloq", self.player_champion_pool_soloq),
        ]


class _Ids:
    """Contadores sequenciais de id sintético (usados como FK dentro do SeedData)."""

    def __init__(self) -> None:
        self._n: dict[str, int] = {}

    def next(self, table: str) -> int:
        self._n[table] = self._n.get(table, 0) + 1
        return self._n[table]


def _make_player(ids, rng, code, region_id, region_ids, role, import_rate) -> dict:
    is_import = bool(rng.random() < import_rate)
    home = region_id
    if is_import:
        others = [rid for rid in region_ids.values() if rid != region_id]
        home = int(rng.choice(others))
    pid = ids.next("players")
    return {
        "id": pid,
        "handle": f"{code}-{role.value}-{pid}",
        "real_name": None,
        "country": "XX" if is_import else code,
        "home_region_id": home,
        "birth_year": int(rng.integers(1998, 2006)),
        "primary_role": role,
        "debut_year": int(rng.integers(2016, 2023)),
    }


def _metrics_row(rng, offset) -> dict[str, float]:
    row = {}
    for metric in METRICS:
        mean, std = GLOBAL_BASELINE[metric]
        row[metric] = round(float(rng.normal(mean + offset * std * 0.3, std * 0.3)), 4)
    return row


def generate(config: SeedConfig = DEFAULT_CONFIG) -> SeedData:
    rng = np.random.default_rng(config.rng_seed)
    ids = _Ids()
    data = SeedData()

    region_ids: dict[str, int] = {}
    for code in config.regions:
        rid = ids.next("regions")
        region_ids[code] = rid
        data.regions.append({"id": rid, "name": code, "code": code[:8]})

    classes = list(ChampionClass)
    for c in range(config.champions):
        cid = ids.next("champions")
        data.champions.append({
            "id": cid,
            "name": f"Champion{cid:02d}",
            "primary_class": classes[c % len(classes)],
            "release_year": int(rng.integers(2009, 2024)),
        })
    champ_ids = [ch["id"] for ch in data.champions]

    for code in config.regions:
        region_id = region_ids[code]
        league_id = ids.next("leagues")
        data.leagues.append({
            "id": league_id, "region_id": region_id, "name": f"{code} League", "tier": 1,
        })

        team_ids: list[int] = []
        team_strength: dict[int, float] = {}
        roster: dict[int, dict[Role, int]] = {}
        for t in range(config.teams_per_season):
            tid = ids.next("teams")
            team_ids.append(tid)
            team_strength[tid] = float(rng.normal(0.0, 0.6))
            data.teams.append({
                "id": tid, "name": f"{code} Team {t + 1}",
                "short_code": f"{code[:3]}{t + 1}", "region_id": region_id,
                "founded_year": int(rng.integers(2012, 2021)),
            })
            roster[tid] = {}
            for role in ROLES:
                player = _make_player(ids, rng, code, region_id, region_ids, role, config.import_rate)
                data.players.append(player)
                roster[tid][role] = player["id"]

        for s_idx in range(config.seasons_per_league):
            year = YEARS[s_idx % len(YEARS)]
            season_id = ids.next("seasons")
            data.seasons.append({
                "id": season_id, "league_id": league_id, "year": year,
                "split_name": "Spring",
                "patch_start": f"{year - 2010}.1", "patch_end": f"{year - 2010}.8",
                "start_date": dt.date(year, 1, 15), "end_date": dt.date(year, 4, 15),
            })

            if s_idx > 0:
                for tid in team_ids:
                    for role in ROLES:
                        if rng.random() < config.roster_churn:
                            player = _make_player(
                                ids, rng, code, region_id, region_ids, role, config.import_rate
                            )
                            data.players.append(player)
                            roster[tid][role] = player["id"]

            standings = sorted(
                team_ids, key=lambda x: -(team_strength[x] + float(rng.normal(0, 0.2)))
            )

            for tid in team_ids:
                ts_id = ids.next("team_seasons")
                data.team_seasons.append({
                    "id": ts_id, "team_id": tid, "season_id": season_id,
                    "final_standing": standings.index(tid) + 1,
                })
                for role in ROLES:
                    player_id = roster[tid][role]
                    archetype = str(rng.choice(ARCHETYPES, p=ARCHETYPE_P))
                    offset = ARCHETYPE_OFFSET[archetype] + team_strength[tid]
                    games_played = int(rng.integers(14, 22))

                    ps_id = ids.next("player_seasons")
                    data.player_seasons.append({
                        "id": ps_id, "player_id": player_id, "team_season_id": ts_id,
                        "role": role, "games_played": games_played,
                        "source": DataSource.LEAGUEPEDIA,
                        **_metrics_row(rng, offset),
                    })

                    pool = rng.choice(champ_ids, size=config.pro_pool_size, replace=False)
                    split = rng.multinomial(games_played, [1 / config.pro_pool_size] * config.pro_pool_size)
                    for champ_id, g in zip(pool.tolist(), split.tolist()):
                        if g == 0:
                            continue
                        data.player_champion_pool_pro.append({
                            "player_season_id": ps_id, "champion_id": int(champ_id),
                            "games": int(g), "wins": int(rng.integers(0, g + 1)),
                            "patch_range": None,
                        })

                    sq_id = ids.next("player_soloq_snapshots")
                    data.player_soloq_snapshots.append({
                        "id": sq_id, "player_id": player_id, "season_id": season_id,
                        "snapshot_date": dt.date(year, 2, 15), "server_region": code[:8],
                        "rank_tier": TIER_BY_ARCHETYPE[archetype],
                        "lp": int(rng.integers(0, 1500)), "source": DataSource.RIOT_API,
                    })
                    sq_pool_size = min(config.pro_pool_size + config.soloq_pool_extra, config.champions)
                    for champ_id in rng.choice(champ_ids, size=sq_pool_size, replace=False).tolist():
                        gg = int(rng.integers(5, 80))
                        data.player_champion_pool_soloq.append({
                            "player_soloq_snapshot_id": sq_id, "champion_id": int(champ_id),
                            "games": gg, "wins": int(rng.integers(0, gg + 1)),
                            "mastery_points": int(rng.integers(1000, 500000)),
                        })

    return data
```

- [ ] **Step 6: Rodar — deve passar**

Run: `cd backend && python -m pytest tests/scripts/test_generate.py -v`
Expected: 8 PASS.

- [ ] **Step 7: Suíte inteira (parte `not db` cresce; nada quebra)**

Run: `cd backend && python -m pytest -q`
Expected: todos verdes.

- [ ] **Step 8: Commit**

```bash
git add backend/scripts backend/tests/scripts
git commit -m "feat(seed): gerador sintético puro determinístico"
```

---

## Task 10: Loader do seed + entrypoint (`load.py` + `__main__.py`)

**Files:**
- Create: `backend/scripts/seed/load.py`, `backend/scripts/seed/__main__.py`
- Test: `backend/tests/scripts/test_seed_load.py`

**Interfaces:**
- Consumes: `SeedData` / `generate` (Task 9), `SessionLocal` (Task 1), models de `roster` e `performance`
- Produces:
  - `src.…`? Não — `from scripts.seed.load import load`
  - `load(session: Session, data: SeedData) -> None` — insere `data` em ordem de FK e reseta as sequences; NÃO faz commit
  - `python -m scripts.seed` — `generate(DEFAULT_CONFIG)` → `load` numa `SessionLocal()` → `commit` → imprime resumo

- [ ] **Step 1: Escrever o teste**

`backend/tests/scripts/test_seed_load.py`:

```python
import pytest
from sqlalchemy import func, select

from scripts.seed.config import SeedConfig
from scripts.seed.generate import generate
from scripts.seed.load import load
from src.performance.domain.entities import PlayerChampionPoolPro, PlayerSeasonProfile
from src.roster.domain.entities import Player, Region, Season, TeamSeason

pytestmark = pytest.mark.db

SMALL = SeedConfig(regions=("KR", "EU"), seasons_per_league=2, teams_per_season=3,
                   champions=6, pro_pool_size=3, rng_seed=7)


def test_load_inserts_all_rows(db_session):
    data = generate(SMALL)
    load(db_session, data)
    db_session.flush()

    assert db_session.scalar(select(func.count()).select_from(Region)) == 2
    assert db_session.scalar(select(func.count()).select_from(Season)) == 4
    assert db_session.scalar(select(func.count()).select_from(TeamSeason)) == 4 * 3
    assert db_session.scalar(select(func.count()).select_from(PlayerSeasonProfile)) == 4 * 3 * 5


def test_loaded_fks_resolve(db_session):
    load(db_session, generate(SMALL))
    db_session.flush()
    # todo player_season aponta pra um player e um team_season existentes
    orphan = db_session.scalar(
        select(func.count())
        .select_from(PlayerSeasonProfile)
        .outerjoin(Player, Player.id == PlayerSeasonProfile.player_id)
        .where(Player.id.is_(None))
    )
    assert orphan == 0


def test_orm_insert_after_load_does_not_collide(db_session):
    """Sequences resetadas: um insert ORM novo recebe id fresco, sem PK duplicada."""
    load(db_session, generate(SMALL))
    db_session.flush()
    r = Region(name="Later", code="LTR")
    db_session.add(r)
    db_session.flush()
    assert r.id is not None
```

- [ ] **Step 2: Rodar — deve falhar**

Run: `cd backend && python -m pytest tests/scripts/test_seed_load.py -v`
Expected: FAIL (`ModuleNotFoundError: scripts.seed.load`).

- [ ] **Step 3: `backend/scripts/seed/load.py`**

```python
"""Carrega um SeedData num banco. Não faz commit — quem chama decide."""
from __future__ import annotations

from sqlalchemy import insert, text
from sqlalchemy.orm import Session

from scripts.seed.generate import SeedData
from src.competition.domain import entities as competition  # noqa: F401 (registra tabelas)
from src.performance.domain.entities import (
    Champion,
    PlayerChampionPoolPro,
    PlayerChampionPoolSoloq,
    PlayerSeasonProfile,
    SoloQSnapshot,
)
from src.roster.domain.entities import League, Player, Region, Season, Team, TeamSeason

_MODEL_BY_TABLE = {
    "regions": Region,
    "leagues": League,
    "seasons": Season,
    "teams": Team,
    "team_seasons": TeamSeason,
    "players": Player,
    "champions": Champion,
    "player_seasons": PlayerSeasonProfile,
    "player_champion_pool_pro": PlayerChampionPoolPro,
    "player_soloq_snapshots": SoloQSnapshot,
    "player_champion_pool_soloq": PlayerChampionPoolSoloq,
}

# tabelas com coluna id SERIAL cuja sequence precisa ser realinhada após
# inserts com id explícito
_SEQUENCED = [
    "regions", "leagues", "seasons", "teams", "team_seasons",
    "players", "champions", "player_seasons", "player_soloq_snapshots",
]


def load(session: Session, data: SeedData) -> None:
    for table_name, rows in data.tables_in_fk_order():
        if rows:
            session.execute(insert(_MODEL_BY_TABLE[table_name]), rows)
    for table_name in _SEQUENCED:
        session.execute(
            text(
                f"SELECT setval(pg_get_serial_sequence('{table_name}', 'id'), "
                f"(SELECT COALESCE(MAX(id), 1) FROM {table_name}))"
            )
        )
```

- [ ] **Step 4: Rodar — deve passar**

Run: `cd backend && python -m pytest tests/scripts/test_seed_load.py -v`
Expected: 3 PASS.

- [ ] **Step 5: `backend/scripts/seed/__main__.py`**

```python
"""python -m scripts.seed — gera o dataset default e carrega no banco."""
from __future__ import annotations

from collections import Counter

from scripts.seed.config import DEFAULT_CONFIG
from scripts.seed.generate import generate
from scripts.seed.load import load
from src.shared_kernel.database import SessionLocal


def main() -> None:
    data = generate(DEFAULT_CONFIG)

    session = SessionLocal()
    try:
        load(session, data)
        session.commit()
    finally:
        session.close()

    team_region = {t["id"]: t["region_id"] for t in data.teams}
    ts_meta = {
        ts["id"]: (ts["season_id"], team_region[ts["team_id"]])
        for ts in data.team_seasons
    }
    cohorts = Counter(
        (ps["role"].value, *ts_meta[ps["team_season_id"]]) for ps in data.player_seasons
    )

    print("seed carregado:")
    for name, rows in data.tables_in_fk_order():
        print(f"  {name:32s} {len(rows):>6d}")
    sizes = sorted(cohorts.values())
    print(f"  cohorts (role x season x região): {len(cohorts)}")
    print(f"  tamanho de cohort  min={sizes[0]}  max={sizes[-1]}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 6: Rodar o seed de verdade contra o Postgres migrado**

Run: `docker compose up -d db && cd backend && python -m alembic upgrade head && python -m scripts.seed`
Expected: imprime o resumo; `player_seasons` = 600; `cohorts` = 60; `min=10 max=10`.
Rodar de novo: deve falhar com violação de unique (handle/UNIQUE) — o seed é idempotente por recriação, não por upsert. Para re-semear: `python -m alembic downgrade base && python -m alembic upgrade head && python -m scripts.seed`.

- [ ] **Step 7: Suíte inteira**

Run: `cd backend && python -m pytest -q`
Expected: todos verdes.

- [ ] **Step 8: Commit**

```bash
git add backend/scripts/seed/load.py backend/scripts/seed/__main__.py backend/tests/scripts/test_seed_load.py
git commit -m "feat(seed): loader + entrypoint python -m scripts.seed"
```

---

## Task 11: Endpoint de smoke `GET /roster/seasons`

**Files:**
- Create: `backend/interfaces/api/deps.py`, `backend/interfaces/api/routers/__init__.py`, `backend/interfaces/api/routers/roster.py`
- Modify: `backend/interfaces/api/main.py`
- Test: `backend/tests/interfaces/__init__.py`, `backend/tests/interfaces/test_roster_api.py`

**Interfaces:**
- Consumes: `SessionLocal` (Task 1), `SqlAlchemySeasonRepository` (Task 7)
- Produces:
  - `src.…`? Não — `interfaces.api.deps.get_session() -> Iterator[Session]`
  - `interfaces.api.routers.roster.router` (`APIRouter`, prefix `/roster`) com `GET /roster/seasons` → `list[SeasonOut]` onde `SeasonOut = {id: int, year: int, split_name: str, league: str, region: str}`
  - `interfaces.api.main.app` passa a incluir `router`

- [ ] **Step 1: `backend/interfaces/api/deps.py`**

```python
"""Dependencies compartilhadas da API."""
from collections.abc import Iterator

from sqlalchemy.orm import Session

from src.shared_kernel.database import SessionLocal


def get_session() -> Iterator[Session]:
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
```

- [ ] **Step 2: Escrever o teste**

`backend/tests/interfaces/test_roster_api.py`:

```python
import datetime as dt

import pytest
from fastapi.testclient import TestClient

from interfaces.api.deps import get_session
from interfaces.api.main import app
from src.roster.domain.entities import League, Region, Season

pytestmark = pytest.mark.db


@pytest.fixture
def client(db_session):
    app.dependency_overrides[get_session] = lambda: db_session
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_seasons_endpoint_returns_seed_rows(client, db_session):
    region = Region(name="Korea", code="KR")
    db_session.add(region)
    db_session.flush()
    league = League(region_id=region.id, name="LCK", tier=1)
    db_session.add(league)
    db_session.flush()
    db_session.add(Season(
        league_id=league.id, year=2024, split_name="Spring",
        patch_start="14.1", patch_end="14.8", start_date=dt.date(2024, 1, 15),
    ))
    db_session.flush()

    resp = client.get("/roster/seasons")
    assert resp.status_code == 200
    body = resp.json()
    assert len(body) == 1
    assert body[0]["year"] == 2024
    assert body[0]["league"] == "LCK"
    assert body[0]["region"] == "KR"


def test_health_still_ok(client):
    assert client.get("/health").json() == {"status": "ok"}
```

Criar `backend/tests/interfaces/__init__.py` vazio.

- [ ] **Step 3: Rodar — deve falhar**

Run: `cd backend && python -m pytest tests/interfaces/test_roster_api.py -v`
Expected: FAIL (404 em `/roster/seasons` ou ImportError do router).

- [ ] **Step 4: `backend/interfaces/api/routers/roster.py`**

```python
"""Router do bounded context 'roster'."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from interfaces.api.deps import get_session
from src.roster.infrastructure.sqlalchemy.season_repository import (
    SqlAlchemySeasonRepository,
)

router = APIRouter(prefix="/roster", tags=["roster"])


class SeasonOut(BaseModel):
    id: int
    year: int
    split_name: str
    league: str
    region: str


@router.get("/seasons", response_model=list[SeasonOut])
def list_seasons(session: Session = Depends(get_session)) -> list[SeasonOut]:
    repo = SqlAlchemySeasonRepository(session)
    return [
        SeasonOut(
            id=s.id,
            year=s.year,
            split_name=s.split_name,
            league=s.league.name,
            region=s.league.region.code,
        )
        for s in repo.list_all()
    ]
```

Criar `backend/interfaces/api/routers/__init__.py` vazio.

- [ ] **Step 5: Registrar o router em `backend/interfaces/api/main.py`**

Substituir o bloco de TODO no fim do arquivo por:

```python
from interfaces.api.routers import roster

app.include_router(roster.router)
```

(Manter o `import` no topo do arquivo, junto dos demais; remover as linhas comentadas `# app.include_router(...)`.)

- [ ] **Step 6: Rodar — deve passar**

Run: `cd backend && python -m pytest tests/interfaces/test_roster_api.py -v`
Expected: 2 PASS.

- [ ] **Step 7: Smoke manual (opcional, Postgres com seed)**

Run: `cd backend && uvicorn interfaces.api.main:app --port 8000 &` depois `curl -s localhost:8000/roster/seasons | head`
Expected: JSON com 60 seasons (dataset default). Encerrar o uvicorn.

- [ ] **Step 8: Suíte inteira**

Run: `cd backend && python -m pytest -q` e `python -m pytest -m "not db" -q`
Expected: ambos verdes.

- [ ] **Step 9: Commit**

```bash
git add backend/interfaces backend/tests/interfaces
git commit -m "feat(api): get_session + GET /roster/seasons"
```

---

## Task 12: Atualizar README e CLAUDE.md

**Files:**
- Modify: `README.md`, `CLAUDE.md`

**Interfaces:** nenhuma (documentação).

- [ ] **Step 1: `README.md` — seção "Arquitetura"**

Substituir a frase:

> O domínio não conhece SQLAlchemy nem FastAPI diretamente — os repositórios são interfaces abstratas implementadas em `infrastructure/`.

por:

> O domínio não conhece FastAPI. Os models SQLAlchemy 2.0 *são* as entidades de domínio (`domain/entities.py`) — decisão pragmática para um projeto de portfólio, ver `docs/superpowers/specs/2026-09-02-persistencia-seed-sintetico-design.md`. Os repositórios são `Protocol` em `application/ports.py`, implementados em `infrastructure/sqlalchemy/`. A matemática de rating/simulação (`domain/services.py`) opera sobre dicts e permanece desacoplada do ORM.

Atualizar o bloco de árvore de diretórios: `schema/` → `docs/reference/ff15_schema_v1.sql`; adicionar `src/competition/` na lista de contextos.

- [ ] **Step 2: `README.md` — seção "Rodando o backend"**

Substituir o bloco por:

```bash
docker compose up -d db            # PostgreSQL 16
cd backend
pip install -e ".[dev]"
alembic upgrade head               # cria schema (16 tabelas, 6 enums)
python -m scripts.seed             # popula dataset sintético (~600 player_seasons)
pytest                             # suíte completa (precisa do Postgres pros testes @pytest.mark.db)
pytest -m "not db"                 # só os testes que não tocam banco
uvicorn interfaces.api.main:app --reload
```

- [ ] **Step 3: `CLAUDE.md` — seção "Comandos"**

Substituir o bloco de comandos do backend por:

```bash
docker compose up -d db                              # PostgreSQL (necessário pros testes @pytest.mark.db)
cd backend
pip install -e ".[dev]"
alembic upgrade head                                 # aplica migrations
python -m scripts.seed                               # popula dataset sintético
pytest                                               # suíte completa
pytest -m "not db"                                   # pula testes que precisam de Postgres
pytest tests/scripts/test_generate.py -v             # um arquivo
pytest tests/rating/test_overall_calculator.py::test_shrinkage_pulls_small_cohort_toward_global_baseline
uvicorn interfaces.api.main:app --reload
```

Adicionar após o bloco: "Testes marcados `@pytest.mark.db` usam a fixture `db_session` (transação revertida no teardown) e são pulados se o Postgres não responder. Re-semear: `alembic downgrade base && alembic upgrade head && python -m scripts.seed`."

- [ ] **Step 4: `CLAUDE.md` — seção "Backend: organizado por bounded context"**

- Trocar a regra "**o domínio não importa SQLAlchemy nem FastAPI**" por: "**o domínio não importa FastAPI**; os models SQLAlchemy 2.0 são as próprias entidades (`domain/entities.py`), a matemática de `domain/services.py` opera sobre dicts e fica desacoplada do ORM".
- Adicionar item na lista de contextos: "**`competition`** — séries, jogos, stats por jogador/jogo, timeline de gold, eventos de objetivo (tabelas `matches`/`games`/...)."
- Na subseção "Schema", trocar `backend/schema/ff15_schema_v1.sql` por `docs/reference/ff15_schema_v1.sql` e anotar que agora é referência histórica — a fonte é os models + `backend/alembic/versions/`.

- [ ] **Step 5: Verificar que nada quebrou**

Run: `cd backend && python -m pytest -q`
Expected: todos verdes.

- [ ] **Step 6: Commit**

```bash
git add README.md CLAUDE.md
git commit -m "docs: reflete models=domínio, Postgres/Alembic/seed no setup"
```

---

## Self-Review

**1. Spec coverage:**

| Requisito do spec | Task |
|---|---|
| Models SQLAlchemy = entidades | 2, 3, 4 |
| `shared_kernel/database.py` (Base, naming_convention, engine, SessionLocal) | 1 |
| `shared_kernel/config.py` (pydantic-settings) | 1 |
| Novos enums `match_format`/`side_type`/`champion_class` | 1 |
| Enum `objective_type` em `competition` | 4 |
| Novo contexto `competition` | 4 |
| Models novos (Champion, pools, Match, Game, ...) | 3, 4 |
| `PlayerSeasonProfile.as_metrics_dict()` preservado | 3 |
| `ChampionPoolEntry` substituído | 3 |
| Numeric `asdecimal=False` | 3 |
| Alembic init + env.py + 0001 autogenerate + revisão manual | 5 |
| Índices de apoio na migration | 5 (Step 6) |
| `alembic check` limpo | 5 (Step 8) |
| schema SQL → `docs/reference/` | 5 (Step 9) |
| docker-compose Postgres 16 | 1 |
| Fluxo `docker compose up` / `alembic upgrade` / `python -m scripts.seed` | 10 (Step 6), 12 |
| Portas `Protocol` em `application/ports.py` | 7, 8 |
| `SeasonRepository`, `RosterRepository` | 7 |
| `PlayerSeasonRepository` com `list_for_cohort` / `list_for_team_season` | 8 |
| `SeedConfig` com os campos do spec | 9 |
| `generate()` puro determinístico, arquétipos, churn, imports, pools, soloq | 9 |
| Escala 4×3×10×5 = 600 player_seasons, cohort 10 | 9 (test), 10 (Step 6) |
| `load(session, data)` ordem de FK, sem commit | 10 |
| `python -m scripts.seed` com resumo + cohorts | 10 |
| `conftest.py` engine + `db_session` transacional + skip sem PG | 6 |
| Marker `db` registrado; `pytest -m "not db"` verde | 1, 6 |
| Testes de repositório transacionais | 7, 8 |
| `tests/scripts/test_generate.py` (contagens, cohort, determinismo, FK order) | 9 |
| `tests/scripts/test_seed_load.py` | 10 |
| `interfaces/api/deps.py` `get_session` | 11 |
| `GET /roster/seasons` + `main.py` wiring | 11 |
| `tests/interfaces/test_roster_api.py` com override | 11 |
| README + CLAUDE.md atualizados | 12 |
| Suíte atual (9 testes) intacta | verificado ao fim de 1–5, 9 |
| Critério de pronto (comandos finais) | 10, 11, 12 |

Sem lacunas.

**2. Placeholder scan:** nenhum "TBD"/"TODO"/"handle edge cases"; todo step de código traz o código real. (Uma versão anterior tinha uma constante `_METRIC` morta em Task 3 — removida.)

**3. Type consistency:**
- `get_session` definido em Task 11 (`interfaces/api/deps.py`), consumido só em Task 11. OK.
- `db_session` produzido em Task 6, consumido em 7/8/10/11 com a mesma assinatura. OK.
- `SeedData.tables_in_fk_order()` definido em Task 9, consumido em Task 10 (`load`) e Task 10 `__main__`. Nomes de tabela batem com `_MODEL_BY_TABLE`. OK.
- `SqlAlchemySeasonRepository` — Task 7 produz, Task 11 consome. Mesmo módulo/nome. OK.
- `generate(config)` retorna `SeedData` com atributos `player_seasons` etc. — usados por nome nos testes de 9 e 10 e no `__main__`. OK.
- Enums: `role_enum` etc. em `sql_types` (Task 1), usados em 2/3/4. `objective_type_enum` local a `competition` (Task 4). OK.

---

## Execution Handoff

**Plan complete and saved to `docs/superpowers/plans/2026-09-02-persistencia-seed-sintetico.md`. Two execution options:**

**1. Subagent-Driven (recommended)** - I dispatch a fresh subagent per task, review between tasks, fast iteration

**2. Inline Execution** - Execute tasks in this session using executing-plans, batch execution with checkpoints

**Which approach?**
