# Liga Completa (D-a) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Simular uma temporada inteira de uma liga (fase de grupos BO3 + playoff de eliminação simples BO3/BO5), persistir todas as partidas, gravar `final_standing`, e expor por API (POST simula, 2 GET leem).

**Architecture:** Bounded context `competition`. Domínio puro em `domain/league.py` (grupos, standings, bracket, final standings). Aplicação `LeagueOrchestrator` coordena `RatingService.recompute` + `MatchSimulator` (contexto `simulation`) + `SqlAlchemySimulatedMatchWriter` (estendido com `stage`/`round`) + `SqlAlchemyLeagueRepository`. Migration 0004 adiciona `matches.stage`/`matches.round` e a tabela `league_runs`.

**Tech Stack:** Python 3.12, SQLAlchemy 2.0, Alembic, FastAPI, numpy, pytest.

**Spec:** `docs/superpowers/specs/2026-09-03-liga-completa-design.md`

## Global Constraints

- Rodar tudo de dentro de `backend/`. Imports absolutos a partir de `src.` e `interfaces.`.
- **O domínio não importa FastAPI nem SQLAlchemy.** `domain/league.py` opera só sobre `int` e dataclasses. Matemática desacoplada do ORM.
- Ports = `@runtime_checkable Protocol` em `<context>/application/ports.py`, **sem import de SQLAlchemy**. Impls em `infrastructure/sqlalchemy/`.
- Models SQLAlchemy são as entidades (`domain/entities.py`) e são a fonte de verdade do schema. Migration Alembic autogerada + revisada à mão. `alembic check` deve ficar limpo.
- Sem `relationship()` cross-context. Queries cross-context por join de FK explícito.
- Testes que tocam Postgres: `@pytest.mark.db` + fixture `db_session`. Testes puros **não** marcados. `pytest -m "not db"` passa sem Postgres.
- Adapters PODEM importar infra/application de outros contextos. `competition/application` importa `MatchSimulator` e `SqlAlchemySimulatedMatchWriter` de `simulation` (decisão registrada no spec §9).
- Nada de commit dentro de serviços/repos — quem commita é o endpoint. O writer e o repo fazem `flush`, nunca `commit`.
- Formato da competição: 2 grupos (snake por rating), round-robin simples BO3 dentro do grupo, top 3 de cada avança; playoff cruzado QF/SF BO3, Final BO5. Detalhe em spec §2.
- Commits frequentes, um por task no mínimo. Mensagens em português, tipo convencional (`feat:`, `test:`, `chore:`).

---

## File Structure

**Criar:**
- `backend/src/competition/domain/league.py` — domínio puro (Tasks 2–5)
- `backend/src/competition/application/ports.py` — `LeagueRepository` Protocol + dataclasses de leitura (Task 7)
- `backend/src/competition/application/league_orchestrator.py` — `LeagueOrchestrator` + `_derive` (Task 8)
- `backend/src/competition/infrastructure/sqlalchemy/__init__.py` — vazio (Task 7)
- `backend/src/competition/infrastructure/sqlalchemy/league_repository.py` — `SqlAlchemyLeagueRepository` (Task 7)
- `backend/alembic/versions/0004_liga_completa.py` — migration (Task 1)
- `backend/interfaces/api/routers/competition.py` — router (Task 9)
- `backend/tests/competition/domain/test_league.py` — testes puros (Tasks 2–5)
- `backend/tests/competition/application/__init__.py` + `test_league_orchestrator.py` (Task 8)
- `backend/tests/competition/infrastructure/__init__.py` + `sqlalchemy/__init__.py` + `sqlalchemy/test_league_repository.py` (Task 7)
- `backend/tests/interfaces/__init__.py` (se não existir) + `backend/tests/interfaces/test_competition_api.py` (Task 9)

**Modificar:**
- `backend/src/competition/domain/entities.py` — `MatchStage` enum, `match_stage_enum`, `Match.stage`/`Match.round`, `LeagueRun` (Task 1)
- `backend/src/simulation/infrastructure/sqlalchemy/simulated_match_writer.py` — `persist` ganha `stage`/`round` (Task 6)
- `backend/src/simulation/application/ports.py` — `SimulatedMatchWriter.persist` assinatura (Task 6)
- `backend/tests/conftest.py` — `_ALL_TABLES` 17→18, comentário (Task 1)
- `backend/tests/test_migrations.py` — `EXPECTED_TABLES` + `EXPECTED` enums + colunas novas (Task 1)
- `backend/tests/competition/domain/test_entities_mapping.py` — asserts de `stage`/`round`/`LeagueRun` (Task 1)
- `backend/interfaces/api/main.py` — registra `competition.router` (Task 9)
- `CLAUDE.md` — bloco de comandos + descrição do context `competition` + contagem de tabelas (Task 9)
- `README.md` — endpoints, se listados (Task 9)

---

## Task 1: Migration 0004 — `matches.stage`/`round` + `league_runs`

**Files:**
- Modify: `backend/src/competition/domain/entities.py`
- Create: `backend/alembic/versions/0004_liga_completa.py`
- Modify: `backend/tests/conftest.py`
- Modify: `backend/tests/test_migrations.py`
- Modify: `backend/tests/competition/domain/test_entities_mapping.py`
- Test: `backend/tests/competition/domain/test_entities_mapping.py`, `backend/tests/test_migrations.py`

**Interfaces:**
- Produces:
  - `competition.domain.entities.MatchStage` — `str, Enum` com `GROUP`, `PLAYOFF`.
  - `competition.domain.entities.match_stage_enum` — `SAEnum(MatchStage, name="match_stage", metadata=Base.metadata)`.
  - `Match.stage: Mapped[MatchStage | None]`, `Match.round: Mapped[int | None]` (SmallInteger).
  - `Match.__table_args__` ganha `Index("idx_matches_league", "season_id", "stage", "round", postgresql_where=text("stage IS NOT NULL"))`.
  - `competition.domain.entities.LeagueRun` — model, tabela `league_runs`: `id` PK, `season_id` FK→seasons (UNIQUE, `name="uq_league_runs_season_id"`), `seed` BigInteger not null, `champion_team_season_id` FK→team_seasons not null, `created_at` timestamptz server_default now().
- Consumes: nada de tasks anteriores.

- [ ] **Step 1: Escrever asserts estruturais falhando em `test_entities_mapping.py`**

Adicionar ao fim de `backend/tests/competition/domain/test_entities_mapping.py`:

```python
def test_match_stage_enum_name_and_column():
    assert e.match_stage_enum.name == "match_stage"
    assert e.Match.__table__.c.stage.type.name == "match_stage"
    assert e.Match.__table__.c.stage.nullable is True
    assert e.Match.__table__.c.round.nullable is True


def test_match_stage_enum_values():
    assert {m.value for m in e.MatchStage} == {"GROUP", "PLAYOFF"}


def test_league_run_table_registered():
    assert "league_runs" in set(Base.metadata.tables)
    t = e.LeagueRun.__table__
    uniques = {tuple(sorted(c.name for c in con.columns))
               for con in t.constraints if con.__class__.__name__ == "UniqueConstraint"}
    assert ("season_id",) in uniques


def test_matches_league_index_is_partial():
    idx = {i.name: i for i in e.Match.__table__.indexes}
    assert "idx_matches_league" in idx
```

- [ ] **Step 2: Rodar e ver falhar**

Run: `cd backend && python -m pytest tests/competition/domain/test_entities_mapping.py -q`
Expected: FAIL (`AttributeError: module ... has no attribute 'MatchStage'`).

- [ ] **Step 3: Adicionar o enum e as colunas em `entities.py`**

Em `backend/src/competition/domain/entities.py`:

- No bloco de imports do `enum`, já há `from enum import Enum`. Adicionar após a classe `ObjectiveType` (antes de `objective_type_enum`):

```python
class MatchStage(str, Enum):
    """Fase da partida numa liga. NULL = exhibition (POST /simulation/matches)."""
    GROUP = "GROUP"
    PLAYOFF = "PLAYOFF"
```

- Após `objective_type_enum = SAEnum(...)`:

```python
match_stage_enum = SAEnum(MatchStage, name="match_stage", metadata=Base.metadata)
```

- Adicionar `BigInteger` ao import de `sqlalchemy` (a lista já tem `Boolean, CheckConstraint, ...`).

- Em `class Match`, `__table_args__` — adicionar o índice parcial:

```python
    __table_args__ = (
        CheckConstraint(
            "team_season_home_id <> team_season_away_id", name="teams_differ"
        ),
        Index("idx_matches_season", "season_id"),
        Index(
            "idx_matches_league", "season_id", "stage", "round",
            postgresql_where=text("stage IS NOT NULL"),
        ),
    )
```

- Em `class Match`, após `narrative_log` e antes de `created_at`:

```python
    stage: Mapped[MatchStage | None] = mapped_column(match_stage_enum, nullable=True)
    round: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
```

- Ao fim do arquivo, novo model:

```python
class LeagueRun(Base):
    """Um run de simulação de liga por season (UNIQUE season_id). Guarda o root
    seed para reproduzir tie-breakers na leitura dos standings."""

    __tablename__ = "league_runs"
    __table_args__ = (
        UniqueConstraint("season_id", name="uq_league_runs_season_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    season_id: Mapped[int] = mapped_column(ForeignKey("seasons.id"))
    seed: Mapped[int] = mapped_column(BigInteger)
    champion_team_season_id: Mapped[int] = mapped_column(
        ForeignKey("team_seasons.id")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
```

- [ ] **Step 4: Rodar os asserts estruturais (agora passam, sem DB)**

Run: `cd backend && python -m pytest tests/competition/domain/test_entities_mapping.py -q`
Expected: PASS.

- [ ] **Step 5: Gerar a migration com autogenerate e revisar**

Run: `cd backend && docker compose -f ../docker-compose.yml up -d db && python -m alembic revision --autogenerate -m "liga completa: matches.stage/round + league_runs" --rev-id 0004`

Abrir o arquivo gerado `backend/alembic/versions/0004_*.py`. Renomear para `0004_liga_completa.py`. O corpo deve ficar assim (ajustar o que o autogenerate produziu — nomes de constraint via `op.f`, ordem):

```python
"""liga completa: matches.stage/round + league_runs

Adiciona `matches.stage` (ENUM match_stage: GROUP|PLAYOFF, nullable — NULL =
partida exhibition de POST /simulation/matches) e `matches.round` (SmallInteger
nullable: grupo=0, QF=1, SF=2, Final=3), com índice parcial
`idx_matches_league` em (season_id, stage, round) WHERE stage IS NOT NULL.

Cria `league_runs` (1 run por season, UNIQUE season_id) guardando o root seed
e o campeão. Autogerada de Base.metadata e revisada à mão.

Revision ID: 0004
Revises: 0003
Create Date: <deixar o que o autogenerate pôs>

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '0004'
down_revision: Union[str, Sequence[str], None] = '0003'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

match_stage = postgresql.ENUM('GROUP', 'PLAYOFF', name='match_stage')


def upgrade() -> None:
    match_stage.create(op.get_bind(), checkfirst=True)
    op.add_column(
        'matches',
        sa.Column('stage', match_stage, nullable=True),
    )
    op.add_column(
        'matches',
        sa.Column('round', sa.SmallInteger(), nullable=True),
    )
    op.create_index(
        'idx_matches_league', 'matches', ['season_id', 'stage', 'round'],
        unique=False, postgresql_where=sa.text('stage IS NOT NULL'),
    )
    op.create_table(
        'league_runs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('season_id', sa.Integer(), nullable=False),
        sa.Column('seed', sa.BigInteger(), nullable=False),
        sa.Column('champion_team_season_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True),
                  server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(
            ['season_id'], ['seasons.id'],
            name=op.f('fk_league_runs_season_id_seasons')),
        sa.ForeignKeyConstraint(
            ['champion_team_season_id'], ['team_seasons.id'],
            name=op.f('fk_league_runs_champion_team_season_id_team_seasons')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_league_runs')),
        sa.UniqueConstraint('season_id', name='uq_league_runs_season_id'),
    )


def downgrade() -> None:
    op.drop_table('league_runs')
    op.drop_index('idx_matches_league', table_name='matches',
                  postgresql_where=sa.text('stage IS NOT NULL'))
    op.drop_column('matches', 'round')
    op.drop_column('matches', 'stage')
    match_stage.drop(op.get_bind(), checkfirst=True)
```

- [ ] **Step 6: Aplicar e checar limpeza**

Run:
```bash
cd backend && python -m alembic upgrade head && python -m alembic check
```
Expected: `upgrade` roda sem erro; `alembic check` imprime `No new upgrade operations detected.`
Se `alembic check` acusar diff: alinhar o model ao DDL (nome de índice, `postgresql_where`, tipo de coluna) e re-rodar. Não editar a migration para “esconder” diff real.

- [ ] **Step 7: Atualizar `conftest.py`**

Em `backend/tests/conftest.py`:
- Comentário `# Todas as 17 tabelas do schema.` → `# Todas as 18 tabelas do schema.`
- `_ALL_TABLES`: adicionar `"league_runs",` como **primeira** entrada da tupla (é filha de `seasons`/`team_seasons`; `CASCADE` cobre, mas mantém ordem topológica).

- [ ] **Step 8: Atualizar `test_migrations.py`**

- `EXPECTED_TABLES`: adicionar `"league_runs"`.
- `test_expected_enums_exist`: adicionar `"match_stage"` ao set esperado.
- Adicionar:

```python
def test_matches_has_stage_round():
    from src.shared_kernel.database import engine

    cols = {c["name"]: c for c in inspect(engine).get_columns("matches")}
    assert "stage" in cols and cols["stage"]["nullable"] is True
    assert "round" in cols and cols["round"]["nullable"] is True
```

- [ ] **Step 9: Rodar a suíte db do schema**

Run: `cd backend && python -m pytest tests/test_migrations.py tests/competition -q`
Expected: PASS (todos).

- [ ] **Step 10: Commit**

```bash
git add backend/src/competition/domain/entities.py backend/alembic/versions/0004_liga_completa.py backend/tests/conftest.py backend/tests/test_migrations.py backend/tests/competition/domain/test_entities_mapping.py
git commit -m "feat(competition): migration 0004 — matches.stage/round + league_runs"
```

---

## Task 2: Domínio — `GroupStage`

**Files:**
- Create: `backend/src/competition/domain/league.py`
- Create: `backend/tests/competition/domain/test_league.py`
- Test: `backend/tests/competition/domain/test_league.py`

**Interfaces:**
- Produces:
  - `InvalidLeagueSize(Exception)` — attrs `n_teams: int`, `reason: str`.
  - `@dataclass(frozen=True) GroupMatchup` — `group: str`, `team_a_id: int`, `team_b_id: int`.
  - `@dataclass(frozen=True) GroupStagePlan` — `groups: dict[str, list[int]]`, `matchups: list[GroupMatchup]`.
  - `class GroupStage` — `@staticmethod build(team_ids: list[int]) -> GroupStagePlan`. `team_ids` já ordenado por rating desc. Split snake A,B,B,A,A,B,B,A…; round-robin simples por grupo. Levanta `InvalidLeagueSize` se `len < 6` ou algum grupo `< 3`.
- Consumes: nada.

- [ ] **Step 1: Testes falhando**

Criar `backend/tests/competition/domain/test_league.py`:

```python
import pytest

from src.competition.domain.league import (
    GroupMatchup,
    GroupStage,
    InvalidLeagueSize,
)


def test_split_snake_10_teams():
    plan = GroupStage.build(list(range(1, 11)))  # seeds 1..10
    assert plan.groups["A"] == [1, 4, 5, 8, 9]
    assert plan.groups["B"] == [2, 3, 6, 7, 10]


def test_split_snake_8_teams():
    plan = GroupStage.build(list(range(1, 9)))
    assert plan.groups["A"] == [1, 4, 5, 8]
    assert plan.groups["B"] == [2, 3, 6, 7]


def test_split_odd_group_a_gets_extra():
    plan = GroupStage.build(list(range(1, 10)))  # 9 teams
    assert len(plan.groups["A"]) == 5
    assert len(plan.groups["B"]) == 4


def test_round_robin_schedule_is_complete_and_intra_group():
    plan = GroupStage.build(list(range(1, 11)))
    per_group = {"A": 0, "B": 0}
    for m in plan.matchups:
        per_group[m.group] += 1
        assert m.team_a_id in plan.groups[m.group]
        assert m.team_b_id in plan.groups[m.group]
    assert per_group == {"A": 10, "B": 10}  # C(5,2)
    pairs = {frozenset((m.team_a_id, m.team_b_id)) for m in plan.matchups}
    assert len(pairs) == 20  # sem repetição


def test_rejects_fewer_than_six():
    with pytest.raises(InvalidLeagueSize) as ei:
        GroupStage.build([1, 2, 3, 4, 5])
    assert ei.value.n_teams == 5


def test_six_teams_allowed_degenerate():
    plan = GroupStage.build([1, 2, 3, 4, 5, 6])
    assert len(plan.groups["A"]) == 3 and len(plan.groups["B"]) == 3
    assert isinstance(plan.matchups[0], GroupMatchup)
```

- [ ] **Step 2: Ver falhar**

Run: `cd backend && python -m pytest tests/competition/domain/test_league.py -q`
Expected: FAIL (`ModuleNotFoundError: src.competition.domain.league`).

- [ ] **Step 3: Implementar**

Criar `backend/src/competition/domain/league.py`:

```python
"""Domínio puro do context 'competition' — liga: grupos, standings, bracket.

Sem ORM, sem I/O. Opera sobre `int` ids e dataclasses. O orquestrador
(application) simula as partidas e alimenta os resultados de volta.
Ver docs/superpowers/specs/2026-09-03-liga-completa-design.md.
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass


class InvalidLeagueSize(Exception):
    def __init__(self, n_teams: int, reason: str) -> None:
        self.n_teams = n_teams
        self.reason = reason
        super().__init__(f"{n_teams} times: {reason}")


@dataclass(frozen=True)
class GroupMatchup:
    group: str        # "A" | "B"
    team_a_id: int
    team_b_id: int


@dataclass(frozen=True)
class GroupStagePlan:
    groups: dict[str, list[int]]
    matchups: list[GroupMatchup]


class GroupStage:
    @staticmethod
    def build(team_ids: list[int]) -> GroupStagePlan:
        n = len(team_ids)
        if n < 6:
            raise InvalidLeagueSize(n, "liga precisa de ao menos 6 times")
        groups: dict[str, list[int]] = {"A": [], "B": []}
        for i, tid in enumerate(team_ids):
            pair = i // 2
            if i % 2 == 0:
                g = "A" if pair % 2 == 0 else "B"
            else:
                g = "B" if pair % 2 == 0 else "A"
            groups[g].append(tid)
        if len(groups["A"]) < 3 or len(groups["B"]) < 3:
            raise InvalidLeagueSize(n, "cada grupo precisa de ao menos 3 times")
        matchups: list[GroupMatchup] = []
        for g, ids in groups.items():
            for a, b in itertools.combinations(ids, 2):
                matchups.append(GroupMatchup(group=g, team_a_id=a, team_b_id=b))
        return GroupStagePlan(groups=groups, matchups=matchups)
```

- [ ] **Step 4: Ver passar**

Run: `cd backend && python -m pytest tests/competition/domain/test_league.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/src/competition/domain/league.py backend/tests/competition/domain/test_league.py
git commit -m "feat(competition): GroupStage — split snake + round-robin de grupo"
```

---

## Task 3: Domínio — `StandingsCalculator`

**Files:**
- Modify: `backend/src/competition/domain/league.py`
- Modify: `backend/tests/competition/domain/test_league.py`
- Test: `backend/tests/competition/domain/test_league.py`

**Interfaces:**
- Consumes: nada de outras tasks.
- Produces:
  - `@dataclass(frozen=True) SeriesResult` — `team_a_id: int`, `team_b_id: int`, `winner_id: int`, `games_a: int`, `games_b: int`.
  - `@dataclass(frozen=True) GroupStanding` — `team_season_id: int`, `wins: int`, `losses: int`, `games_won: int`, `games_lost: int`, `rank: int`.
  - `class StandingsCalculator` — `@staticmethod rank(group_team_ids: list[int], results: list[SeriesResult], seed: int) -> list[GroupStanding]`. Ordena: wins desc → head-to-head entre empatados → game diff desc → `numpy.random.default_rng(seed)` permutation dos empatados. Retorna standings ordenados, `rank` 1-based.

- [ ] **Step 1: Testes falhando** — adicionar a `test_league.py`:

```python
from src.competition.domain.league import (
    GroupStanding,
    SeriesResult,
    StandingsCalculator,
)


def _sr(a, b, winner, ga, gb):
    return SeriesResult(team_a_id=a, team_b_id=b, winner_id=winner, games_a=ga, games_b=gb)


def test_standings_orders_by_wins():
    ids = [1, 2, 3]
    results = [
        _sr(1, 2, 1, 2, 0),
        _sr(1, 3, 1, 2, 1),
        _sr(2, 3, 2, 2, 0),
    ]
    table = StandingsCalculator.rank(ids, results, seed=0)
    assert [s.team_season_id for s in table] == [1, 2, 3]
    assert [s.rank for s in table] == [1, 2, 3]
    assert table[0].wins == 2 and table[0].losses == 0


def test_standings_head_to_head_breaks_two_way_tie():
    # 1 e 2 ambos 1-1; 1 venceu o confronto direto
    ids = [1, 2, 3]
    results = [
        _sr(1, 2, 1, 2, 1),   # 1 bate 2
        _sr(1, 3, 3, 1, 2),   # 3 bate 1
        _sr(2, 3, 2, 2, 0),   # 2 bate 3
    ]
    table = StandingsCalculator.rank(ids, results, seed=0)
    # todos 1-1 -> 3-way; game diff: 3 tem +1, 2 tem 0, 1 tem -1... testar posição do 3
    assert table[0].team_season_id == 3


def test_standings_game_diff_breaks_tie():
    ids = [1, 2]
    results = [_sr(1, 2, 1, 2, 1)]  # empate em nada; 1 venceu
    # forçar empate de wins com um cenário 2-times não dá; usar 4 times
    ids = [1, 2, 3, 4]
    results = [
        _sr(1, 2, 1, 2, 0), _sr(1, 3, 1, 2, 0), _sr(1, 4, 4, 0, 2),
        _sr(2, 3, 2, 2, 1), _sr(2, 4, 4, 1, 2),
        _sr(3, 4, 3, 2, 1),
    ]
    # wins: 1->2, 2->1, 3->1, 4->2 ; 1 e 4 empatam em 2, 2 e 3 empatam em 1
    table = StandingsCalculator.rank(ids, results, seed=0)
    ranks = {s.team_season_id: s.rank for s in table}
    assert ranks[1] in (1, 2) and ranks[4] in (1, 2)
    assert ranks[2] in (3, 4) and ranks[3] in (3, 4)


def test_standings_seeded_shuffle_is_deterministic_and_seed_sensitive():
    # empate total: 3 times, cada um 1-1, game diff 0
    ids = [10, 20, 30]
    results = [
        _sr(10, 20, 10, 2, 1), _sr(20, 30, 20, 2, 1), _sr(30, 10, 30, 2, 1),
    ]
    a = [s.team_season_id for s in StandingsCalculator.rank(ids, results, seed=1)]
    b = [s.team_season_id for s in StandingsCalculator.rank(ids, results, seed=1)]
    assert a == b
    seeds = {tuple(s.team_season_id for s in StandingsCalculator.rank(ids, results, seed=k))
             for k in range(20)}
    assert len(seeds) > 1  # a seed muda a ordem em algum caso
```

- [ ] **Step 2: Ver falhar**

Run: `cd backend && python -m pytest tests/competition/domain/test_league.py -q`
Expected: FAIL (`ImportError: cannot import name 'StandingsCalculator'`).

- [ ] **Step 3: Implementar** — adicionar a `league.py`:

```python
import numpy as np


@dataclass(frozen=True)
class SeriesResult:
    team_a_id: int
    team_b_id: int
    winner_id: int
    games_a: int
    games_b: int


@dataclass(frozen=True)
class GroupStanding:
    team_season_id: int
    wins: int
    losses: int
    games_won: int
    games_lost: int
    rank: int


class StandingsCalculator:
    @staticmethod
    def rank(
        group_team_ids: list[int],
        results: list[SeriesResult],
        seed: int,
    ) -> list[GroupStanding]:
        wins = {t: 0 for t in group_team_ids}
        losses = {t: 0 for t in group_team_ids}
        gw = {t: 0 for t in group_team_ids}
        gl = {t: 0 for t in group_team_ids}
        for r in results:
            loser = r.team_b_id if r.winner_id == r.team_a_id else r.team_a_id
            wins[r.winner_id] += 1
            losses[loser] += 1
            gw[r.team_a_id] += r.games_a
            gl[r.team_a_id] += r.games_b
            gw[r.team_b_id] += r.games_b
            gl[r.team_b_id] += r.games_a

        def h2h(subset: list[int]) -> dict[int, int]:
            sub = {t: 0 for t in subset}
            members = set(subset)
            for r in results:
                if r.team_a_id in members and r.team_b_id in members:
                    sub[r.winner_id] += 1
            return sub

        rng = np.random.default_rng(seed)
        shuffled = list(rng.permutation(sorted(group_team_ids)))
        shuffle_key = {int(t): i for i, t in enumerate(shuffled)}

        ordered = sorted(group_team_ids, key=lambda t: -wins[t])
        final: list[int] = []
        for _, block_iter in itertools.groupby(ordered, key=lambda t: wins[t]):
            block = list(block_iter)
            if len(block) > 1:
                hh = h2h(block)
                block.sort(
                    key=lambda t: (-hh[t], -(gw[t] - gl[t]), shuffle_key[t])
                )
            final.extend(block)

        return [
            GroupStanding(
                team_season_id=t,
                wins=wins[t],
                losses=losses[t],
                games_won=gw[t],
                games_lost=gl[t],
                rank=i + 1,
            )
            for i, t in enumerate(final)
        ]
```

(Mover o `import numpy as np` para o topo do arquivo, junto de `import itertools`.)

- [ ] **Step 4: Ver passar**

Run: `cd backend && python -m pytest tests/competition/domain/test_league.py -q`
Expected: PASS. Se `test_standings_head_to_head_breaks_two_way_tie` falhar, revisar o cenário do teste (o comentário descreve o resultado esperado — 3 fica em 1º por game diff).

- [ ] **Step 5: Commit**

```bash
git add backend/src/competition/domain/league.py backend/tests/competition/domain/test_league.py
git commit -m "feat(competition): StandingsCalculator — wins/H2H/game-diff/sorteio semeado"
```

---

## Task 4: Domínio — `PlayoffBracket`

**Files:**
- Modify: `backend/src/competition/domain/league.py`
- Modify: `backend/tests/competition/domain/test_league.py`
- Test: `backend/tests/competition/domain/test_league.py`

**Interfaces:**
- Consumes: nada.
- Produces:
  - `@dataclass(frozen=True) FeedRef` — `from_slot: str`, `kind: str = "winner"`.
  - `TieSlot = int | FeedRef` (alias).
  - `@dataclass(frozen=True) PlayoffTie` — `round: int` (1=QF, 2=SF, 3=Final), `slot: str` (`"QF1"`,`"QF2"`,`"SF1"`,`"SF2"`,`"F"`), `fmt: str` (`"BO3"`|`"BO5"`), `a: TieSlot`, `b: TieSlot`.
  - `@dataclass(frozen=True) BracketPlan` — `ties: list[PlayoffTie]` (ordem topológica: QF1, QF2, SF1, SF2, F).
  - `class PlayoffBracket` — `@staticmethod build(qualified: dict[str, list[int]]) -> BracketPlan`. `qualified = {"A":[a1,a2,a3], "B":[b1,b2,b3]}`. Bracket cruzado fixo (spec §2.2): QF1 A2×B3, QF2 B2×A3, SF1 A1×winner(QF2), SF2 B1×winner(QF1), F winner(SF1)×winner(SF2).

- [ ] **Step 1: Testes falhando** — adicionar a `test_league.py`:

```python
from src.competition.domain.league import (
    BracketPlan,
    FeedRef,
    PlayoffBracket,
    PlayoffTie,
)


def test_bracket_structure():
    q = {"A": [1, 2, 3], "B": [4, 5, 6]}
    plan = PlayoffBracket.build(q)
    by_slot = {t.slot: t for t in plan.ties}
    assert [t.slot for t in plan.ties] == ["QF1", "QF2", "SF1", "SF2", "F"]
    assert (by_slot["QF1"].a, by_slot["QF1"].b) == (2, 6)   # A2 vs B3
    assert (by_slot["QF2"].a, by_slot["QF2"].b) == (5, 3)   # B2 vs A3
    assert by_slot["SF1"].a == 1 and by_slot["SF1"].b == FeedRef("QF2")
    assert by_slot["SF2"].a == 4 and by_slot["SF2"].b == FeedRef("QF1")
    assert by_slot["F"].a == FeedRef("SF1") and by_slot["F"].b == FeedRef("SF2")


def test_bracket_formats():
    plan = PlayoffBracket.build({"A": [1, 2, 3], "B": [4, 5, 6]})
    fmt = {t.slot: t.fmt for t in plan.ties}
    assert fmt == {"QF1": "BO3", "QF2": "BO3", "SF1": "BO3", "SF2": "BO3", "F": "BO5"}
    rounds = {t.slot: t.round for t in plan.ties}
    assert rounds == {"QF1": 1, "QF2": 1, "SF1": 2, "SF2": 2, "F": 3}
```

- [ ] **Step 2: Ver falhar**

Run: `cd backend && python -m pytest tests/competition/domain/test_league.py -q`
Expected: FAIL.

- [ ] **Step 3: Implementar** — adicionar a `league.py`:

```python
@dataclass(frozen=True)
class FeedRef:
    from_slot: str
    kind: str = "winner"


TieSlot = "int | FeedRef"


@dataclass(frozen=True)
class PlayoffTie:
    round: int
    slot: str
    fmt: str
    a: "int | FeedRef"
    b: "int | FeedRef"


@dataclass(frozen=True)
class BracketPlan:
    ties: list[PlayoffTie]


class PlayoffBracket:
    @staticmethod
    def build(qualified: dict[str, list[int]]) -> BracketPlan:
        a1, a2, a3 = qualified["A"]
        b1, b2, b3 = qualified["B"]
        return BracketPlan(ties=[
            PlayoffTie(round=1, slot="QF1", fmt="BO3", a=a2, b=b3),
            PlayoffTie(round=1, slot="QF2", fmt="BO3", a=b2, b=a3),
            PlayoffTie(round=2, slot="SF1", fmt="BO3", a=a1, b=FeedRef("QF2")),
            PlayoffTie(round=2, slot="SF2", fmt="BO3", a=b1, b=FeedRef("QF1")),
            PlayoffTie(round=3, slot="F", fmt="BO5",
                       a=FeedRef("SF1"), b=FeedRef("SF2")),
        ])
```

- [ ] **Step 4: Ver passar**

Run: `cd backend && python -m pytest tests/competition/domain/test_league.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/src/competition/domain/league.py backend/tests/competition/domain/test_league.py
git commit -m "feat(competition): PlayoffBracket — bracket cruzado QF/SF BO3, Final BO5"
```

---

## Task 5: Domínio — `assign_final_standings` + `split_groups_from_pairs`

**Files:**
- Modify: `backend/src/competition/domain/league.py`
- Modify: `backend/tests/competition/domain/test_league.py`
- Test: `backend/tests/competition/domain/test_league.py`

**Interfaces:**
- Consumes: `GroupStanding` (Task 3).
- Produces:
  - `@dataclass(frozen=True) ResolvedTie` — `slot: str`, `round: int`, `team_a_id: int`, `team_b_id: int`, `winner_id: int`.
  - `assign_final_standings(all_team_ids: list[int], standings: dict[str, list[GroupStanding]], resolved: list[ResolvedTie]) -> dict[int, int]` — bijeção com `1..N`. Regra spec §2.4: 1 campeão, 2 vice, 3–4 perdedores SF, 5–6 perdedores QF, 7..N não-classificados; ordenação de blocos por `(rank de grupo asc, game diff de grupo desc)`.
  - `split_groups_from_pairs(pairs: list[tuple[int, int]]) -> dict[str, list[int]]` — reconstrói `{"A":[...], "B":[...]}` das componentes conexas do grafo de confrontos (rótulo "A" = componente com o menor id). Usado pelos GET.

- [ ] **Step 1: Testes falhando** — adicionar a `test_league.py`:

```python
from src.competition.domain.league import (
    ResolvedTie,
    assign_final_standings,
    split_groups_from_pairs,
)


def _standing(tid, rank, gd):
    return GroupStanding(team_season_id=tid, wins=0, losses=0,
                         games_won=max(gd, 0), games_lost=max(-gd, 0), rank=rank)


def _full_standings():
    return {
        "A": [_standing(1, 1, 5), _standing(2, 2, 3), _standing(3, 3, 1),
              _standing(4, 4, -2), _standing(5, 5, -4)],
        "B": [_standing(6, 1, 5), _standing(7, 2, 3), _standing(8, 3, 1),
              _standing(9, 4, -2), _standing(10, 5, -4)],
    }


def _resolved(champion, runner, sf_losers, qf_losers):
    # QF1: 2 vs 8, QF2: 7 vs 3 ; SF1: 1 vs w(QF2), SF2: 6 vs w(QF1)
    return [
        ResolvedTie("QF1", 1, 2, 8, 2 if 8 in qf_losers else 8),
        ResolvedTie("QF2", 1, 7, 3, 7 if 3 in qf_losers else 3),
        ResolvedTie("SF1", 2, 1, 3, 1 if 3 in sf_losers else 3),
        ResolvedTie("SF2", 2, 6, 2, 6 if 2 in sf_losers else 2),
        ResolvedTie("F", 3, 1, 6, champion),
    ]


def test_final_standings_is_bijection_1_to_n():
    standings = _full_standings()
    resolved = _resolved(champion=1, runner=6, sf_losers={3, 2}, qf_losers={8, 7})
    out = assign_final_standings(list(range(1, 11)), standings, resolved)
    assert sorted(out.values()) == list(range(1, 11))
    assert out[1] == 1
    assert out[6] == 2
    assert {out[3], out[2]} == {3, 4}     # SF losers
    assert {out[8], out[7]} == {5, 6}     # QF losers
    assert {out[4], out[9], out[5], out[10]} == {7, 8, 9, 10}


def test_final_standings_non_qualified_ordered_by_group_rank():
    standings = _full_standings()
    resolved = _resolved(champion=1, runner=6, sf_losers={3, 2}, qf_losers={8, 7})
    out = assign_final_standings(list(range(1, 11)), standings, resolved)
    # rank 4 de cada grupo (4 e 9) vêm antes do rank 5 (5 e 10)
    assert max(out[4], out[9]) < min(out[5], out[10])


def test_split_groups_from_pairs():
    pairs = [(1, 4), (1, 5), (4, 5), (2, 3), (2, 6), (3, 6)]
    groups = split_groups_from_pairs(pairs)
    assert groups["A"] == [1, 4, 5]
    assert groups["B"] == [2, 3, 6]
```

- [ ] **Step 2: Ver falhar**

Run: `cd backend && python -m pytest tests/competition/domain/test_league.py -q`
Expected: FAIL.

- [ ] **Step 3: Implementar** — adicionar a `league.py`:

```python
@dataclass(frozen=True)
class ResolvedTie:
    slot: str
    round: int
    team_a_id: int
    team_b_id: int
    winner_id: int


def _loser(t: ResolvedTie) -> int:
    return t.team_a_id if t.winner_id == t.team_b_id else t.team_b_id


def assign_final_standings(
    all_team_ids: list[int],
    standings: dict[str, list[GroupStanding]],
    resolved: list[ResolvedTie],
) -> dict[int, int]:
    by_slot = {t.slot: t for t in resolved}
    final_tie = by_slot["F"]
    champion = final_tie.winner_id
    runner_up = _loser(final_tie)

    rank_of: dict[int, int] = {}
    gd_of: dict[int, int] = {}
    for group_standings in standings.values():
        for s in group_standings:
            rank_of[s.team_season_id] = s.rank
            gd_of[s.team_season_id] = s.games_won - s.games_lost

    def ordered(ids: list[int]) -> list[int]:
        return sorted(ids, key=lambda t: (rank_of.get(t, 99), -gd_of.get(t, 0), t))

    out: dict[int, int] = {champion: 1, runner_up: 2}
    for i, t in enumerate(ordered([_loser(by_slot["SF1"]), _loser(by_slot["SF2"])])):
        out[t] = 3 + i
    for i, t in enumerate(ordered([_loser(by_slot["QF1"]), _loser(by_slot["QF2"])])):
        out[t] = 5 + i

    placed = set(out)
    non_qualified = [t for t in all_team_ids if t not in placed]
    for i, t in enumerate(ordered(non_qualified)):
        out[t] = 7 + i
    return out


def split_groups_from_pairs(pairs: list[tuple[int, int]]) -> dict[str, list[int]]:
    adj: dict[int, set[int]] = {}
    for a, b in pairs:
        adj.setdefault(a, set()).add(b)
        adj.setdefault(b, set()).add(a)
    seen: set[int] = set()
    components: list[list[int]] = []
    for node in adj:
        if node in seen:
            continue
        stack = [node]
        comp: list[int] = []
        while stack:
            x = stack.pop()
            if x in seen:
                continue
            seen.add(x)
            comp.append(x)
            stack.extend(adj[x] - seen)
        components.append(sorted(comp))
    components.sort(key=lambda c: c[0])
    labels = ["A", "B", "C", "D"]
    return {labels[i]: comp for i, comp in enumerate(components)}
```

- [ ] **Step 4: Ver passar**

Run: `cd backend && python -m pytest tests/competition/domain/test_league.py -q`
Expected: PASS (todo o arquivo).

- [ ] **Step 5: Commit**

```bash
git add backend/src/competition/domain/league.py backend/tests/competition/domain/test_league.py
git commit -m "feat(competition): assign_final_standings + split_groups_from_pairs"
```

---

## Task 6: Writer — `stage`/`round` opcionais

**Files:**
- Modify: `backend/src/simulation/infrastructure/sqlalchemy/simulated_match_writer.py`
- Modify: `backend/src/simulation/application/ports.py`
- Modify: `backend/tests/simulation/infrastructure/test_simulated_match_writer.py`
- Test: `backend/tests/simulation/infrastructure/test_simulated_match_writer.py`

**Interfaces:**
- Consumes: `MatchStage` de `competition.domain.entities` (Task 1).
- Produces:
  - `SqlAlchemySimulatedMatchWriter.persist(self, sim: SimulatedMatch, *, stage: str | None = None, round: int | None = None) -> int`. `stage` aceita `"GROUP"`/`"PLAYOFF"` (str) ou `None`. Grava `Match.stage` / `Match.round`. Default `None`/`None` = comportamento atual (exhibition).
  - `SimulatedMatchWriter` Protocol — assinatura idem.

- [ ] **Step 1: Testes falhando** — adicionar a `test_simulated_match_writer.py`:

```python
def test_persists_stage_and_round(db_session, two_team_seasons_same_season):
    ctx = two_team_seasons_same_season
    strength = _FakeStrength({ctx["a"]: ctx["season_id"], ctx["b"]: ctx["season_id"]})
    writer = SqlAlchemySimulatedMatchWriter(db_session, strength)
    match_id = writer.persist(
        _sim(ctx["a"], ctx["b"], [True, True], winner_is_a=True),
        stage="GROUP", round=0,
    )
    db_session.flush()
    match = db_session.get(Match, match_id)
    assert match.stage.value == "GROUP"
    assert match.round == 0


def test_stage_defaults_to_null(db_session, two_team_seasons_same_season):
    ctx = two_team_seasons_same_season
    strength = _FakeStrength({ctx["a"]: ctx["season_id"], ctx["b"]: ctx["season_id"]})
    writer = SqlAlchemySimulatedMatchWriter(db_session, strength)
    match_id = writer.persist(_sim(ctx["a"], ctx["b"], [True, True], winner_is_a=True))
    db_session.flush()
    assert db_session.get(Match, match_id).stage is None
```

- [ ] **Step 2: Ver falhar**

Run: `cd backend && python -m pytest tests/simulation/infrastructure/test_simulated_match_writer.py -q`
Expected: FAIL (`TypeError: persist() got an unexpected keyword argument 'stage'`).

- [ ] **Step 3: Implementar**

Em `backend/src/simulation/infrastructure/sqlalchemy/simulated_match_writer.py`:

```python
    def persist(
        self,
        sim: SimulatedMatch,
        *,
        stage: str | None = None,
        round: int | None = None,
    ) -> int:
        sid_a = self._strength.season_id(sim.team_season_a_id)
        sid_b = self._strength.season_id(sim.team_season_b_id)
        match_season_id = sid_a if sid_a == sid_b else None

        a, b = sim.team_season_a_id, sim.team_season_b_id
        match = Match(
            season_id=match_season_id,
            team_season_home_id=a,
            team_season_away_id=b,
            match_date=date.today(),
            format=sim.match_format,
            winner_team_season_id=(a if sim.winner_is_a else b),
            is_simulated=True,
            narrative_log=list(sim.narrative_log),
            stage=stage,
            round=round,
        )
        self._session.add(match)
        self._session.flush()
        # ... resto inalterado
```

(SQLAlchemy aceita a string `"GROUP"` diretamente na coluna `SAEnum` — não precisa importar `MatchStage` aqui. Se o reviewer preferir o enum, importar `from src.competition.domain.entities import MatchStage` e converter; não é obrigatório.)

Em `backend/src/simulation/application/ports.py`:

```python
@runtime_checkable
class SimulatedMatchWriter(Protocol):
    def persist(
        self, sim: SimulatedMatch, *, stage: str | None = None, round: int | None = None
    ) -> int: ...   # -> match_id; não commita
```

- [ ] **Step 4: Ver passar**

Run: `cd backend && python -m pytest tests/simulation/infrastructure/test_simulated_match_writer.py -q`
Expected: PASS (inclusive `test_satisfies_protocol`).

- [ ] **Step 5: Regressão de simulation**

Run: `cd backend && python -m pytest tests/simulation -q`
Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add backend/src/simulation/infrastructure/sqlalchemy/simulated_match_writer.py backend/src/simulation/application/ports.py backend/tests/simulation/infrastructure/test_simulated_match_writer.py
git commit -m "feat(simulation): writer aceita stage/round opcionais (default NULL)"
```

---

## Task 7: Port + `SqlAlchemyLeagueRepository`

**Files:**
- Create: `backend/src/competition/application/ports.py`
- Create: `backend/src/competition/infrastructure/sqlalchemy/__init__.py`
- Create: `backend/src/competition/infrastructure/sqlalchemy/league_repository.py`
- Create: `backend/tests/competition/infrastructure/__init__.py`
- Create: `backend/tests/competition/infrastructure/sqlalchemy/__init__.py`
- Create: `backend/tests/competition/infrastructure/sqlalchemy/test_league_repository.py`
- Test: `backend/tests/competition/infrastructure/sqlalchemy/test_league_repository.py`

**Interfaces:**
- Consumes: `LeagueRun`, `Match`, `Game`, `MatchStage` (Task 1); `TeamSeason` (`src.roster.domain.entities`); `TeamSeasonOverall` (`src.rating.domain.entities`).
- Produces:
  - `@dataclass(frozen=True) LeagueRunView` — `season_id: int`, `seed: int`, `champion_team_season_id: int`, `created_at: datetime`.
  - `@dataclass(frozen=True) PersistedSeries` — `match_id: int`, `stage: str`, `round: int`, `team_a_id: int`, `team_b_id: int`, `winner_id: int`, `games_a: int`, `games_b: int`.
  - `@runtime_checkable class LeagueRepository(Protocol)` — métodos:
    - `run_exists(self, season_id: int) -> bool`
    - `team_seasons_ranked(self, season_id: int) -> list[int]` (por `team_season_overall.geral` desc, tie por `team_seasons.id` asc; inner join — só times com cache)
    - `set_final_standings(self, standings: dict[int, int]) -> None`
    - `record_run(self, season_id: int, seed: int, champion_team_season_id: int) -> None`
    - `wipe_league(self, season_id: int) -> None`
    - `load_run(self, season_id: int) -> LeagueRunView | None`
    - `load_league_series(self, season_id: int) -> list[PersistedSeries]`
  - `class SqlAlchemyLeagueRepository` — impl; `__init__(self, session: Session)`. Não commita (só `flush` onde precisa de id).

- [ ] **Step 1: Testes falhando**

Criar `backend/tests/competition/infrastructure/sqlalchemy/test_league_repository.py`:

```python
import datetime as dt

import pytest

from src.competition.application.ports import LeagueRepository
from src.competition.domain.entities import Game, Match, MatchStage
from src.competition.infrastructure.sqlalchemy.league_repository import (
    SqlAlchemyLeagueRepository,
)
from src.rating.domain.entities import TeamSeasonOverall
from src.roster.domain.entities import League, Region, Season, Team, TeamSeason

pytestmark = pytest.mark.db


@pytest.fixture
def season_with_two_teams(db_session):
    kr = Region(name="Korea", code="KR")
    db_session.add(kr)
    db_session.flush()
    lg = League(region_id=kr.id, name="LCK", tier=1)
    db_session.add(lg)
    db_session.flush()
    s = Season(league_id=lg.id, year=2024, split_name="Spring",
              patch_start="14.1", patch_end="14.8", start_date=dt.date(2024, 1, 15))
    db_session.add(s)
    db_session.flush()
    ids = []
    for code, geral in (("T1", 90.0), ("GEN", 80.0)):
        t = Team(name=code, short_code=code, region_id=kr.id)
        db_session.add(t)
        db_session.flush()
        ts = TeamSeason(team_id=t.id, season_id=s.id)
        db_session.add(ts)
        db_session.flush()
        db_session.add(TeamSeasonOverall(
            team_season_id=ts.id, geral=geral,
            role_overalls={"TOP": geral}, source_watermark=dt.datetime(2024, 1, 1)))
        ids.append(ts.id)
    db_session.flush()
    return {"season_id": s.id, "ts": ids}


def test_satisfies_protocol(db_session):
    assert isinstance(SqlAlchemyLeagueRepository(db_session), LeagueRepository)


def test_team_seasons_ranked_orders_by_geral_desc(db_session, season_with_two_teams):
    ctx = season_with_two_teams
    repo = SqlAlchemyLeagueRepository(db_session)
    assert repo.team_seasons_ranked(ctx["season_id"]) == ctx["ts"]  # T1(90) antes de GEN(80)


def test_run_exists_and_record_run(db_session, season_with_two_teams):
    ctx = season_with_two_teams
    repo = SqlAlchemyLeagueRepository(db_session)
    assert repo.run_exists(ctx["season_id"]) is False
    repo.record_run(ctx["season_id"], seed=42, champion_team_season_id=ctx["ts"][0])
    assert repo.run_exists(ctx["season_id"]) is True
    view = repo.load_run(ctx["season_id"])
    assert view.seed == 42 and view.champion_team_season_id == ctx["ts"][0]


def test_set_final_standings(db_session, season_with_two_teams):
    ctx = season_with_two_teams
    repo = SqlAlchemyLeagueRepository(db_session)
    repo.set_final_standings({ctx["ts"][0]: 1, ctx["ts"][1]: 2})
    db_session.flush()
    got = {ts.id: ts.final_standing
           for ts in db_session.query(TeamSeason).filter_by(season_id=ctx["season_id"])}
    assert got == {ctx["ts"][0]: 1, ctx["ts"][1]: 2}


def test_load_league_series_and_wipe(db_session, season_with_two_teams):
    ctx = season_with_two_teams
    a, b = ctx["ts"]
    # exhibition (stage NULL) — não deve ser tocada pelo wipe nem lida
    exhib = Match(season_id=ctx["season_id"], team_season_home_id=a, team_season_away_id=b,
                  match_date=dt.date(2024, 2, 1), winner_team_season_id=a, is_simulated=True)
    grp = Match(season_id=ctx["season_id"], team_season_home_id=a, team_season_away_id=b,
                match_date=dt.date(2024, 2, 2), winner_team_season_id=a, is_simulated=True,
                stage=MatchStage.GROUP, round=0)
    db_session.add_all([exhib, grp])
    db_session.flush()
    db_session.add_all([
        Game(match_id=grp.id, game_number=1, patch="14.1", blue_side_team_season_id=a,
             winner_team_season_id=a),
        Game(match_id=grp.id, game_number=2, patch="14.1", blue_side_team_season_id=b,
             winner_team_season_id=a),
    ])
    db_session.flush()

    repo = SqlAlchemyLeagueRepository(db_session)
    series = repo.load_league_series(ctx["season_id"])
    assert len(series) == 1
    assert series[0].stage == "GROUP" and series[0].round == 0
    assert (series[0].games_a, series[0].games_b) == (2, 0)

    repo.record_run(ctx["season_id"], seed=1, champion_team_season_id=a)
    repo.set_final_standings({a: 1, b: 2})
    db_session.flush()
    repo.wipe_league(ctx["season_id"])
    db_session.flush()
    assert repo.load_league_series(ctx["season_id"]) == []
    assert repo.run_exists(ctx["season_id"]) is False
    assert db_session.get(Match, exhib.id) is not None       # exhibition intacta
    assert db_session.get(Match, grp.id) is None
```

- [ ] **Step 2: Ver falhar**

Run: `cd backend && python -m pytest tests/competition/infrastructure -q`
Expected: FAIL (`ModuleNotFoundError`).

- [ ] **Step 3: Criar os `__init__.py` vazios**

`backend/src/competition/infrastructure/sqlalchemy/__init__.py`,
`backend/tests/competition/infrastructure/__init__.py`,
`backend/tests/competition/infrastructure/sqlalchemy/__init__.py` — arquivos vazios.

- [ ] **Step 4: Implementar o port**

Criar `backend/src/competition/application/ports.py`:

```python
"""Portas do bounded context 'competition' — sem import de SQLAlchemy."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol, runtime_checkable


@dataclass(frozen=True)
class LeagueRunView:
    season_id: int
    seed: int
    champion_team_season_id: int
    created_at: datetime


@dataclass(frozen=True)
class PersistedSeries:
    match_id: int
    stage: str
    round: int
    team_a_id: int
    team_b_id: int
    winner_id: int
    games_a: int
    games_b: int


@runtime_checkable
class LeagueRepository(Protocol):
    def run_exists(self, season_id: int) -> bool: ...
    def team_seasons_ranked(self, season_id: int) -> list[int]: ...
    def set_final_standings(self, standings: dict[int, int]) -> None: ...
    def record_run(
        self, season_id: int, seed: int, champion_team_season_id: int
    ) -> None: ...
    def wipe_league(self, season_id: int) -> None: ...
    def load_run(self, season_id: int) -> LeagueRunView | None: ...
    def load_league_series(self, season_id: int) -> list[PersistedSeries]: ...
```

- [ ] **Step 5: Implementar o adapter**

Criar `backend/src/competition/infrastructure/sqlalchemy/league_repository.py`:

```python
"""Implementação SQLAlchemy de LeagueRepository."""
from __future__ import annotations

from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from src.competition.application.ports import (
    LeagueRepository,
    LeagueRunView,
    PersistedSeries,
)
from src.competition.domain.entities import Game, LeagueRun, Match
from src.rating.domain.entities import TeamSeasonOverall
from src.roster.domain.entities import TeamSeason


class SqlAlchemyLeagueRepository(LeagueRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def run_exists(self, season_id: int) -> bool:
        return bool(
            self._session.scalar(
                select(func.count())
                .select_from(LeagueRun)
                .where(LeagueRun.season_id == season_id)
            )
        )

    def team_seasons_ranked(self, season_id: int) -> list[int]:
        return list(
            self._session.scalars(
                select(TeamSeason.id)
                .join(
                    TeamSeasonOverall,
                    TeamSeasonOverall.team_season_id == TeamSeason.id,
                )
                .where(TeamSeason.season_id == season_id)
                .order_by(TeamSeasonOverall.geral.desc(), TeamSeason.id)
            )
        )

    def set_final_standings(self, standings: dict[int, int]) -> None:
        for team_season_id, standing in standings.items():
            self._session.execute(
                update(TeamSeason)
                .where(TeamSeason.id == team_season_id)
                .values(final_standing=standing)
            )

    def record_run(
        self, season_id: int, seed: int, champion_team_season_id: int
    ) -> None:
        self._session.add(
            LeagueRun(
                season_id=season_id,
                seed=seed,
                champion_team_season_id=champion_team_season_id,
            )
        )
        self._session.flush()

    def wipe_league(self, season_id: int) -> None:
        match_ids = list(
            self._session.scalars(
                select(Match.id).where(
                    Match.season_id == season_id, Match.stage.is_not(None)
                )
            )
        )
        if match_ids:
            self._session.execute(delete(Game).where(Game.match_id.in_(match_ids)))
            self._session.execute(delete(Match).where(Match.id.in_(match_ids)))
        self._session.execute(
            delete(LeagueRun).where(LeagueRun.season_id == season_id)
        )
        self._session.execute(
            update(TeamSeason)
            .where(TeamSeason.season_id == season_id)
            .values(final_standing=None)
        )

    def load_run(self, season_id: int) -> LeagueRunView | None:
        row = self._session.execute(
            select(
                LeagueRun.season_id,
                LeagueRun.seed,
                LeagueRun.champion_team_season_id,
                LeagueRun.created_at,
            ).where(LeagueRun.season_id == season_id)
        ).first()
        return LeagueRunView(*row) if row is not None else None

    def load_league_series(self, season_id: int) -> list[PersistedSeries]:
        rows = self._session.execute(
            select(
                Match.id,
                Match.stage,
                Match.round,
                Match.team_season_home_id,
                Match.team_season_away_id,
                Match.winner_team_season_id,
            )
            .where(Match.season_id == season_id, Match.stage.is_not(None))
            .order_by(Match.round, Match.id)
        ).all()
        out: list[PersistedSeries] = []
        for mid, stage, rnd, home, away, winner in rows:
            game_winners = list(
                self._session.scalars(
                    select(Game.winner_team_season_id).where(Game.match_id == mid)
                )
            )
            out.append(
                PersistedSeries(
                    match_id=mid,
                    stage=stage.value,
                    round=rnd,
                    team_a_id=home,
                    team_b_id=away,
                    winner_id=winner,
                    games_a=sum(1 for w in game_winners if w == home),
                    games_b=sum(1 for w in game_winners if w == away),
                )
            )
        return out
```

- [ ] **Step 6: Ver passar**

Run: `cd backend && python -m pytest tests/competition/infrastructure -q`
Expected: PASS.

- [ ] **Step 7: Commit**

```bash
git add backend/src/competition/application/ports.py backend/src/competition/infrastructure/ backend/tests/competition/infrastructure/
git commit -m "feat(competition): LeagueRepository port + adapter SQLAlchemy"
```

---

## Task 8: `LeagueOrchestrator`

**Files:**
- Create: `backend/src/competition/application/league_orchestrator.py`
- Create: `backend/tests/competition/application/__init__.py`
- Create: `backend/tests/competition/application/test_league_orchestrator.py`
- Test: `backend/tests/competition/application/test_league_orchestrator.py`

**Interfaces:**
- Consumes:
  - domínio: `GroupStage`, `StandingsCalculator`, `PlayoffBracket`, `assign_final_standings`, `SeriesResult`, `ResolvedTie`, `GroupStanding`, `FeedRef`, `InvalidLeagueSize` (Tasks 2–5).
  - `LeagueRepository` (Task 7).
  - `RatingService` (`src.rating.application.rating_service`) — `.recompute(season_id) -> RecomputeReport` (attrs `recomputed: int`, `skipped: list[SkippedTeamSeason]` com `.team_season_id`, `.reason`).
  - `MatchSimulator` (`src.simulation.application.match_simulator`) — `.simulate(a, b, fmt: MatchFormat, seed: int | None) -> SimulatedMatch` (attrs `winner_is_a: bool`, props `wins_a`, `wins_b`).
  - `SimulatedMatchWriter` — `.persist(sim, *, stage, round) -> int` (Task 6).
  - `MatchFormat` (`src.shared_kernel.value_objects`).
- Produces:
  - `@dataclass(frozen=True) TieResult` — `slot: str`, `round: int`, `team_a_id: int`, `team_b_id: int`, `winner_id: int`, `match_id: int`.
  - `@dataclass(frozen=True) LeagueResult` — `season_id: int`, `seed: int`, `champion_team_season_id: int`, `groups: dict[str, list[GroupStanding]]`, `playoff: list[TieResult]`, `final_standings: dict[int, int]`.
  - `LeagueNotReady(Exception)` — `skipped: list[tuple[int, str]]`.
  - `SeasonHasNoTeams(Exception)`.
  - `LeagueAlreadySimulated(Exception)` — `season_id: int`.
  - `class LeagueOrchestrator` — `__init__(self, rating_service, match_simulator, match_writer, league_repo)`; `simulate(self, season_id: int, seed: int | None, force: bool = False) -> LeagueResult`.
  - `_derive(root: int, tag: str, key: object) -> int` — módulo-level, determinístico.

- [ ] **Step 1: Teste falhando**

Criar `backend/tests/competition/application/test_league_orchestrator.py`:

```python
import pytest

from scripts.seed.generate import generate
from scripts.seed.load import load
from scripts.seed.config import SeedConfig
from src.competition.application.league_orchestrator import (
    LeagueAlreadySimulated,
    LeagueNotReady,
    LeagueOrchestrator,
    _derive,
)
from src.competition.application.ports import LeagueRunView
from src.competition.domain.entities import Match, MatchStage
from src.competition.infrastructure.sqlalchemy.league_repository import (
    SqlAlchemyLeagueRepository,
)
from src.rating.application.rating_service import RatingService
from src.rating.infrastructure.sqlalchemy.overall_cache_repo import (
    SqlAlchemyOverallCacheRepo,
)
from src.rating.infrastructure.sqlalchemy.team_season_directory import (
    SqlAlchemyTeamSeasonDirectory,
)
from src.performance.infrastructure.sqlalchemy.player_season_repository import (
    SqlAlchemyPlayerSeasonRepository,
)
from src.roster.domain.entities import TeamSeason
from src.simulation.application.match_simulator import MatchSimulator
from src.simulation.infrastructure.sqlalchemy.chemistry_roster_source import (
    SqlAlchemyChemistryRosterSource,
)
from src.simulation.infrastructure.sqlalchemy.simulated_match_writer import (
    SqlAlchemySimulatedMatchWriter,
)
from src.simulation.infrastructure.sqlalchemy.team_strength_source import (
    SqlAlchemyTeamStrengthSource,
)
from sqlalchemy import select

pytestmark = pytest.mark.db


def _orchestrator(session):
    rating = RatingService(
        SqlAlchemyPlayerSeasonRepository(session),
        SqlAlchemyTeamSeasonDirectory(session),
        SqlAlchemyOverallCacheRepo(session),
    )
    strength = SqlAlchemyTeamStrengthSource(session)
    chem = SqlAlchemyChemistryRosterSource(session)
    simulator = MatchSimulator(strength, chem)
    writer = SqlAlchemySimulatedMatchWriter(session, strength)
    repo = SqlAlchemyLeagueRepository(session)
    return LeagueOrchestrator(rating, simulator, writer, repo)


@pytest.fixture
def seeded(db_session):
    # 1 liga, 1 season, 10 times, rosters completos
    cfg = SeedConfig(regions=("LCK",), seasons_per_league=1, teams_per_season=10)
    load(db_session, generate(cfg))
    db_session.flush()
    season_id = db_session.scalar(select(TeamSeason.season_id).limit(1))
    return {"season_id": season_id}


def test_derive_is_deterministic_and_distinct():
    assert _derive(42, "G", 0) == _derive(42, "G", 0)
    assert _derive(42, "G", 0) != _derive(42, "G", 1)
    assert _derive(42, "G", 0) != _derive(42, "P", "QF1")


def test_simulate_full_league(db_session, seeded):
    sid = seeded["season_id"]
    result = _orchestrator(db_session).simulate(sid, seed=42)

    assert result.seed == 42
    assert len(result.groups["A"]) == 5 and len(result.groups["B"]) == 5
    assert len(result.playoff) == 5
    assert sorted(result.final_standings.values()) == list(range(1, 11))
    assert result.final_standings[result.champion_team_season_id] == 1

    matches = list(db_session.scalars(
        select(Match).where(Match.season_id == sid, Match.stage.is_not(None))
    ))
    group_matches = [m for m in matches if m.stage == MatchStage.GROUP]
    playoff_matches = [m for m in matches if m.stage == MatchStage.PLAYOFF]
    assert len(group_matches) == 20 and all(m.round == 0 for m in group_matches)
    assert sorted(m.round for m in playoff_matches) == [1, 1, 2, 2, 3]

    fs = {ts.id: ts.final_standing
          for ts in db_session.query(TeamSeason).filter_by(season_id=sid)}
    assert sorted(fs.values()) == list(range(1, 11))


def test_simulate_is_deterministic(db_session, seeded):
    sid = seeded["season_id"]
    r1 = _orchestrator(db_session).simulate(sid, seed=7)
    _orchestrator(db_session).simulate(sid, seed=7, force=True)
    r2 = _orchestrator(db_session).simulate(sid, seed=7, force=True)
    assert r1.champion_team_season_id == r2.champion_team_season_id
    assert r1.final_standings == r2.final_standings


def test_idempotency_without_force(db_session, seeded):
    sid = seeded["season_id"]
    _orchestrator(db_session).simulate(sid, seed=1)
    with pytest.raises(LeagueAlreadySimulated):
        _orchestrator(db_session).simulate(sid, seed=1)


def test_force_preserves_exhibition(db_session, seeded):
    sid = seeded["season_id"]
    orch = _orchestrator(db_session)
    ts_ids = SqlAlchemyLeagueRepository(db_session).team_seasons_ranked(sid)
    exhib = Match(season_id=sid, team_season_home_id=ts_ids[0],
                  team_season_away_id=ts_ids[1], match_date=__import__("datetime").date.today(),
                  winner_team_season_id=ts_ids[0], is_simulated=True)
    db_session.add(exhib)
    db_session.flush()
    exhib_id = exhib.id
    orch.simulate(sid, seed=1)
    _orchestrator(db_session).simulate(sid, seed=2, force=True)
    assert db_session.get(Match, exhib_id) is not None
```

Nota: se o `generate(cfg)` com `SeedConfig(regions=("LCK",), seasons_per_league=1)` produzir mais de uma season ou menos de 10 team_seasons, ajustar a fixture (o gerador cria 1 liga por região e `seasons_per_league` seasons). O objetivo: uma season com 10 team_seasons de roster completo.

- [ ] **Step 2: Ver falhar**

Run: `cd backend && python -m pytest tests/competition/application -q`
Expected: FAIL (`ModuleNotFoundError`).

- [ ] **Step 3: Implementar**

Criar `backend/src/competition/application/league_orchestrator.py`:

```python
"""LeagueOrchestrator — simula uma season inteira: grupos + playoff + standings."""
from __future__ import annotations

import zlib
from dataclasses import dataclass

import numpy as np

from src.competition.application.ports import LeagueRepository
from src.competition.domain.league import (
    BracketPlan,
    FeedRef,
    GroupStage,
    GroupStanding,
    PlayoffBracket,
    ResolvedTie,
    SeriesResult,
    StandingsCalculator,
    assign_final_standings,
)
from src.rating.application.rating_service import RatingService
from src.shared_kernel.value_objects import MatchFormat
from src.simulation.application.match_simulator import MatchSimulator
from src.simulation.application.ports import SimulatedMatchWriter

_MASK63 = 0x7FFFFFFFFFFFFFFF


def _derive(root: int, tag: str, key: object) -> int:
    h = zlib.crc32(f"{tag}:{key}".encode())
    state = np.random.SeedSequence([root & _MASK63, h]).generate_state(
        1, dtype=np.uint64
    )[0]
    return int(state) & _MASK63


@dataclass(frozen=True)
class TieResult:
    slot: str
    round: int
    team_a_id: int
    team_b_id: int
    winner_id: int
    match_id: int


@dataclass(frozen=True)
class LeagueResult:
    season_id: int
    seed: int
    champion_team_season_id: int
    groups: dict[str, list[GroupStanding]]
    playoff: list[TieResult]
    final_standings: dict[int, int]


class LeagueNotReady(Exception):
    def __init__(self, skipped: list[tuple[int, str]]) -> None:
        self.skipped = skipped
        super().__init__(f"rating incompleto para {len(skipped)} team_seasons")


class SeasonHasNoTeams(Exception):
    def __init__(self, season_id: int) -> None:
        self.season_id = season_id
        super().__init__(f"season {season_id} sem team_seasons com rating")


class LeagueAlreadySimulated(Exception):
    def __init__(self, season_id: int) -> None:
        self.season_id = season_id
        super().__init__(
            f"season {season_id} já tem league_run — use force=True para re-simular"
        )


_FMT = {"BO3": MatchFormat.BO3, "BO5": MatchFormat.BO5}


class LeagueOrchestrator:
    def __init__(
        self,
        rating_service: RatingService,
        match_simulator: MatchSimulator,
        match_writer: SimulatedMatchWriter,
        league_repo: LeagueRepository,
    ) -> None:
        self._rating = rating_service
        self._sim = match_simulator
        self._writer = match_writer
        self._repo = league_repo

    def simulate(
        self, season_id: int, seed: int | None, force: bool = False
    ) -> LeagueResult:
        if self._repo.run_exists(season_id):
            if not force:
                raise LeagueAlreadySimulated(season_id)
            self._repo.wipe_league(season_id)

        report = self._rating.recompute(season_id)
        if report.skipped:
            raise LeagueNotReady(
                [(s.team_season_id, s.reason) for s in report.skipped]
            )

        ranked = self._repo.team_seasons_ranked(season_id)
        if not ranked:
            raise SeasonHasNoTeams(season_id)

        root = seed if seed is not None else int(
            np.random.SeedSequence().entropy & _MASK63
        )

        plan = GroupStage.build(ranked)
        group_results: dict[str, list[SeriesResult]] = {g: [] for g in plan.groups}
        for i, m in enumerate(plan.matchups):
            sub = self._sim.simulate(
                m.team_a_id, m.team_b_id, MatchFormat.BO3, seed=_derive(root, "G", i)
            )
            self._writer.persist(sub, stage="GROUP", round=0)
            winner = m.team_a_id if sub.winner_is_a else m.team_b_id
            group_results[m.group].append(
                SeriesResult(
                    team_a_id=m.team_a_id,
                    team_b_id=m.team_b_id,
                    winner_id=winner,
                    games_a=sub.wins_a,
                    games_b=sub.wins_b,
                )
            )

        standings = {
            g: StandingsCalculator.rank(ids, group_results[g], root)
            for g, ids in plan.groups.items()
        }
        qualified = {
            g: [s.team_season_id for s in standings[g][:3]] for g in ("A", "B")
        }

        bracket: BracketPlan = PlayoffBracket.build(qualified)
        winners: dict[str, int] = {}
        playoff: list[TieResult] = []
        for tie in bracket.ties:
            a_id = tie.a if isinstance(tie.a, int) else winners[tie.a.from_slot]
            b_id = tie.b if isinstance(tie.b, int) else winners[tie.b.from_slot]
            sub = self._sim.simulate(
                a_id, b_id, _FMT[tie.fmt], seed=_derive(root, "P", tie.slot)
            )
            match_id = self._writer.persist(
                sub, stage="PLAYOFF", round=tie.round
            )
            winner = a_id if sub.winner_is_a else b_id
            winners[tie.slot] = winner
            playoff.append(
                TieResult(
                    slot=tie.slot,
                    round=tie.round,
                    team_a_id=a_id,
                    team_b_id=b_id,
                    winner_id=winner,
                    match_id=match_id,
                )
            )

        champion = winners["F"]
        resolved = [
            ResolvedTie(
                slot=t.slot,
                round=t.round,
                team_a_id=t.team_a_id,
                team_b_id=t.team_b_id,
                winner_id=t.winner_id,
            )
            for t in playoff
        ]
        final_standings = assign_final_standings(ranked, standings, resolved)

        self._repo.set_final_standings(final_standings)
        self._repo.record_run(season_id, root, champion)

        return LeagueResult(
            season_id=season_id,
            seed=root,
            champion_team_season_id=champion,
            groups=standings,
            playoff=playoff,
            final_standings=final_standings,
        )
```

- [ ] **Step 4: Ver passar**

Run: `cd backend && python -m pytest tests/competition/application -q`
Expected: PASS. Ajustar a fixture `seeded` se o gerador não der exatamente 1 season × 10 team_seasons (ver nota no Step 1).

- [ ] **Step 5: Regressão**

Run: `cd backend && python -m pytest tests/competition tests/simulation tests/rating -q`
Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add backend/src/competition/application/league_orchestrator.py backend/tests/competition/application/
git commit -m "feat(competition): LeagueOrchestrator — grupos + playoff + final standings"
```

---

## Task 9: API — router `competition` + docs

**Files:**
- Create: `backend/interfaces/api/routers/competition.py`
- Modify: `backend/interfaces/api/main.py`
- Create: `backend/tests/interfaces/__init__.py` (se ausente)
- Create: `backend/tests/interfaces/test_competition_api.py`
- Modify: `CLAUDE.md`
- Modify: `README.md` (se listar endpoints)
- Test: `backend/tests/interfaces/test_competition_api.py`

**Interfaces:**
- Consumes: `LeagueOrchestrator` + exceções (Task 8); `SqlAlchemyLeagueRepository` (Task 7); `StandingsCalculator`, `split_groups_from_pairs`, `SeriesResult` (Tasks 3, 5); `InvalidLeagueSize` (Task 2); `get_session` (`interfaces.api.deps`).
- Produces: 3 rotas sob prefix `/leagues`, tag `competition`:
  - `POST /leagues/{season_id}/simulate?force=false` body `{"seed": int | null}` → 200 `LeagueResultOut` | 409 | 404 | 422.
  - `GET /leagues/{season_id}/standings` → 200 `{groups, final_standings}` | 404.
  - `GET /leagues/{season_id}/bracket` → 200 `{ties, champion_team_season_id}` | 404.

- [ ] **Step 1: Teste falhando**

Criar `backend/tests/interfaces/test_competition_api.py`:

```python
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from interfaces.api.deps import get_session
from interfaces.api.main import app
from scripts.seed.config import SeedConfig
from scripts.seed.generate import generate
from scripts.seed.load import load
from src.roster.domain.entities import TeamSeason

pytestmark = pytest.mark.db


@pytest.fixture
def client(db_session):
    app.dependency_overrides[get_session] = lambda: db_session
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def season_id(db_session):
    load(db_session, generate(SeedConfig(regions=("LCK",), seasons_per_league=1,
                                         teams_per_season=10)))
    db_session.flush()
    return db_session.scalar(select(TeamSeason.season_id).limit(1))


def test_simulate_then_read(client, season_id):
    r = client.post(f"/leagues/{season_id}/simulate", json={"seed": 42})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["seed"] == 42
    assert body["final_standings"][0]["standing"] == 1
    champ = body["champion_team_season_id"]

    r2 = client.get(f"/leagues/{season_id}/standings")
    assert r2.status_code == 200
    assert len(r2.json()["groups"]["A"]) == 5

    r3 = client.get(f"/leagues/{season_id}/bracket")
    assert r3.status_code == 200
    assert r3.json()["champion_team_season_id"] == champ
    assert len(r3.json()["ties"]) == 5


def test_simulate_conflict_without_force(client, season_id):
    client.post(f"/leagues/{season_id}/simulate", json={"seed": 1})
    r = client.post(f"/leagues/{season_id}/simulate", json={"seed": 1})
    assert r.status_code == 409
    r2 = client.post(f"/leagues/{season_id}/simulate?force=true", json={"seed": 1})
    assert r2.status_code == 200


def test_standings_404_before_run(client, season_id):
    assert client.get(f"/leagues/{season_id}/standings").status_code == 404


def test_simulate_unknown_season_404(client):
    assert client.post("/leagues/999999/simulate", json={"seed": 1}).status_code == 404
```

- [ ] **Step 2: Ver falhar**

Run: `cd backend && python -m pytest tests/interfaces/test_competition_api.py -q`
Expected: FAIL (404 em tudo — rota não existe).

- [ ] **Step 3: Criar `tests/interfaces/__init__.py`** (vazio) se não existir. Verificar: `ls backend/tests/interfaces/`.

- [ ] **Step 4: Implementar o router**

Criar `backend/interfaces/api/routers/competition.py`:

```python
"""Router do bounded context 'competition' — liga: simula e lê standings/bracket."""
from __future__ import annotations

from fastapi import APIRouter, Body, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from interfaces.api.deps import get_session
from src.competition.application.league_orchestrator import (
    LeagueAlreadySimulated,
    LeagueNotReady,
    LeagueOrchestrator,
    SeasonHasNoTeams,
)
from src.competition.application.ports import PersistedSeries
from src.competition.domain.league import (
    InvalidLeagueSize,
    SeriesResult,
    StandingsCalculator,
    split_groups_from_pairs,
)
from src.competition.infrastructure.sqlalchemy.league_repository import (
    SqlAlchemyLeagueRepository,
)
from src.performance.infrastructure.sqlalchemy.player_season_repository import (
    SqlAlchemyPlayerSeasonRepository,
)
from src.rating.application.rating_service import RatingService
from src.rating.infrastructure.sqlalchemy.overall_cache_repo import (
    SqlAlchemyOverallCacheRepo,
)
from src.rating.infrastructure.sqlalchemy.team_season_directory import (
    SqlAlchemyTeamSeasonDirectory,
)
from src.roster.domain.entities import TeamSeason
from src.simulation.application.match_simulator import MatchSimulator
from src.simulation.infrastructure.sqlalchemy.chemistry_roster_source import (
    SqlAlchemyChemistryRosterSource,
)
from src.simulation.infrastructure.sqlalchemy.simulated_match_writer import (
    SqlAlchemySimulatedMatchWriter,
)
from src.simulation.infrastructure.sqlalchemy.team_strength_source import (
    SqlAlchemyTeamStrengthSource,
)
from sqlalchemy import select

router = APIRouter(prefix="/leagues", tags=["competition"])


class SimulateIn(BaseModel):
    seed: int | None = None


class StandingOut(BaseModel):
    team_season_id: int
    wins: int
    losses: int
    games_won: int
    games_lost: int
    rank: int


class FinalStandingOut(BaseModel):
    team_season_id: int
    standing: int


class TieOut(BaseModel):
    slot: str
    round: int
    team_a_id: int
    team_b_id: int
    winner_id: int
    match_id: int | None = None
    games_a: int | None = None
    games_b: int | None = None


class LeagueResultOut(BaseModel):
    season_id: int
    seed: int
    champion_team_season_id: int
    groups: dict[str, list[StandingOut]]
    playoff: list[TieOut]
    final_standings: list[FinalStandingOut]


def _orchestrator(session: Session) -> LeagueOrchestrator:
    rating = RatingService(
        SqlAlchemyPlayerSeasonRepository(session),
        SqlAlchemyTeamSeasonDirectory(session),
        SqlAlchemyOverallCacheRepo(session),
    )
    strength = SqlAlchemyTeamStrengthSource(session)
    return LeagueOrchestrator(
        rating,
        MatchSimulator(strength, SqlAlchemyChemistryRosterSource(session)),
        SqlAlchemySimulatedMatchWriter(session, strength),
        SqlAlchemyLeagueRepository(session),
    )


def _standings_out(rows) -> list[StandingOut]:
    return [
        StandingOut(
            team_season_id=s.team_season_id, wins=s.wins, losses=s.losses,
            games_won=s.games_won, games_lost=s.games_lost, rank=s.rank,
        )
        for s in rows
    ]


@router.post("/{season_id}/simulate", response_model=LeagueResultOut)
def simulate_league(
    season_id: int,
    force: bool = False,
    body: SimulateIn = Body(default_factory=SimulateIn),
    session: Session = Depends(get_session),
) -> LeagueResultOut:
    exists = session.scalar(
        select(TeamSeason.id).where(TeamSeason.season_id == season_id).limit(1)
    )
    if exists is None:
        raise HTTPException(status_code=404, detail=f"season {season_id} não existe")
    try:
        result = _orchestrator(session).simulate(season_id, body.seed, force)
    except LeagueAlreadySimulated:
        raise HTTPException(
            status_code=409, detail="season já simulada — use ?force=true"
        )
    except SeasonHasNoTeams:
        raise HTTPException(status_code=404, detail="season sem times com rating")
    except LeagueNotReady as exc:
        raise HTTPException(
            status_code=422,
            detail={"skipped": [
                {"team_season_id": tid, "reason": r} for tid, r in exc.skipped
            ]},
        )
    except InvalidLeagueSize as exc:
        raise HTTPException(
            status_code=422,
            detail={"n_teams": exc.n_teams, "reason": exc.reason},
        )
    session.commit()
    return LeagueResultOut(
        season_id=result.season_id,
        seed=result.seed,
        champion_team_season_id=result.champion_team_season_id,
        groups={g: _standings_out(rows) for g, rows in result.groups.items()},
        playoff=[
            TieOut(
                slot=t.slot, round=t.round, team_a_id=t.team_a_id,
                team_b_id=t.team_b_id, winner_id=t.winner_id, match_id=t.match_id,
            )
            for t in result.playoff
        ],
        final_standings=[
            FinalStandingOut(team_season_id=tid, standing=st)
            for tid, st in sorted(result.final_standings.items(), key=lambda kv: kv[1])
        ],
    )


def _series_from_persisted(ps: PersistedSeries) -> SeriesResult:
    return SeriesResult(
        team_a_id=ps.team_a_id, team_b_id=ps.team_b_id, winner_id=ps.winner_id,
        games_a=ps.games_a, games_b=ps.games_b,
    )


@router.get("/{season_id}/standings")
def get_standings(
    season_id: int, session: Session = Depends(get_session)
) -> dict:
    repo = SqlAlchemyLeagueRepository(session)
    run = repo.load_run(season_id)
    if run is None:
        raise HTTPException(status_code=404, detail="season não simulada")
    series = repo.load_league_series(season_id)
    group_series = [s for s in series if s.stage == "GROUP"]
    groups = split_groups_from_pairs(
        [(s.team_a_id, s.team_b_id) for s in group_series]
    )
    out_groups: dict[str, list[StandingOut]] = {}
    for label, ids in groups.items():
        results = [
            _series_from_persisted(s)
            for s in group_series
            if s.team_a_id in ids and s.team_b_id in ids
        ]
        out_groups[label] = _standings_out(
            StandingsCalculator.rank(ids, results, run.seed)
        )
    final = session.execute(
        select(TeamSeason.id, TeamSeason.final_standing)
        .where(
            TeamSeason.season_id == season_id,
            TeamSeason.final_standing.is_not(None),
        )
        .order_by(TeamSeason.final_standing)
    ).all()
    return {
        "groups": {g: [s.model_dump() for s in rows] for g, rows in out_groups.items()},
        "final_standings": [
            {"team_season_id": tid, "standing": st} for tid, st in final
        ],
    }


@router.get("/{season_id}/bracket")
def get_bracket(
    season_id: int, session: Session = Depends(get_session)
) -> dict:
    repo = SqlAlchemyLeagueRepository(session)
    run = repo.load_run(season_id)
    if run is None:
        raise HTTPException(status_code=404, detail="season não simulada")
    series = [s for s in repo.load_league_series(season_id) if s.stage == "PLAYOFF"]
    slot_by_round: dict[int, list] = {}
    for s in series:
        slot_by_round.setdefault(s.round, []).append(s)
    labels = {1: ["QF1", "QF2"], 2: ["SF1", "SF2"], 3: ["F"]}
    ties = []
    for rnd in sorted(slot_by_round):
        for i, s in enumerate(sorted(slot_by_round[rnd], key=lambda x: x.match_id)):
            ties.append({
                "slot": labels.get(rnd, [f"R{rnd}"])[i] if i < len(labels.get(rnd, [])) else f"R{rnd}-{i}",
                "round": rnd,
                "team_a_id": s.team_a_id,
                "team_b_id": s.team_b_id,
                "winner_id": s.winner_id,
                "match_id": s.match_id,
                "games_a": s.games_a,
                "games_b": s.games_b,
            })
    return {"ties": ties, "champion_team_season_id": run.champion_team_season_id}
```

- [ ] **Step 5: Registrar o router**

Em `backend/interfaces/api/main.py`:

```python
from interfaces.api.routers import competition, rating, roster, simulation
...
app.include_router(competition.router)
```

- [ ] **Step 6: Ver passar**

Run: `cd backend && python -m pytest tests/interfaces/test_competition_api.py -q`
Expected: PASS.

- [ ] **Step 7: Atualizar `CLAUDE.md`**

- No bloco de comandos backend, após a linha do `POST /simulation/matches`, adicionar:

```
Simular uma liga inteira: `POST /leagues/{season_id}/simulate` com `{seed?}` (query `force=true` re-simula) → fase de grupos BO3 (2 grupos snake por rating) + playoff cruzado (QF/SF BO3, Final BO5); persiste em `matches` (`stage` GROUP/PLAYOFF, `round`), grava `team_seasons.final_standing` e uma linha em `league_runs`. Leitura: `GET /leagues/{season_id}/standings` e `GET /leagues/{season_id}/bracket`.
```

- Na descrição do context `competition` (seção "Arquitetura"), trocar a linha atual por:

```
- **`competition`** — séries, jogos, e a **liga**: `LeagueOrchestrator` (`application/`) simula uma season inteira — `GroupStage` (split snake por rating + round-robin BO3 de grupo), `StandingsCalculator` (wins → head-to-head → game diff → sorteio semeado), `PlayoffBracket` (cruzado, QF/SF BO3, Final BO5), `assign_final_standings`. Reusa `MatchSimulator` (contexto `simulation`) por partida e persiste via `SqlAlchemySimulatedMatchWriter` com `matches.stage`/`matches.round`. `league_runs` guarda o root seed por season (UNIQUE) pra reproduzir tie-breakers na leitura. `matches.stage IS NULL` = partida exhibition (`POST /simulation/matches`).
```

- Se houver contagem de tabelas no `CLAUDE.md` ("17 tabelas"), passar para 18.

- [ ] **Step 8: Atualizar `README.md`**

Se o README listar endpoints da API, adicionar os 3 de `/leagues`. Se não listar, pular.

- [ ] **Step 9: Suíte completa**

Run: `cd backend && python -m pytest -q`
Expected: PASS. E `python -m pytest -m "not db" -q` PASS sem Postgres.

- [ ] **Step 10: `alembic check` final**

Run: `cd backend && python -m alembic check`
Expected: `No new upgrade operations detected.`

- [ ] **Step 11: Commit**

```bash
git add backend/interfaces/api/routers/competition.py backend/interfaces/api/main.py backend/tests/interfaces/ CLAUDE.md README.md
git commit -m "feat(competition): API /leagues — simula liga, lê standings e bracket"
```

---

## Self-Review

**1. Spec coverage:**
- §2.1 fase de grupos (2 grupos snake, RR BO3, top 3) → Tasks 2, 8. ✅
- §2.2 playoff cruzado BO3/BO5 → Tasks 4, 8. ✅
- §2.3 tie-breakers → Task 3. ✅
- §2.4 `final_standing` → Task 5, 8. ✅
- §3.1 domínio puro → Tasks 2–5. ✅
- §3.2 orchestrator + `_derive` → Task 8. ✅
- §3.3/3.4 port + adapter → Task 7. ✅
- §3.5 writer estendido → Task 6. ✅
- §4 migration 0004 (colunas, índice parcial, `league_runs`) → Task 1. ✅
- §4.3 `wipe_league` → Task 7. ✅
- §4.5 conftest 18 tabelas → Task 1. ✅
- §5 API (3 rotas, códigos HTTP) → Task 9. ✅
- §6 testes (puros + integração + regressão) → todas as tasks. ✅
- §7 docs → Task 9. ✅

**2. Placeholder scan:** sem placeholders; todo passo de código tem bloco real e executável.

**3. Type consistency:**
- `SeriesResult` (Task 3) usado em Tasks 8, 9 com os mesmos campos (`team_a_id, team_b_id, winner_id, games_a, games_b`). ✅
- `GroupStanding` (Task 3) → `assign_final_standings` (Task 5) lê `.rank`, `.games_won`, `.games_lost`, `.team_season_id`. ✅
- `ResolvedTie` (Task 5) construído em Task 8 a partir de `TieResult`. Campos batem. ✅
- `FeedRef.from_slot` (Task 4) lido em Task 8 (`winners[tie.a.from_slot]`). ✅
- `persist(sim, *, stage, round)` (Task 6) chamado em Task 8 com `stage="GROUP"|"PLAYOFF"`, `round=int`. ✅
- `RatingService.recompute` retorna `RecomputeReport` com `.skipped: list[SkippedTeamSeason]` (`.team_season_id`, `.reason`) — confirmado em `rating_service.py`. Task 8 usa. ✅
- `MatchSimulator.simulate(a, b, fmt, seed)` — assinatura confirmada. `SimulatedMatch.wins_a/wins_b` são properties (`sum(g.winner_is_a ...)`) — confirmado no spec/summary. Task 8 usa `sub.wins_a`. ✅
- `_derive(root, tag, key)` assinatura idêntica em Task 8 impl e testes. ✅
- `LeagueRepository` métodos idênticos entre port (Task 7), adapter (Task 7), e uso (Tasks 8, 9). ✅

**4. Ordem de execução:** Task 1 (schema) antes de 6/7/8/9. Tasks 2–5 (domínio puro) independentes entre si mas compartilham o arquivo `league.py` — devem rodar em ordem (2→3→4→5) porque cada uma adiciona ao mesmo arquivo e aos mesmos testes. Task 6 independente (só toca `simulation`). Task 7 depende de 1. Task 8 depende de 2–7. Task 9 depende de 7, 8.

---

## Execution Handoff

**Plan complete and saved to `docs/superpowers/plans/2026-09-03-liga-completa.md`. Two execution options:**

**1. Subagent-Driven (recommended)** - I dispatch a fresh subagent per task, review between tasks, fast iteration

**2. Inline Execution** - Execute tasks in this session using executing-plans, batch execution with checkpoints

**Which approach?**
