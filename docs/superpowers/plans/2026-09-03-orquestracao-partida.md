# Sub-projeto B — Orquestração de partida — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Orquestrar uma partida completa: dado dois `team_season`, buscar overalls por role (via C) + entrosamento, rodar as 3 fases, decidir vencedor de cada game, encadear série BoN, gerar narrative log, persistir em `matches`/`games`.

**Architecture:** `simulation` ganha `application/` (`MatchSimulator` + ports) e `infrastructure/sqlalchemy/` (3 adapters: strength sobre `RatingService`, chemistry roster com `splits_together`, writer de matches/games), e `domain/narrative.py` (templating puro). O `CarryOverEngine`/`PhaseScorer`/`ChemistryCalculator` (`domain/services.py`) ficam **intocados** — chemistry entra escalando os overalls antes de `simulate_phases`. Vencedor do game = Bernoulli no `win_probability_a` da fase TEAMFIGHT (já carrega o carry-over). Persiste com `matches.season_id` nullable (cross-era → NULL) + `matches.narrative_log JSONB`.

**Tech Stack:** Python 3.12+, SQLAlchemy 2.0, Alembic, PostgreSQL 16 (JSONB), numpy, FastAPI, pytest.

**Spec:** `docs/superpowers/specs/2026-09-03-orquestracao-partida-design.md`

## Global Constraints

- SQLAlchemy 2.0 style (`Mapped[...]`, `mapped_column`). Models = entidades em `src/<contexto>/domain/entities.py`, herdam `src.shared_kernel.database.Base`.
- Models são a fonte de verdade do schema. Migration `0003` **autogerada** de `Base.metadata` + **revisada à mão**. `python -m alembic check` DEVE reportar "No new upgrade operations detected." ao fim da Task 1.
- `narrative_log` é `JSONB` de `sqlalchemy.dialects.postgresql` — NÃO `sa.JSON`.
- Ports = `@runtime_checkable` `Protocol` em `simulation/application/ports.py`. **Esse arquivo não importa SQLAlchemy.** Os adapters em `simulation/infrastructure/sqlalchemy/` PODEM importar `rating.application`/`rating.infrastructure`/`performance.infrastructure` — a regra "sem SQLAlchemy" vale só pra `ports.py`.
- Sem `relationship()` cross-context. Joins cross-context por coluna FK explícita.
- `CarryOverEngine().simulate_phases(a, b)` é chamado **sem** passar `phases` (usa o default `(LANING, OBJECTIVES, TEAMFIGHT)`). `phase_results[-1]` = TEAMFIGHT.
- Chemistry entra como `adj = {role: overall * (1 + modifier)}` antes de `simulate_phases`. O `CarryOverEngine` NÃO muda.
- Testes que tocam Postgres: `@pytest.mark.db`, usam `db_session`. Testes puros (Tasks 2, 3) NÃO levam `@pytest.mark.db` — entram no "passed" de `pytest -m "not db"`.
- Todos os comandos rodam de `backend/`.
- **NÃO mudam:** `src/simulation/domain/services.py` (`PhaseScorer`, `CarryOverEngine`, `ChemistryCalculator`, `PHASE_WEIGHTS`), `src/simulation/domain/entities.py::PhaseResult`, `backend/tests/simulation/test_chemistry.py`, `backend/tests/simulation/test_phase_scoring_and_carryover.py`, `src/rating/**`, `src/performance/**`. Task 1 é o único ponto que toca `src/competition/domain/entities.py`.
- Os 99 testes verdes atuais continuam verdes.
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
| `backend/alembic/versions/0003_matches_simulacao.py` | migration (autogerada + revisada) |
| `backend/src/simulation/domain/narrative.py` | `describe_game`, `summarize_series`, `build_narrative_log` (puro) |
| `backend/src/simulation/application/__init__.py` | (vazio) |
| `backend/src/simulation/application/ports.py` | `TeamStrengthSource`, `ChemistryRosterSource`, `SimulatedMatchWriter` |
| `backend/src/simulation/application/match_simulator.py` | `MatchSimulator` |
| `backend/src/simulation/infrastructure/__init__.py`, `.../sqlalchemy/__init__.py` | (vazios) |
| `backend/src/simulation/infrastructure/sqlalchemy/team_strength_source.py` | `SqlAlchemyTeamStrengthSource` |
| `backend/src/simulation/infrastructure/sqlalchemy/chemistry_roster_source.py` | `SqlAlchemyChemistryRosterSource` + `_splits_together` |
| `backend/src/simulation/infrastructure/sqlalchemy/simulated_match_writer.py` | `SqlAlchemySimulatedMatchWriter` |
| `backend/interfaces/api/routers/simulation.py` | `POST /simulation/matches` |
| `backend/tests/simulation/domain/__init__.py`, `test_narrative.py` | puro |
| `backend/tests/simulation/application/__init__.py`, `test_match_simulator.py` | puro (fakes) |
| `backend/tests/simulation/infrastructure/__init__.py` + 3 `test_*.py` | `@pytest.mark.db` |
| `backend/tests/interfaces/test_simulation_api.py` | `@pytest.mark.db` |

**Modificados:**

| Arquivo | Mudança |
|---|---|
| `backend/src/competition/domain/entities.py` | `Match.season_id` → nullable; `+ Match.narrative_log` (JSONB) |
| `backend/src/simulation/domain/entities.py` | reshape `SimulatedMatch`; `+ GameResult` |
| `backend/interfaces/api/main.py` | `+ include_router(simulation.router)` |
| `backend/tests/test_migrations.py` | assert `matches.narrative_log` + `matches.season_id` nullable |
| `README.md`, `CLAUDE.md` | endpoint `POST /simulation/matches`; contexto `simulation` |

Não muda: `simulation/domain/services.py`, `PhaseResult`, os 2 testes de sim existentes, `rating/**`, `performance/**`, `env.py` (nenhum model novo herda `Base`).

---

## Task 1: Migration `0003` — `matches.season_id` nullable + `matches.narrative_log`

**Files:**
- Create: `backend/alembic/versions/0003_matches_simulacao.py`
- Modify: `backend/src/competition/domain/entities.py`, `backend/tests/test_migrations.py`
- Test: `backend/tests/test_migrations.py`

**Interfaces:**
- Produces:
  - `src.competition.domain.entities.Match.season_id: Mapped[int | None]` (nullable)
  - `src.competition.domain.entities.Match.narrative_log: Mapped[list]` (JSONB, `server_default "'[]'::jsonb"`)
  - DB: `matches.season_id` nullable; `matches.narrative_log` JSONB NOT NULL default `[]`

- [ ] **Step 1: Editar `Match` em `backend/src/competition/domain/entities.py`**

No bloco de import do topo, adicionar `from sqlalchemy import text` (junto dos outros de `sqlalchemy`) e `from sqlalchemy.dialects.postgresql import JSONB`.

A classe `Match` fica (só `season_id` muda + `narrative_log` novo; resto idêntico):

```python
class Match(Base):
    __tablename__ = "matches"
    __table_args__ = (
        CheckConstraint(
            "team_season_home_id <> team_season_away_id", name="teams_differ"
        ),
        Index("idx_matches_season", "season_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    season_id: Mapped[int | None] = mapped_column(
        ForeignKey("seasons.id"), nullable=True
    )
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
    narrative_log: Mapped[list] = mapped_column(
        JSONB, server_default=text("'[]'::jsonb")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
```

- [ ] **Step 2: Subir Postgres e autogerar**

Run: `docker compose up -d db` (raiz do repo); aguardar `docker compose exec db pg_isready -U ff15`.
Run: `cd backend && python -m alembic upgrade head` (garante 0001+0002 aplicadas).
Run: `cd backend && python -m alembic revision --autogenerate -m "matches season_id nullable + narrative_log" --rev-id 0003`
Expected: cria `backend/alembic/versions/0003_matches_simulacao.py` (renomear o arquivo pra esse nome se o slug sair diferente).

- [ ] **Step 3: Revisar `0003_matches_simulacao.py` à mão**

`upgrade()` deve conter exatamente:

```python
def upgrade() -> None:
    op.add_column(
        "matches",
        sa.Column(
            "narrative_log",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
    )
    op.alter_column(
        "matches", "season_id", existing_type=sa.INTEGER(), nullable=True
    )
```

`downgrade()`:

```python
def downgrade() -> None:
    # ATENÇÃO: destrutivo. Falha se houver matches com season_id IS NULL
    # (partidas simuladas cross-era). É o comportamento correto — o downgrade
    # remove a capacidade de cross-era.
    op.alter_column(
        "matches", "season_id", existing_type=sa.INTEGER(), nullable=False
    )
    op.drop_column("matches", "narrative_log")
```

Garantir `from sqlalchemy.dialects import postgresql` no topo da migration. Se o autogenerate emitiu `sa.JSON`, trocar por `postgresql.JSONB(astext_type=sa.Text())`.

- [ ] **Step 4: Aplicar e conferir**

Run: `cd backend && python -m alembic upgrade head`
Run: `docker compose exec db psql -U ff15 -c "\d matches"` — Expected: `season_id` sem `not null`; `narrative_log jsonb not null default '[]'::jsonb`.
Run: `cd backend && python -m alembic check` — Expected: `No new upgrade operations detected.` (ajustar `0003` ou o model até limpar).
Run: `cd backend && python -m alembic downgrade -1 && python -m alembic upgrade head` — Expected: roundtrip sem erro (o downgrade roda num DB sem linhas NULL, então passa).

- [ ] **Step 5: `tests/test_migrations.py` — novo assert**

Adicionar ao arquivo:

```python
def test_matches_supports_simulacao():
    from src.shared_kernel.database import engine

    cols = {c["name"]: c for c in inspect(engine).get_columns("matches")}
    assert "narrative_log" in cols
    assert cols["season_id"]["nullable"] is True
```

`EXPECTED_TABLES` NÃO muda (nenhuma tabela nova, ainda 17).

- [ ] **Step 6: Rodar os testes**

Run: `cd backend && python -m pytest tests/test_migrations.py -v`
Expected: 4 PASS (os 3 anteriores + `test_matches_supports_simulacao`).
Run: `cd backend && python -m pytest -q`
Expected: 100 passed (99 + 1).
Run: `cd backend && python -m pytest -q -m "not db"`
Expected: 61 passed / N deselected (o teste novo é `db`).

- [ ] **Step 7: Commit**

```bash
git add backend/src/competition/domain/entities.py backend/alembic/versions/0003_matches_simulacao.py backend/tests/test_migrations.py
git commit -m "feat(competition): migration 0003 — matches.season_id nullable + narrative_log"
```

---

## Task 2: Domínio — reshape `SimulatedMatch`/`GameResult` + `narrative.py`

**Files:**
- Modify: `backend/src/simulation/domain/entities.py`
- Create: `backend/src/simulation/domain/narrative.py`, `backend/tests/simulation/domain/__init__.py`, `backend/tests/simulation/domain/test_narrative.py`

**Interfaces:**
- Consumes: `src.simulation.domain.entities.PhaseResult` (existe), `src.shared_kernel.value_objects.{MatchFormat, Phase}`
- Produces:
  - `src.simulation.domain.entities.GameResult` — `@dataclass` `game_number: int`, `blue_side_is_a: bool`, `winner_is_a: bool`, `phase_results: list[PhaseResult]`
  - `src.simulation.domain.entities.SimulatedMatch` — `@dataclass` `team_season_a_id: int`, `team_season_b_id: int`, `match_format: MatchFormat`, `seed: int`, `chemistry_modifier_a: float`, `chemistry_modifier_b: float`, `games: list[GameResult]`, `winner_is_a: bool`, `narrative_log: list[str]`; propriedades `wins_a -> int`, `wins_b -> int`
  - `src.simulation.domain.narrative.describe_game(game: GameResult, label_a: str, label_b: str) -> str`
  - `src.simulation.domain.narrative.summarize_series(wins_a: int, wins_b: int, label_a: str, label_b: str) -> str`
  - `src.simulation.domain.narrative.build_narrative_log(games: list[GameResult], wins_a: int, wins_b: int, label_a: str, label_b: str) -> list[str]`

- [ ] **Step 1: Reescrever `backend/src/simulation/domain/entities.py`**

```python
"""Entidades do bounded context 'simulation'."""
from __future__ import annotations

from dataclasses import dataclass

from src.shared_kernel.value_objects import MatchFormat, Phase


@dataclass(frozen=True)
class PhaseResult:
    phase: Phase
    raw_margin: float          # score_time_a - score_time_b, sem carry-over
    state_entering: float      # estado acumulado ao entrar na fase
    effective_diff: float      # raw_margin + state_entering
    win_probability_a: float   # probabilidade do time A vencer a fase


@dataclass
class GameResult:
    game_number: int
    blue_side_is_a: bool                 # lado alterna: game ímpar -> A azul
    winner_is_a: bool
    phase_results: list[PhaseResult]     # os 3, para o narrative


@dataclass
class SimulatedMatch:
    team_season_a_id: int
    team_season_b_id: int
    match_format: MatchFormat
    seed: int
    chemistry_modifier_a: float
    chemistry_modifier_b: float
    games: list[GameResult]
    winner_is_a: bool
    narrative_log: list[str]

    @property
    def wins_a(self) -> int:
        return sum(g.winner_is_a for g in self.games)

    @property
    def wins_b(self) -> int:
        return sum(not g.winner_is_a for g in self.games)
```

(`PhaseResult` fica byte-idêntico ao atual — só o `import` do módulo ganha `MatchFormat`, e `field` sai do import porque `SimulatedMatch` não usa mais `field`.)

- [ ] **Step 2: Escrever `backend/tests/simulation/domain/test_narrative.py`**

```python
from src.shared_kernel.value_objects import Phase
from src.simulation.domain.entities import GameResult, PhaseResult
from src.simulation.domain.narrative import (
    build_narrative_log,
    describe_game,
    summarize_series,
)

_PHASES = (Phase.LANING, Phase.OBJECTIVES, Phase.TEAMFIGHT)


def _pr(win_prob_a: float, phase: Phase) -> PhaseResult:
    return PhaseResult(
        phase=phase, raw_margin=0.0, state_entering=0.0,
        effective_diff=0.0, win_probability_a=win_prob_a,
    )


def _game(n: int, probs: tuple[float, float, float], winner_is_a: bool) -> GameResult:
    return GameResult(
        game_number=n, blue_side_is_a=(n % 2 == 1), winner_is_a=winner_is_a,
        phase_results=[_pr(p, ph) for p, ph in zip(probs, _PHASES)],
    )


def test_dominant_win():
    line = describe_game(_game(1, (0.8, 0.8, 0.8), winner_is_a=True), "T1", "GEN")
    assert line.startswith("Game 1: T1 controlou do início ao fim")
    assert "80%" in line


def test_comeback_from_behind():
    # A perdeu laning+obj, virou no teamfight
    line = describe_game(_game(2, (0.3, 0.35, 0.62), winner_is_a=True), "T1", "GEN")
    assert "GEN dominou o early" in line
    assert "T1 virou no teamfight decisivo" in line


def test_won_objectives_then_closed():
    # A perdeu laning, ganhou obj + teamfight
    line = describe_game(_game(1, (0.4, 0.6, 0.7), winner_is_a=True), "T1", "GEN")
    assert "GEN venceu as rotas" in line
    assert "T1 respondeu nos objetivos e fechou" in line


def test_close_teamfight():
    line = describe_game(_game(1, (0.6, 0.55, 0.52), winner_is_a=True), "T1", "GEN")
    assert "decidiu no detalhe" in line


def test_minute_mark_decided_is_earlier_than_close():
    decided = describe_game(_game(1, (0.2, 0.2, 0.9), winner_is_a=True), "T1", "GEN")
    close = describe_game(_game(1, (0.2, 0.2, 0.55), winner_is_a=True), "T1", "GEN")
    # ambos têm "~Nmin"; o decidido fecha antes
    import re
    m_decided = int(re.search(r"~(\d+)min", decided).group(1))
    m_close = int(re.search(r"~(\d+)min", close).group(1))
    assert m_decided < m_close


def test_summarize_series():
    assert summarize_series(3, 1, "T1", "GEN") == "Série: T1 3-1 GEN."
    assert summarize_series(1, 2, "T1", "GEN") == "Série: GEN 2-1 T1."


def test_build_log_has_game_lines_plus_summary():
    games = [
        _game(1, (0.7, 0.7, 0.7), winner_is_a=True),
        _game(2, (0.4, 0.4, 0.4), winner_is_a=False),
        _game(3, (0.6, 0.6, 0.6), winner_is_a=True),
    ]
    log = build_narrative_log(games, 2, 1, "T1", "GEN")
    assert len(log) == 4
    assert log[-1] == "Série: T1 2-1 GEN."
```

Criar `backend/tests/simulation/domain/__init__.py` vazio.

- [ ] **Step 3: Rodar — falha**

Run: `cd backend && python -m pytest tests/simulation/domain/test_narrative.py -v`
Expected: FAIL (`ModuleNotFoundError: src.simulation.domain.narrative`).

- [ ] **Step 4: `backend/src/simulation/domain/narrative.py`**

```python
"""Narrative log de uma partida simulada — templating puro e determinístico.

Sem I/O, sem RNG: o `~Nmin` é função determinística do win_probability_a do
teamfight, não sorteado.
"""
from __future__ import annotations

from src.simulation.domain.entities import GameResult, PhaseResult


def _close(pr: PhaseResult) -> bool:
    return 0.45 <= pr.win_probability_a <= 0.55


def _minute_mark(pr: PhaseResult) -> int:
    """Jogo mais decidido (prob longe de 0.5) fecha mais cedo (~25min);
    jogo apertado ~38min."""
    decisiveness = min(abs(2 * pr.win_probability_a - 1), 1.0)
    return round(38 - 13 * decisiveness)


def describe_game(game: GameResult, label_a: str, label_b: str) -> str:
    w, l = (label_a, label_b) if game.winner_is_a else (label_b, label_a)
    tf = game.phase_results[-1]
    # perspectiva do vencedor do game
    led = [
        (pr.win_probability_a > 0.5) == game.winner_is_a
        for pr in game.phase_results
    ]
    laning_led, obj_led, tf_led = led
    p = round(
        (tf.win_probability_a if game.winner_is_a else 1 - tf.win_probability_a) * 100
    )
    mins = _minute_mark(tf)
    n = game.game_number

    if laning_led and obj_led and tf_led:
        return f"Game {n}: {w} controlou do início ao fim (teamfight {p}%)."
    if laning_led and obj_led and _close(tf):
        return f"Game {n}: {w} construiu a vantagem cedo e segurou no fio ({p}%)."
    if not laning_led and obj_led and tf_led:
        return (
            f"Game {n}: {l} venceu as rotas, mas {w} respondeu nos objetivos "
            f"e fechou aos ~{mins}min."
        )
    if not laning_led and not obj_led and tf_led:
        return (
            f"Game {n}: {l} dominou o early, {w} virou no teamfight decisivo "
            f"aos ~{mins}min ({p}%)."
        )
    if _close(tf):
        return f"Game {n}: jogo equilibrado, {w} decidiu no detalhe ({p}%)."
    return f"Game {n}: {w} venceu ({p}%)."


def summarize_series(wins_a: int, wins_b: int, label_a: str, label_b: str) -> str:
    if wins_a >= wins_b:
        w, l, hi, lo = label_a, label_b, wins_a, wins_b
    else:
        w, l, hi, lo = label_b, label_a, wins_b, wins_a
    return f"Série: {w} {hi}-{lo} {l}."


def build_narrative_log(
    games: list[GameResult], wins_a: int, wins_b: int, label_a: str, label_b: str
) -> list[str]:
    return [describe_game(g, label_a, label_b) for g in games] + [
        summarize_series(wins_a, wins_b, label_a, label_b)
    ]
```

- [ ] **Step 5: Rodar — passa**

Run: `cd backend && python -m pytest tests/simulation/domain/test_narrative.py -v`
Expected: 7 PASS.

Nota sobre `test_won_objectives_then_closed`: probs `(0.4, 0.6, 0.7)`, `winner_is_a=True` → `led = [False, True, True]` → cai no ramo `not laning_led and obj_led and tf_led`. ✓
Nota sobre `test_comeback_from_behind`: probs `(0.3, 0.35, 0.62)`, `winner_is_a=True` → `led = [False, False, True]` → ramo `not laning_led and not obj_led and tf_led`. ✓

- [ ] **Step 6: Suíte completa**

Run: `cd backend && python -m pytest -q`
Expected: 107 passed (100 + 7).
Run: `cd backend && python -m pytest -q -m "not db"`
Expected: 68 passed (61 + 7) / N deselected.

- [ ] **Step 7: Commit**

```bash
git add backend/src/simulation/domain backend/tests/simulation/domain
git commit -m "feat(simulation): reshape SimulatedMatch + narrative log (domínio puro)"
```

---

## Task 3: `MatchSimulator` + ports (application)

**Files:**
- Create: `backend/src/simulation/application/__init__.py`, `backend/src/simulation/application/ports.py`, `backend/src/simulation/application/match_simulator.py`
- Create: `backend/tests/simulation/application/__init__.py`, `backend/tests/simulation/application/test_match_simulator.py`

**Interfaces:**
- Consumes:
  - `src.simulation.domain.entities.{GameResult, SimulatedMatch}` (Task 2)
  - `src.simulation.domain.narrative.build_narrative_log` (Task 2)
  - `src.simulation.domain.services.{CarryOverEngine, ChemistryCalculator}` (existem)
  - `src.shared_kernel.value_objects.{MatchFormat, Role}`
- Produces (em `src.simulation.application.ports`):
  - `TeamStrengthSource(Protocol)` — `role_overalls(team_season_id: int) -> dict[Role, float]`, `label(team_season_id: int) -> str`, `season_id(team_season_id: int) -> int | None`
  - `ChemistryRosterSource(Protocol)` — `roster(team_season_id: int) -> list[dict]`
  - `SimulatedMatchWriter(Protocol)` — `persist(sim: SimulatedMatch) -> int`
- Produces (em `src.simulation.application.match_simulator`):
  - `MatchSimulator(strength: TeamStrengthSource, chemistry_roster: ChemistryRosterSource)` — `simulate(ts_a_id: int, ts_b_id: int, fmt: MatchFormat, seed: int | None) -> SimulatedMatch`

- [ ] **Step 1: `backend/src/simulation/application/ports.py`**

```python
"""Portas do bounded context 'simulation' — sem import de SQLAlchemy."""
from __future__ import annotations

from typing import Protocol, runtime_checkable

from src.shared_kernel.value_objects import Role
from src.simulation.domain.entities import SimulatedMatch


@runtime_checkable
class TeamStrengthSource(Protocol):
    def role_overalls(self, team_season_id: int) -> dict[Role, float]: ...
    def label(self, team_season_id: int) -> str: ...
    def season_id(self, team_season_id: int) -> int | None: ...


@runtime_checkable
class ChemistryRosterSource(Protocol):
    def roster(self, team_season_id: int) -> list[dict]: ...
    # 5 dicts: {"team_id": int, "splits_together": int,
    #           "country": str | None, "home_region_id": int | None}


@runtime_checkable
class SimulatedMatchWriter(Protocol):
    def persist(self, sim: SimulatedMatch) -> int: ...   # -> match_id; não commita
```

Criar `backend/src/simulation/application/__init__.py` vazio.

- [ ] **Step 2: Escrever `backend/tests/simulation/application/test_match_simulator.py`**

```python
from src.shared_kernel.value_objects import MatchFormat, Role
from src.simulation.application.match_simulator import MatchSimulator

_ROLES = (Role.TOP, Role.JUNGLE, Role.MID, Role.ADC, Role.SUPPORT)


class FakeStrength:
    def __init__(self, overalls: dict[int, dict], labels: dict[int, str]):
        self._o, self._l = overalls, labels

    def role_overalls(self, ts_id):
        return dict(self._o[ts_id])

    def label(self, ts_id):
        return self._l[ts_id]

    def season_id(self, ts_id):
        return 1


class FakeChemistryRoster:
    def __init__(self, rosters: dict[int, list[dict]]):
        self._r = rosters

    def roster(self, ts_id):
        return list(self._r[ts_id])


def _flat_overalls(v: float) -> dict[Role, float]:
    return {r: v for r in _ROLES}


def _roster(team_id: int, *, splits: int, country: str) -> list[dict]:
    return [
        {"team_id": team_id, "splits_together": splits, "country": country,
         "home_region_id": 1}
        for _ in range(5)
    ]


def _sim(overalls_a, overalls_b, roster_a, roster_b, labels=("A", "B")):
    strength = FakeStrength({1: overalls_a, 2: overalls_b}, {1: labels[0], 2: labels[1]})
    chem = FakeChemistryRoster({1: roster_a, 2: roster_b})
    return MatchSimulator(strength, chem)


def test_deterministic_same_seed():
    sim = _sim(_flat_overalls(70), _flat_overalls(70),
               _roster(1, splits=0, country="KR"), _roster(2, splits=0, country="KR"))
    a = sim.simulate(1, 2, MatchFormat.BO5, seed=42)
    b = sim.simulate(1, 2, MatchFormat.BO5, seed=42)
    assert [g.winner_is_a for g in a.games] == [g.winner_is_a for g in b.games]
    assert a.winner_is_a == b.winner_is_a


def test_seed_none_is_reproducible_via_returned_seed():
    sim = _sim(_flat_overalls(70), _flat_overalls(70),
               _roster(1, splits=0, country="KR"), _roster(2, splits=0, country="KR"))
    first = sim.simulate(1, 2, MatchFormat.BO3, seed=None)
    assert isinstance(first.seed, int)
    again = sim.simulate(1, 2, MatchFormat.BO3, seed=first.seed)
    assert [g.winner_is_a for g in first.games] == [g.winner_is_a for g in again.games]


def test_bo_formats_stop_at_wins_needed():
    sim = _sim(_flat_overalls(70), _flat_overalls(70),
               _roster(1, splits=0, country="KR"), _roster(2, splits=0, country="KR"))
    for fmt, needed, cap in [(MatchFormat.BO1, 1, 1), (MatchFormat.BO3, 2, 3), (MatchFormat.BO5, 3, 5)]:
        m = sim.simulate(1, 2, fmt, seed=7)
        assert len(m.games) <= cap
        assert max(m.wins_a, m.wins_b) == needed
        assert min(m.wins_a, m.wins_b) < needed


def test_chemistry_scales_overalls():
    # overalls iguais; A com chemistry cheia (3 splits + mesma nacionalidade),
    # B com chemistry mínima -> A fica mais forte -> teamfight prob de A > 0.5
    sim = _sim(_flat_overalls(70), _flat_overalls(70),
               _roster(1, splits=3, country="KR"),
               [{"team_id": 2, "splits_together": 0, "country": c, "home_region_id": rid}
                for c, rid in zip(["KR", "DK", "CN", "US", "BR"], [1, 2, 3, 4, 4])])
    m = sim.simulate(1, 2, MatchFormat.BO1, seed=1)
    assert m.chemistry_modifier_a > m.chemistry_modifier_b
    assert m.games[0].phase_results[-1].win_probability_a > 0.5


def test_stronger_team_wins_most_seeds():
    strong = _flat_overalls(90)
    weak = _flat_overalls(70)
    sim = _sim(strong, weak, _roster(1, splits=0, country="KR"), _roster(2, splits=0, country="KR"))
    a_series_wins = sum(sim.simulate(1, 2, MatchFormat.BO5, seed=s).winner_is_a for s in range(10))
    assert a_series_wins >= 8


def test_narrative_log_length():
    sim = _sim(_flat_overalls(80), _flat_overalls(70),
               _roster(1, splits=0, country="KR"), _roster(2, splits=0, country="KR"))
    m = sim.simulate(1, 2, MatchFormat.BO5, seed=3)
    assert len(m.narrative_log) == len(m.games) + 1
```

Criar `backend/tests/simulation/application/__init__.py` vazio.

- [ ] **Step 3: Rodar — falha**

Run: `cd backend && python -m pytest tests/simulation/application/test_match_simulator.py -v`
Expected: FAIL (`ModuleNotFoundError: src.simulation.application.match_simulator`).

- [ ] **Step 4: `backend/src/simulation/application/match_simulator.py`**

```python
"""MatchSimulator — orquestra overalls (via C) + chemistry + fases + série BoN."""
from __future__ import annotations

import os

import numpy as np

from src.shared_kernel.value_objects import MatchFormat
from src.simulation.application.ports import ChemistryRosterSource, TeamStrengthSource
from src.simulation.domain.entities import GameResult, SimulatedMatch
from src.simulation.domain.narrative import build_narrative_log
from src.simulation.domain.services import CarryOverEngine, ChemistryCalculator

_WINS_NEEDED = {MatchFormat.BO1: 1, MatchFormat.BO3: 2, MatchFormat.BO5: 3}


class MatchSimulator:
    def __init__(
        self,
        strength: TeamStrengthSource,
        chemistry_roster: ChemistryRosterSource,
    ) -> None:
        self._strength = strength
        self._chemistry_roster = chemistry_roster

    def simulate(
        self, ts_a_id: int, ts_b_id: int, fmt: MatchFormat, seed: int | None
    ) -> SimulatedMatch:
        if seed is None:
            seed = int.from_bytes(os.urandom(4), "big")
        rng = np.random.default_rng(seed)

        ov_a = self._strength.role_overalls(ts_a_id)
        ov_b = self._strength.role_overalls(ts_b_id)
        chem_a = ChemistryCalculator().team_modifier(self._chemistry_roster.roster(ts_a_id))
        chem_b = ChemistryCalculator().team_modifier(self._chemistry_roster.roster(ts_b_id))
        adj_a = {r: v * (1 + chem_a) for r, v in ov_a.items()}
        adj_b = {r: v * (1 + chem_b) for r, v in ov_b.items()}

        wins_needed = _WINS_NEEDED[fmt]
        engine = CarryOverEngine()
        games: list[GameResult] = []
        wins_a = wins_b = 0
        n = 0
        while wins_a < wins_needed and wins_b < wins_needed:
            n += 1
            phase_results = engine.simulate_phases(adj_a, adj_b)
            winner_is_a = bool(rng.random() < phase_results[-1].win_probability_a)
            games.append(
                GameResult(
                    game_number=n,
                    blue_side_is_a=(n % 2 == 1),
                    winner_is_a=winner_is_a,
                    phase_results=list(phase_results),
                )
            )
            wins_a += int(winner_is_a)
            wins_b += int(not winner_is_a)

        winner_is_a = wins_a > wins_b
        label_a = self._strength.label(ts_a_id)
        label_b = self._strength.label(ts_b_id)
        narrative_log = build_narrative_log(games, wins_a, wins_b, label_a, label_b)

        return SimulatedMatch(
            team_season_a_id=ts_a_id,
            team_season_b_id=ts_b_id,
            match_format=fmt,
            seed=seed,
            chemistry_modifier_a=chem_a,
            chemistry_modifier_b=chem_b,
            games=games,
            winner_is_a=winner_is_a,
            narrative_log=narrative_log,
        )
```

- [ ] **Step 5: Rodar — passa**

Run: `cd backend && python -m pytest tests/simulation/application/test_match_simulator.py -v`
Expected: 6 PASS.

- [ ] **Step 6: Suíte completa**

Run: `cd backend && python -m pytest -q`
Expected: 113 passed (107 + 6).
Run: `cd backend && python -m pytest -q -m "not db"`
Expected: 74 passed (68 + 6).

- [ ] **Step 7: Commit**

```bash
git add backend/src/simulation/application backend/tests/simulation/application
git commit -m "feat(simulation): MatchSimulator + ports (série BoN, chemistry, narrative)"
```

---

## Task 4: `SqlAlchemyTeamStrengthSource`

**Files:**
- Create: `backend/src/simulation/infrastructure/__init__.py`, `backend/src/simulation/infrastructure/sqlalchemy/__init__.py`, `backend/src/simulation/infrastructure/sqlalchemy/team_strength_source.py`
- Create: `backend/tests/simulation/infrastructure/__init__.py`, `backend/tests/simulation/infrastructure/test_team_strength_source.py`

**Interfaces:**
- Consumes: `db_session`; `RatingService` + `TeamSeasonNotFound` (`src.rating.application.rating_service`); os 3 `SqlAlchemy*` de rating/performance; models `Team`/`TeamSeason` (roster)
- Produces: `src.simulation.infrastructure.sqlalchemy.team_strength_source.SqlAlchemyTeamStrengthSource(session)` — satisfaz `TeamStrengthSource`

- [ ] **Step 1: `backend/src/simulation/infrastructure/sqlalchemy/team_strength_source.py`**

```python
"""Adapter de TeamStrengthSource sobre o RatingService do contexto 'rating'."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.performance.infrastructure.sqlalchemy.player_season_repository import (
    SqlAlchemyPlayerSeasonRepository,
)
from src.rating.application.rating_service import RatingService, TeamSeasonNotFound
from src.rating.infrastructure.sqlalchemy.overall_cache_repo import (
    SqlAlchemyOverallCacheRepo,
)
from src.rating.infrastructure.sqlalchemy.team_season_directory import (
    SqlAlchemyTeamSeasonDirectory,
)
from src.roster.domain.entities import Team, TeamSeason
from src.shared_kernel.value_objects import Role


class SqlAlchemyTeamStrengthSource:
    def __init__(self, session: Session) -> None:
        self._session = session

    def _rating(self) -> RatingService:
        return RatingService(
            SqlAlchemyPlayerSeasonRepository(self._session),
            SqlAlchemyTeamSeasonDirectory(self._session),
            SqlAlchemyOverallCacheRepo(self._session),
        )

    def role_overalls(self, team_season_id: int) -> dict[Role, float]:
        rated = self._rating().get(team_season_id)  # read-through; propaga as exceções de rating
        return {role: o.value for role, o in rated.overall.role_overalls.items()}

    def label(self, team_season_id: int) -> str:
        short_code = self._session.scalar(
            select(Team.short_code)
            .join(TeamSeason, TeamSeason.team_id == Team.id)
            .where(TeamSeason.id == team_season_id)
        )
        if short_code is None:
            raise TeamSeasonNotFound(team_season_id)
        return short_code

    def season_id(self, team_season_id: int) -> int | None:
        return self._session.scalar(
            select(TeamSeason.season_id).where(TeamSeason.id == team_season_id)
        )
```

Criar `backend/src/simulation/infrastructure/__init__.py` e `.../sqlalchemy/__init__.py` vazios.

- [ ] **Step 2: Escrever `backend/tests/simulation/infrastructure/test_team_strength_source.py`**

```python
import datetime as dt

import pytest

from src.performance.domain.entities import PlayerSeasonProfile
from src.rating.application.rating_service import EmptyCohort, TeamSeasonNotFound
from src.rating.domain.services import IncompleteRoster
from src.roster.domain.entities import League, Player, Region, Season, Team, TeamSeason
from src.shared_kernel.value_objects import Role
from src.simulation.application.ports import TeamStrengthSource
from src.simulation.infrastructure.sqlalchemy.team_strength_source import (
    SqlAlchemyTeamStrengthSource,
)

pytestmark = pytest.mark.db

_ROLES = (Role.TOP, Role.JUNGLE, Role.MID, Role.ADC, Role.SUPPORT)
_UTC = dt.timezone.utc


def _metrics(i):
    return dict(
        kda=3.0 + i * 0.1, cs_per_min=8.0, gold_share=0.2, kill_participation=0.6,
        damage_share=0.2, vision_score_per_min=1.0, consistency_score=70.0,
    )


@pytest.fixture
def full_team(db_session):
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
    for i, role in enumerate(_ROLES):
        p = Player(handle=f"T1-{role.value}", home_region_id=kr.id)
        db_session.add(p)
        db_session.flush()
        db_session.add(PlayerSeasonProfile(
            player_id=p.id, team_season_id=ts.id, role=role, games_played=18,
            created_at=dt.datetime(2024, 1, 20, tzinfo=_UTC), **_metrics(i)))
    db_session.flush()
    return {"ts_id": ts.id, "season_id": season.id, "region_id": kr.id}


def test_satisfies_protocol(db_session):
    assert isinstance(SqlAlchemyTeamStrengthSource(db_session), TeamStrengthSource)


def test_role_overalls_five_float_roles(db_session, full_team):
    ov = SqlAlchemyTeamStrengthSource(db_session).role_overalls(full_team["ts_id"])
    assert set(ov) == set(_ROLES)
    assert all(isinstance(v, float) and 0.0 <= v <= 100.0 for v in ov.values())


def test_label_and_season_id(db_session, full_team):
    src = SqlAlchemyTeamStrengthSource(db_session)
    assert src.label(full_team["ts_id"]) == "T1"
    assert src.season_id(full_team["ts_id"]) == full_team["season_id"]


def test_unknown_team_season_raises(db_session):
    src = SqlAlchemyTeamStrengthSource(db_session)
    with pytest.raises(TeamSeasonNotFound):
        src.role_overalls(999999)
    with pytest.raises(TeamSeasonNotFound):
        src.label(999999)


def test_incomplete_roster_propagates(db_session, full_team):
    # remove o SUPPORT
    from sqlalchemy import delete
    db_session.execute(
        delete(PlayerSeasonProfile).where(PlayerSeasonProfile.role == Role.SUPPORT)
    )
    db_session.flush()
    with pytest.raises(IncompleteRoster):
        SqlAlchemyTeamStrengthSource(db_session).role_overalls(full_team["ts_id"])


def test_empty_cohort_propagates(db_session, full_team):
    # move o time pra outra região -> cohort (role+season+região da liga) fica vazio
    from src.roster.domain.entities import Team as TeamModel
    other = Region(name="Europe", code="EU")
    db_session.add(other)
    db_session.flush()
    db_session.execute(
        __import__("sqlalchemy").update(TeamModel)
        .where(TeamModel.id.in_(select_team_ids := _team_ids(db_session, full_team["ts_id"])))
        .values(region_id=other.id)
    )
    db_session.flush()
    with pytest.raises(EmptyCohort):
        SqlAlchemyTeamStrengthSource(db_session).role_overalls(full_team["ts_id"])


def _team_ids(session, ts_id):
    from sqlalchemy import select as _sel
    return _sel(TeamSeason.team_id).where(TeamSeason.id == ts_id)
```

> Se o `test_empty_cohort_propagates` ficar difícil de montar limpo, simplifique:
> `db_session.execute(update(Team).where(Team.id == <team do ts>).values(region_id=<nova região>))`,
> resolvendo o team id com um `select` simples antes. O ponto é: time fora da
> região da liga → `list_for_cohort` volta `[]` → `EmptyCohort`.

Criar `backend/tests/simulation/infrastructure/__init__.py` vazio.

- [ ] **Step 3: Rodar — falha**

Run: `cd backend && python -m pytest tests/simulation/infrastructure/test_team_strength_source.py -v`
Expected: FAIL (import).

- [ ] **Step 4: (impl no Step 1 — rodar de novo)**

Run: `cd backend && python -m pytest tests/simulation/infrastructure/test_team_strength_source.py -v`
Expected: 6 PASS. Se `test_empty_cohort_propagates` falhar por montagem confusa do cenário, reescrever conforme a nota do Step 2 (update simples de `Team.region_id`).

- [ ] **Step 5: Suíte completa**

Run: `cd backend && python -m pytest -q`
Expected: 119 passed (113 + 6).

- [ ] **Step 6: Commit**

```bash
git add backend/src/simulation/infrastructure backend/tests/simulation/infrastructure
git commit -m "feat(simulation): SqlAlchemyTeamStrengthSource (adapter sobre RatingService)"
```

---

## Task 5: `SqlAlchemyChemistryRosterSource` + `_splits_together`

**Files:**
- Create: `backend/src/simulation/infrastructure/sqlalchemy/chemistry_roster_source.py`
- Create: `backend/tests/simulation/infrastructure/test_chemistry_roster_source.py`

**Interfaces:**
- Consumes: `db_session`; `SqlAlchemyPlayerSeasonRepository` (performance); `select_starters` (`src.rating.domain.services`); models `Player`/`Season`/`TeamSeason` (roster), `PlayerSeasonProfile` (performance)
- Produces: `src.simulation.infrastructure.sqlalchemy.chemistry_roster_source.SqlAlchemyChemistryRosterSource(session)` — satisfaz `ChemistryRosterSource`

- [ ] **Step 1: `backend/src/simulation/infrastructure/sqlalchemy/chemistry_roster_source.py`**

```python
"""Adapter de ChemistryRosterSource — titulares + splits_together do banco."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.performance.domain.entities import PlayerSeasonProfile
from src.performance.infrastructure.sqlalchemy.player_season_repository import (
    SqlAlchemyPlayerSeasonRepository,
)
from src.rating.domain.services import select_starters
from src.roster.domain.entities import Player, Season, TeamSeason

_SPLIT_RANK = {"Winter": 0, "Spring": 1, "Summer": 2}


def _rank(split_name: str) -> int:
    return _SPLIT_RANK.get(split_name, 1)


class SqlAlchemyChemistryRosterSource:
    def __init__(self, session: Session) -> None:
        self._session = session

    def roster(self, team_season_id: int) -> list[dict]:
        team_id, cur_season_id = self._session.execute(
            select(TeamSeason.team_id, TeamSeason.season_id).where(
                TeamSeason.id == team_season_id
            )
        ).one()

        profiles = SqlAlchemyPlayerSeasonRepository(self._session).list_for_team_season(
            team_season_id
        )
        starters = select_starters(profiles)  # levanta IncompleteRoster
        calendar = self._team_calendar(team_id)

        out: list[dict] = []
        for starter in starters.values():
            player = self._session.get(Player, starter.player_id)
            out.append(
                {
                    "team_id": team_id,
                    "country": player.country,
                    "home_region_id": player.home_region_id,
                    "splits_together": self._splits_together(
                        starter.player_id, team_id, cur_season_id, calendar
                    ),
                }
            )
        return out

    def _team_calendar(self, team_id: int) -> list[int]:
        """season_ids em que o time teve team_season, ordenados cronologicamente."""
        rows = self._session.execute(
            select(Season.id, Season.year, Season.split_name)
            .join(TeamSeason, TeamSeason.season_id == Season.id)
            .where(TeamSeason.team_id == team_id)
        ).all()
        rows.sort(key=lambda r: (r[1], _rank(r[2])))
        return [r[0] for r in rows]

    def _splits_together(
        self, player_id: int, team_id: int, cur_season_id: int, calendar: list[int]
    ) -> int:
        """Comprimento do sufixo contíguo (no calendário do time, terminando na
        season atual) em que o jogador esteve no time — menos 1 (a season atual
        em si não é 'continuidade'), piso 0, cap 3."""
        player_season_ids = set(
            self._session.scalars(
                select(TeamSeason.season_id)
                .join(
                    PlayerSeasonProfile,
                    PlayerSeasonProfile.team_season_id == TeamSeason.id,
                )
                .where(
                    PlayerSeasonProfile.player_id == player_id,
                    TeamSeason.team_id == team_id,
                )
            )
        )
        try:
            idx = calendar.index(cur_season_id)
        except ValueError:
            return 0
        run = 0
        while idx >= 0 and calendar[idx] in player_season_ids:
            run += 1
            idx -= 1
        return min(max(run - 1, 0), 3)
```

- [ ] **Step 2: Escrever `backend/tests/simulation/infrastructure/test_chemistry_roster_source.py`**

```python
import datetime as dt

import pytest

from src.performance.domain.entities import PlayerSeasonProfile
from src.roster.domain.entities import League, Player, Region, Season, Team, TeamSeason
from src.shared_kernel.value_objects import Role
from src.simulation.application.ports import ChemistryRosterSource
from src.simulation.infrastructure.sqlalchemy.chemistry_roster_source import (
    SqlAlchemyChemistryRosterSource,
)

pytestmark = pytest.mark.db

_ROLES = (Role.TOP, Role.JUNGLE, Role.MID, Role.ADC, Role.SUPPORT)


def _m():
    return dict(kda=3.0, cs_per_min=8.0, gold_share=0.2, kill_participation=0.6,
               damage_share=0.2, vision_score_per_min=1.0, consistency_score=70.0)


@pytest.fixture
def league_ctx(db_session):
    kr = Region(name="Korea", code="KR")
    db_session.add(kr)
    db_session.flush()
    league = League(region_id=kr.id, name="LCK", tier=1)
    db_session.add(league)
    db_session.flush()
    team = Team(name="T1", short_code="T1", region_id=kr.id)
    db_session.add(team)
    db_session.flush()
    return {"league": league, "team": team, "region": kr, "db": db_session}


def _season(ctx, year):
    s = Season(league_id=ctx["league"].id, year=year, split_name="Spring",
               patch_start=f"{year - 2010}.1", patch_end=f"{year - 2010}.8",
               start_date=dt.date(year, 1, 15))
    ctx["db"].add(s)
    ctx["db"].flush()
    ts = TeamSeason(team_id=ctx["team"].id, season_id=s.id)
    ctx["db"].add(ts)
    ctx["db"].flush()
    return s, ts


def _fill_roster(ctx, ts, players_by_role):
    for role in _ROLES:
        ctx["db"].add(PlayerSeasonProfile(
            player_id=players_by_role[role].id, team_season_id=ts.id, role=role,
            games_played=18, **_m()))
    ctx["db"].flush()


def test_roster_returns_five_dicts_with_four_keys(league_ctx):
    ctx = league_ctx
    _, ts = _season(ctx, 2024)
    players = {}
    for role in _ROLES:
        p = Player(handle=f"p-{role.value}", country="KR", home_region_id=ctx["region"].id)
        ctx["db"].add(p)
        ctx["db"].flush()
        players[role] = p
    _fill_roster(ctx, ts, players)

    roster = SqlAlchemyChemistryRosterSource(ctx["db"]).roster(ts.id)
    assert len(roster) == 5
    assert all(set(d) == {"team_id", "country", "home_region_id", "splits_together"} for d in roster)
    assert isinstance(SqlAlchemyChemistryRosterSource(ctx["db"]), ChemistryRosterSource)


def test_splits_together_new_player_is_zero(league_ctx):
    ctx = league_ctx
    _, ts = _season(ctx, 2024)
    players = {r: Player(handle=f"n-{r.value}", country="KR", home_region_id=ctx["region"].id) for r in _ROLES}
    ctx["db"].add_all(list(players.values()))
    ctx["db"].flush()
    _fill_roster(ctx, ts, players)
    roster = SqlAlchemyChemistryRosterSource(ctx["db"]).roster(ts.id)
    assert all(d["splits_together"] == 0 for d in roster)


def test_splits_together_counts_contiguous_prior_seasons(league_ctx):
    ctx = league_ctx
    # MID fica 4 seasons seguidas (2021..2024); as outras roles são novas a cada ano
    mid = Player(handle="faker", country="KR", home_region_id=ctx["region"].id)
    ctx["db"].add(mid)
    ctx["db"].flush()
    ts_by_year = {}
    for year in (2021, 2022, 2023, 2024):
        _, ts = _season(ctx, year)
        ts_by_year[year] = ts
        others = {r: Player(handle=f"{r.value}-{year}", country="KR", home_region_id=ctx["region"].id)
                  for r in _ROLES if r != Role.MID}
        ctx["db"].add_all(list(others.values()))
        ctx["db"].flush()
        for role in _ROLES:
            player = mid if role == Role.MID else others[role]
            ctx["db"].add(PlayerSeasonProfile(
                player_id=player.id, team_season_id=ts.id, role=role, games_played=18, **_m()))
        ctx["db"].flush()

    roster_2024 = SqlAlchemyChemistryRosterSource(ctx["db"]).roster(ts_by_year[2024].id)
    mid_entry = next(d for d in roster_2024 if d["team_id"] == ctx["team"].id)  # todos são do mesmo team
    mid_splits = [d["splits_together"] for d in roster_2024]
    # o MID tem 3 anteriores contíguas -> cap 3; os outros -> 0
    assert 3 in mid_splits
    assert mid_splits.count(0) == 4

    roster_2023 = SqlAlchemyChemistryRosterSource(ctx["db"]).roster(ts_by_year[2023].id)
    assert 2 in [d["splits_together"] for d in roster_2023]  # 2021,2022 anteriores


def test_splits_together_gap_breaks_the_run(league_ctx):
    ctx = league_ctx
    top = Player(handle="zeus", country="KR", home_region_id=ctx["region"].id)
    ctx["db"].add(top)
    ctx["db"].flush()
    ts_by_year = {}
    # jogador em 2021 e 2023-2024, FORA em 2022
    for year in (2021, 2022, 2023, 2024):
        _, ts = _season(ctx, year)
        ts_by_year[year] = ts
        fill = {r: Player(handle=f"{r.value}-{year}", country="KR", home_region_id=ctx["region"].id) for r in _ROLES}
        ctx["db"].add_all(list(fill.values()))
        ctx["db"].flush()
        for role in _ROLES:
            if role == Role.TOP and year != 2022:
                player = top
            else:
                player = fill[role]
            ctx["db"].add(PlayerSeasonProfile(
                player_id=player.id, team_season_id=ts.id, role=role, games_played=18, **_m()))
        ctx["db"].flush()

    roster_2024 = SqlAlchemyChemistryRosterSource(ctx["db"]).roster(ts_by_year[2024].id)
    # 2024 (atual) + 2023 contíguo -> run 2 -> splits 1; 2022 quebra a sequência
    assert sorted(d["splits_together"] for d in roster_2024) == [0, 0, 0, 0, 1]
```

> Nota: nos testes de `splits_together`, todas as 5 roles são do mesmo `team_id`,
> então filtrar "o dict do jogador X" pelo `team_id` não distingue. Os asserts
> usam a *distribuição* dos valores (`sorted(...)` / `count(0)` / `3 in ...`),
> que é suficiente: só uma role tem histórico, as outras 4 são novas. Se
> precisar isolar por jogador, o implementer pode adicionar `player_id` ao dict
> de saída TEMPORARIAMENTE no teste — mas o dict de produção fica com as 4
> chaves da spec.

- [ ] **Step 3: Rodar — falha**

Run: `cd backend && python -m pytest tests/simulation/infrastructure/test_chemistry_roster_source.py -v`
Expected: FAIL (import).

- [ ] **Step 4: (impl no Step 1 — rodar de novo, ajustar os testes se a montagem estiver bugada)**

Run: `cd backend && python -m pytest tests/simulation/infrastructure/test_chemistry_roster_source.py -v`
Expected: 4 PASS. O `test_splits_together_gap_breaks_the_run` tem um trecho meio confuso (`d not in []`) — limpar pra usar só `sorted(d["splits_together"] for d in roster_2024) == [0, 0, 0, 0, 1]`.

- [ ] **Step 5: Suíte completa**

Run: `cd backend && python -m pytest -q`
Expected: 123 passed (119 + 4).

- [ ] **Step 6: Commit**

```bash
git add backend/src/simulation/infrastructure/sqlalchemy/chemistry_roster_source.py backend/tests/simulation/infrastructure/test_chemistry_roster_source.py
git commit -m "feat(simulation): SqlAlchemyChemistryRosterSource + splits_together"
```

---

## Task 6: `SqlAlchemySimulatedMatchWriter`

**Files:**
- Create: `backend/src/simulation/infrastructure/sqlalchemy/simulated_match_writer.py`
- Create: `backend/tests/simulation/infrastructure/test_simulated_match_writer.py`

**Interfaces:**
- Consumes: `db_session`; `TeamStrengthSource` (port, Task 3); models `Game`/`Match` (competition), `Season`/`TeamSeason` (roster); `SimulatedMatch`/`GameResult` (Task 2)
- Produces: `src.simulation.infrastructure.sqlalchemy.simulated_match_writer.SqlAlchemySimulatedMatchWriter(session, strength)` — satisfaz `SimulatedMatchWriter`

- [ ] **Step 1: `backend/src/simulation/infrastructure/sqlalchemy/simulated_match_writer.py`**

```python
"""Persiste um SimulatedMatch em matches + games. Não commita."""
from __future__ import annotations

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.competition.domain.entities import Game, Match
from src.roster.domain.entities import Season, TeamSeason
from src.simulation.application.ports import TeamStrengthSource
from src.simulation.domain.entities import SimulatedMatch


class SqlAlchemySimulatedMatchWriter:
    def __init__(self, session: Session, strength: TeamStrengthSource) -> None:
        self._session = session
        self._strength = strength

    def persist(self, sim: SimulatedMatch) -> int:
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
        )
        self._session.add(match)
        self._session.flush()

        patch_cache: dict[int, str] = {}
        for g in sim.games:
            blue_ts = a if g.blue_side_is_a else b
            self._session.add(
                Game(
                    match_id=match.id,
                    game_number=g.game_number,
                    patch=self._patch_for(blue_ts, patch_cache),
                    blue_side_team_season_id=blue_ts,
                    winner_team_season_id=(a if g.winner_is_a else b),
                    duration_seconds=None,
                )
            )
        return match.id

    def _patch_for(self, team_season_id: int, cache: dict[int, str]) -> str:
        if team_season_id not in cache:
            patch = self._session.scalar(
                select(Season.patch_start)
                .join(TeamSeason, TeamSeason.season_id == Season.id)
                .where(TeamSeason.id == team_season_id)
            )
            cache[team_season_id] = patch or ""
        return cache[team_season_id]
```

- [ ] **Step 2: Escrever `backend/tests/simulation/infrastructure/test_simulated_match_writer.py`**

```python
import datetime as dt

import pytest
from sqlalchemy import func, select

from src.competition.domain.entities import Game, Match
from src.roster.domain.entities import League, Region, Season, Team, TeamSeason
from src.shared_kernel.value_objects import MatchFormat, Phase
from src.simulation.application.ports import SimulatedMatchWriter
from src.simulation.domain.entities import GameResult, PhaseResult, SimulatedMatch
from src.simulation.infrastructure.sqlalchemy.simulated_match_writer import (
    SqlAlchemySimulatedMatchWriter,
)

pytestmark = pytest.mark.db


class _FakeStrength:
    def __init__(self, seasons):
        self._s = seasons

    def role_overalls(self, ts_id):  # não usado pelo writer
        raise NotImplementedError

    def label(self, ts_id):
        raise NotImplementedError

    def season_id(self, ts_id):
        return self._s.get(ts_id)


def _pr(p):
    return PhaseResult(phase=Phase.TEAMFIGHT, raw_margin=0.0, state_entering=0.0,
                       effective_diff=0.0, win_probability_a=p)


def _sim(a, b, games_spec, winner_is_a, fmt=MatchFormat.BO3):
    games = [
        GameResult(game_number=i + 1, blue_side_is_a=(i % 2 == 0),
                   winner_is_a=w, phase_results=[_pr(0.5), _pr(0.5), _pr(0.5)])
        for i, w in enumerate(games_spec)
    ]
    return SimulatedMatch(
        team_season_a_id=a, team_season_b_id=b, match_format=fmt, seed=1,
        chemistry_modifier_a=0.0, chemistry_modifier_b=0.0, games=games,
        winner_is_a=winner_is_a, narrative_log=["Game 1: ...", "Série: X 2-1 Y."],
    )


@pytest.fixture
def two_team_seasons_same_season(db_session):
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
    out = []
    for code in ("T1", "GEN"):
        t = Team(name=code, short_code=code, region_id=kr.id)
        db_session.add(t)
        db_session.flush()
        ts = TeamSeason(team_id=t.id, season_id=season.id)
        db_session.add(ts)
        db_session.flush()
        out.append(ts.id)
    return {"a": out[0], "b": out[1], "season_id": season.id}


def test_satisfies_protocol(db_session):
    writer = SqlAlchemySimulatedMatchWriter(db_session, _FakeStrength({}))
    assert isinstance(writer, SimulatedMatchWriter)


def test_persists_match_and_games(db_session, two_team_seasons_same_season):
    ctx = two_team_seasons_same_season
    strength = _FakeStrength({ctx["a"]: ctx["season_id"], ctx["b"]: ctx["season_id"]})
    writer = SqlAlchemySimulatedMatchWriter(db_session, strength)

    sim = _sim(ctx["a"], ctx["b"], games_spec=[True, False, True], winner_is_a=True)
    match_id = writer.persist(sim)
    db_session.flush()

    match = db_session.get(Match, match_id)
    assert match.is_simulated is True
    assert match.season_id == ctx["season_id"]
    assert match.winner_team_season_id == ctx["a"]
    assert match.narrative_log == sim.narrative_log

    games = list(db_session.scalars(
        select(Game).where(Game.match_id == match_id).order_by(Game.game_number)
    ))
    assert [g.game_number for g in games] == [1, 2, 3]
    assert [g.blue_side_team_season_id for g in games] == [ctx["a"], ctx["b"], ctx["a"]]
    assert [g.winner_team_season_id for g in games] == [ctx["a"], ctx["b"], ctx["a"]]
    assert all(g.patch == "14.1" for g in games)


def test_cross_season_persists_null_season_id(db_session):
    # 2 seasons distintas na mesma liga
    kr = Region(name="Korea", code="KR")
    db_session.add(kr)
    db_session.flush()
    league = League(region_id=kr.id, name="LCK", tier=1)
    db_session.add(league)
    db_session.flush()
    ts_ids = []
    season_ids = []
    for year in (2023, 2024):
        s = Season(league_id=league.id, year=year, split_name="Spring",
                   patch_start=f"{year - 2010}.1", patch_end=f"{year - 2010}.8",
                   start_date=dt.date(year, 1, 15))
        t = Team(name=f"T{year}", short_code=f"T{year % 100}", region_id=kr.id)
        db_session.add_all([s, t])
        db_session.flush()
        ts = TeamSeason(team_id=t.id, season_id=s.id)
        db_session.add(ts)
        db_session.flush()
        ts_ids.append(ts.id)
        season_ids.append(s.id)

    strength = _FakeStrength({ts_ids[0]: season_ids[0], ts_ids[1]: season_ids[1]})
    writer = SqlAlchemySimulatedMatchWriter(db_session, strength)
    match_id = writer.persist(_sim(ts_ids[0], ts_ids[1], [True, True], winner_is_a=True))
    db_session.flush()
    assert db_session.get(Match, match_id).season_id is None
```

- [ ] **Step 3: Rodar — falha**

Run: `cd backend && python -m pytest tests/simulation/infrastructure/test_simulated_match_writer.py -v`
Expected: FAIL (import).

- [ ] **Step 4: (impl no Step 1 — rodar de novo)**

Run: `cd backend && python -m pytest tests/simulation/infrastructure/test_simulated_match_writer.py -v`
Expected: 3 PASS.

- [ ] **Step 5: Suíte completa**

Run: `cd backend && python -m pytest -q`
Expected: 126 passed (123 + 3).

- [ ] **Step 6: Commit**

```bash
git add backend/src/simulation/infrastructure/sqlalchemy/simulated_match_writer.py backend/tests/simulation/infrastructure/test_simulated_match_writer.py
git commit -m "feat(simulation): SqlAlchemySimulatedMatchWriter (matches + games)"
```

---

## Task 7: Router `POST /simulation/matches`

**Files:**
- Create: `backend/interfaces/api/routers/simulation.py`
- Modify: `backend/interfaces/api/main.py`
- Test: `backend/tests/interfaces/test_simulation_api.py`

**Interfaces:**
- Consumes: `interfaces.api.deps.get_session`; `MatchSimulator` (Task 3); os 3 `SqlAlchemy*` adapters (Tasks 4–6); exceções `TeamSeasonNotFound`/`SeasonHasNoData`/`EmptyCohort` (`src.rating.application.rating_service`), `IncompleteRoster` (`src.rating.domain.services`); `MatchFormat`
- Produces: `interfaces.api.routers.simulation.router` — `POST /simulation/matches` → `SimulateOut`

- [ ] **Step 1: `backend/interfaces/api/routers/simulation.py`**

```python
"""Router do bounded context 'simulation'."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from interfaces.api.deps import get_session
from src.rating.application.rating_service import (
    EmptyCohort,
    SeasonHasNoData,
    TeamSeasonNotFound,
)
from src.rating.domain.services import IncompleteRoster
from src.shared_kernel.value_objects import MatchFormat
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

router = APIRouter(prefix="/simulation", tags=["simulation"])


class SimulateIn(BaseModel):
    team_season_a_id: int
    team_season_b_id: int
    match_format: MatchFormat = MatchFormat.BO3
    seed: int | None = None


class GameOut(BaseModel):
    game_number: int
    blue_side_team_season_id: int
    winner_team_season_id: int


class SimulateOut(BaseModel):
    match_id: int
    seed: int
    winner_team_season_id: int
    wins_a: int
    wins_b: int
    chemistry_modifier_a: float
    chemistry_modifier_b: float
    games: list[GameOut]
    narrative_log: list[str]


@router.post("/matches", response_model=SimulateOut)
def simulate_match(
    body: SimulateIn, session: Session = Depends(get_session)
) -> SimulateOut:
    a, b = body.team_season_a_id, body.team_season_b_id
    if a == b:
        raise HTTPException(status_code=422, detail="team_season A e B são o mesmo")

    strength = SqlAlchemyTeamStrengthSource(session)
    chem = SqlAlchemyChemistryRosterSource(session)
    writer = SqlAlchemySimulatedMatchWriter(session, strength)

    try:
        sim = MatchSimulator(strength, chem).simulate(a, b, body.match_format, body.seed)
        match_id = writer.persist(sim)
    except TeamSeasonNotFound:
        raise HTTPException(status_code=404, detail="team_season não existe")
    except SeasonHasNoData:
        raise HTTPException(status_code=404, detail="season sem player_seasons")
    except IncompleteRoster as e:
        raise HTTPException(
            status_code=422, detail={"missing_roles": [r.value for r in e.missing_roles]}
        )
    except EmptyCohort as e:
        raise HTTPException(
            status_code=422, detail={"empty_cohort_role": e.role.value}
        )

    session.commit()

    return SimulateOut(
        match_id=match_id,
        seed=sim.seed,
        winner_team_season_id=(a if sim.winner_is_a else b),
        wins_a=sim.wins_a,
        wins_b=sim.wins_b,
        chemistry_modifier_a=sim.chemistry_modifier_a,
        chemistry_modifier_b=sim.chemistry_modifier_b,
        games=[
            GameOut(
                game_number=g.game_number,
                blue_side_team_season_id=(a if g.blue_side_is_a else b),
                winner_team_season_id=(a if g.winner_is_a else b),
            )
            for g in sim.games
        ],
        narrative_log=sim.narrative_log,
    )
```

- [ ] **Step 2: Registrar em `backend/interfaces/api/main.py`**

O arquivo fica:

```python
"""Entry point da API FastAPI. Cada bounded context expõe seu próprio router
em interfaces/api/ — o domínio (src/) não conhece FastAPI diretamente."""
from fastapi import FastAPI

from interfaces.api.routers import rating, roster, simulation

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
app.include_router(simulation.router)
```

- [ ] **Step 3: Escrever `backend/tests/interfaces/test_simulation_api.py`**

```python
import datetime as dt

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from interfaces.api.deps import get_session
from interfaces.api.main import app
from src.competition.domain.entities import Match
from src.performance.domain.entities import PlayerSeasonProfile
from src.roster.domain.entities import League, Player, Region, Season, Team, TeamSeason
from src.shared_kernel.value_objects import Role

pytestmark = pytest.mark.db

_ROLES = (Role.TOP, Role.JUNGLE, Role.MID, Role.ADC, Role.SUPPORT)
_UTC = dt.timezone.utc


@pytest.fixture
def client(db_session):
    app.dependency_overrides[get_session] = lambda: db_session
    yield TestClient(app)
    app.dependency_overrides.clear()


def _m(i):
    return dict(kda=3.0 + i * 0.2, cs_per_min=8.0, gold_share=0.2, kill_participation=0.6,
               damage_share=0.2, vision_score_per_min=1.0, consistency_score=70.0)


@pytest.fixture
def two_full_teams(db_session):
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
    ids = {}
    for code, bump in (("T1", 3), ("GEN", 0)):
        t = Team(name=code, short_code=code, region_id=kr.id)
        db_session.add(t)
        db_session.flush()
        ts = TeamSeason(team_id=t.id, season_id=season.id)
        db_session.add(ts)
        db_session.flush()
        for i, role in enumerate(_ROLES):
            p = Player(handle=f"{code}-{role.value}", country="KR", home_region_id=kr.id)
            db_session.add(p)
            db_session.flush()
            db_session.add(PlayerSeasonProfile(
                player_id=p.id, team_season_id=ts.id, role=role, games_played=18,
                created_at=dt.datetime(2024, 1, 20, tzinfo=_UTC), **_m(i + bump)))
        ids[code] = ts.id
    db_session.flush()
    return ids


def test_simulate_persists_and_returns_narrative(client, db_session, two_full_teams):
    r = client.post("/simulation/matches", json={
        "team_season_a_id": two_full_teams["T1"],
        "team_season_b_id": two_full_teams["GEN"],
        "match_format": "BO5", "seed": 7,
    })
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["match_id"] > 0
    assert body["seed"] == 7
    assert body["winner_team_season_id"] in (two_full_teams["T1"], two_full_teams["GEN"])
    assert len(body["narrative_log"]) == len(body["games"]) + 1
    assert body["narrative_log"][-1].startswith("Série:")
    assert db_session.scalar(select(func.count()).select_from(Match)) == 1


def test_same_seed_is_deterministic(client, two_full_teams):
    payload = {
        "team_season_a_id": two_full_teams["T1"],
        "team_season_b_id": two_full_teams["GEN"],
        "match_format": "BO5", "seed": 99,
    }
    w1 = client.post("/simulation/matches", json=payload).json()["winner_team_season_id"]
    w2 = client.post("/simulation/matches", json=payload).json()["winner_team_season_id"]
    assert w1 == w2


def test_unknown_team_season_404(client, two_full_teams):
    r = client.post("/simulation/matches", json={
        "team_season_a_id": two_full_teams["T1"], "team_season_b_id": 999999,
        "match_format": "BO1",
    })
    assert r.status_code == 404


def test_same_team_422(client, two_full_teams):
    r = client.post("/simulation/matches", json={
        "team_season_a_id": two_full_teams["T1"], "team_season_b_id": two_full_teams["T1"],
        "match_format": "BO1",
    })
    assert r.status_code == 422


def test_incomplete_roster_422(client, db_session, two_full_teams):
    from sqlalchemy import delete
    db_session.execute(
        delete(PlayerSeasonProfile).where(
            PlayerSeasonProfile.team_season_id == two_full_teams["GEN"],
            PlayerSeasonProfile.role == Role.SUPPORT,
        )
    )
    db_session.flush()
    r = client.post("/simulation/matches", json={
        "team_season_a_id": two_full_teams["T1"], "team_season_b_id": two_full_teams["GEN"],
        "match_format": "BO1", "seed": 1,
    })
    assert r.status_code == 422
    assert r.json()["detail"] == {"missing_roles": ["SUPPORT"]}
```

- [ ] **Step 4: Rodar — falha**

Run: `cd backend && python -m pytest tests/interfaces/test_simulation_api.py -v`
Expected: FAIL (404 nas rotas / ImportError).

- [ ] **Step 5: (impl nos Steps 1-2 — rodar de novo)**

Run: `cd backend && python -m pytest tests/interfaces/test_simulation_api.py -v`
Expected: 5 PASS.

- [ ] **Step 6: Suíte completa + smoke**

Run: `cd backend && python -m pytest -q`
Expected: 131 passed (126 + 5).
Run: `cd backend && python -m pytest -q -m "not db"`
Expected: 74 passed (os testes novos das Tasks 4-7 são todos `db`); `test_health_still_ok` continua no "passed".
Run: `cd backend && python -m alembic check`
Expected: `No new upgrade operations detected.`
Smoke (opcional): `python -m alembic downgrade base && python -m alembic upgrade head && python -m scripts.seed && python -m scripts.recompute_ratings`, subir `uvicorn`, `curl -XPOST localhost:8000/simulation/matches -H 'content-type: application/json' -d '{"team_season_a_id":1,"team_season_b_id":2,"match_format":"BO5","seed":7}'` → JSON com `narrative_log`. Depois `alembic downgrade base && alembic upgrade head`.

- [ ] **Step 7: Commit**

```bash
git add backend/interfaces/api/routers/simulation.py backend/interfaces/api/main.py backend/tests/interfaces/test_simulation_api.py
git commit -m "feat(api): POST /simulation/matches"
```

---

## Task 8: Docs — README + CLAUDE.md

**Files:**
- Modify: `README.md`, `CLAUDE.md`

**Interfaces:** nenhuma (documentação).

- [ ] **Step 1: `CLAUDE.md` — seção Arquitetura, contexto `simulation`**

Substituir o bullet `- **`simulation`** — ...` (e seus 3 sub-bullets) por:

```
- **`simulation`** — motor de partida em 3 fases (`LANING` → `OBJECTIVES` → `TEAMFIGHT`):
  - `PhaseScorer.score()` agrega os 5 overalls de role num score de fase via `PHASE_WEIGHTS[phase]`.
  - `CarryOverEngine.simulate_phases()` encadeia as fases por um `state` acumulado (tipo Elo/bola de neve): `effective_diff = raw_margin + state`, prob logística com constante `k`, depois `state = decay*state + gain*raw_margin`. A vantagem construída em laning/objetivos pode inverter o favorito no teamfight.
  - `ChemistryCalculator.team_modifier()` — modificador ±5% inspirado no chemistry do FIFA (splits juntos, mesma nacionalidade, mesma região).
  - `MatchSimulator` (`application/`) orquestra a partida: pega os overalls por role via C (`TeamStrengthSource` → `RatingService.get`), aplica o chemistry escalando os overalls (`adj = overall * (1 + modifier)`), roda as 3 fases, decide o vencedor de cada game por Bernoulli no `win_probability_a` do teamfight, encadeia a série BoN, e gera o narrative log (`domain/narrative.py`, uma linha por game + resumo). `SqlAlchemySimulatedMatchWriter` persiste em `matches` (`is_simulated=true`, `narrative_log` JSONB) + `games`. `matches.season_id` é nullable — partida cross-era (Time Machine) grava `NULL`. `splits_together` do chemistry vem de query real sobre `player_seasons` (sufixo contíguo no calendário do time).
```

- [ ] **Step 2: `CLAUDE.md` — bloco de comandos**

Após `uvicorn interfaces.api.main:app --reload` no bloco de comandos, o endpoint de simulação é auto-documentado pelo FastAPI; adicionar uma linha de exemplo logo abaixo do bloco:

`Simular uma partida: `POST /simulation/matches` com `{team_season_a_id, team_season_b_id, match_format: "BO1"|"BO3"|"BO5", seed?}` → série + narrative log; persiste em `matches`/`games`.`

- [ ] **Step 3: `CLAUDE.md` — seção Schema**

Onde descreve `matches`/`games`, acrescentar: "`matches.season_id` é nullable (partidas simuladas cross-era não têm season única); `matches.narrative_log JSONB` guarda o log gerado por B; `matches.is_simulated` distingue partida real de gerada."

- [ ] **Step 4: `README.md` — seção Arquitetura**

No bullet `simulation` da lista de contextos, acrescentar ao fim: "— `MatchSimulator` orquestra a partida completa (série BoN, chemistry, narrative log) e serve `POST /simulation/matches`, persistindo em `matches`/`games`."

- [ ] **Step 5: `README.md` — seção Status / features**

Se houver uma lista de features/roadmap com "simulação de partidas", marcar o motor de partida ponta-a-ponta como implementado (dataset → overall → simulação → resultado + narrative log). Ajustar o texto de "Status" que diz "projeto em fase de design/prototipagem" para refletir que o MVP do motor está fechado (mas o ETL real segue pendente).

- [ ] **Step 6: Verificar que nada quebrou**

Run: `cd backend && python -m pytest -q`
Expected: 131 passed.

- [ ] **Step 7: Commit**

```bash
git add README.md CLAUDE.md
git commit -m "docs: orquestração de partida (POST /simulation/matches, narrative log, matches nullable season)"
```

---

## Self-Review

**1. Spec coverage:**

| Requisito do spec | Task |
|---|---|
| Migration `0003`: `matches.season_id` nullable + `matches.narrative_log JSONB` | 1 |
| `Match` model: season_id nullable + narrative_log | 1 |
| `alembic check` limpo; downgrade destrutivo documentado | 1 (Steps 3-4) |
| `test_migrations` assert narrative_log + season_id nullable | 1 (Step 5) |
| Reshape `SimulatedMatch` + `GameResult`; `PhaseResult` intocado | 2 |
| `narrative.py`: `describe_game` (6 padrões), `_minute_mark` determinístico, `summarize_series`, `build_narrative_log` | 2 |
| `simulation/application/ports.py` sem SQLAlchemy — 3 Protocols | 3 |
| `MatchSimulator.simulate`: seed handling, chemistry escala overalls, Bernoulli no teamfight, BoN para em wins_needed, narrative | 3 |
| `simulate_phases` chamado sem `phases` | 3 (Step 4) |
| Determinismo (mesmo seed) + `seed=None` retorna seed reproduzível | 3 (testes) |
| `SqlAlchemyTeamStrengthSource` (role_overalls via RatingService.get, label, season_id) | 4 |
| Propaga `TeamSeasonNotFound`/`IncompleteRoster`/`EmptyCohort`/`SeasonHasNoData` | 4 (testes) + 7 (router mapeia) |
| `SqlAlchemyChemistryRosterSource` (starters + 4 chaves) | 5 |
| `_splits_together`: sufixo contíguo no calendário do time, `run - 1`, piso 0, cap 3 | 5 |
| `SqlAlchemySimulatedMatchWriter` (matches + games, não commita) | 6 |
| cross-season → `matches.season_id NULL`; mesma season → id | 6 (teste) |
| `blue_side` alterna; `patch` = season do lado azul; `duration_seconds NULL` | 6 |
| Router `POST /simulation/matches` → `SimulateOut` | 7 |
| `a == b` → 422; unknown → 404; IncompleteRoster/EmptyCohort → 422; SeasonHasNoData → 404 | 7 |
| `session.commit()` no endpoint (persiste) | 7 (Step 1) |
| `main.py` registra `simulation.router` | 7 (Step 2) |
| Sem CLND | (nenhuma — decisão de spec, sem tarefa) |
| README + CLAUDE.md | 8 |
| Critério de pronto (comandos finais) | 1, 7 |
| `simulation/domain/services.py`, os 2 testes de sim, `rating/**`, `performance/**` intocados | verificado (só `competition/entities.py` muda, na Task 1) |

Sem lacunas.

**2. Placeholder scan:** os Steps "impl no Step 1 — rodar de novo" (Tasks 4/5/6/7) referem-se a código escrito no MESMO task, num step acima — não a placeholder. Os testes das Tasks 4/5 têm trechos de montagem de cenário com nota "se ficar confuso, simplifique assim" — orientação concreta de fallback com o texto escrito, não um TODO. Nenhum "TBD"/"implementar depois"/"add error handling".

**3. Type consistency:**
- `SimulatedMatch` campos (Task 2) vs uso em `MatchSimulator` (Task 3), `writer.persist` (Task 6), router (Task 7): `team_season_a_id`, `team_season_b_id`, `match_format`, `seed`, `chemistry_modifier_a/b`, `games`, `winner_is_a`, `narrative_log`, `wins_a`/`wins_b` (properties). Todos batem. ✓
- `GameResult` campos: `game_number`, `blue_side_is_a`, `winner_is_a`, `phase_results`. Usado em narrative (Task 2), simulator (Task 3), writer (Task 6). ✓
- `TeamStrengthSource` (Task 3 ports) — `role_overalls -> dict[Role, float]`, `label -> str`, `season_id -> int | None`. Impl em Task 4 bate. Consumido por `MatchSimulator` (Task 3) e `SqlAlchemySimulatedMatchWriter` (Task 6, só `season_id`). ✓
- `ChemistryRosterSource.roster -> list[dict]` (4 chaves) — Task 5 impl; consumido por `MatchSimulator` que passa direto pro `ChemistryCalculator().team_modifier(roster)` que espera dicts com `team_id`/`splits_together`/`country`/`home_region_id`. ✓
- `SimulatedMatchWriter.persist(sim) -> int` — Task 6 impl; consumido pelo router (Task 7). ✓
- Exceções: `TeamSeasonNotFound`/`SeasonHasNoData`/`EmptyCohort` de `src.rating.application.rating_service`; `IncompleteRoster` de `src.rating.domain.services`. Router (Task 7) importa dos lugares certos. `RatingService.get` (confirmado no código atual) levanta as 4. ✓
- Contagens de teste: 100 (T1) → 107 (T2, +7) → 113 (T3, +6) → 119 (T4, +6) → 123 (T5, +4) → 126 (T6, +3) → 131 (T7, +5). Consistente; os steps mandam rodar e conferir.

Sem inconsistências além da corrigida acima.
