# E3b — ETL Leaguepedia/Cargo (prêmios individuais e colocação de playoff) — Plano de Implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ingerir prêmios individuais de pro-players (MVP, All-Pro, Rookie) e colocações reais de torneios/playoffs (`final_standing`) da API Cargo do Leaguepedia, estruturando um catálogo parametrizado (`awards` e `player_awards`) e resolvendo os débitos técnicos **TD-25** e **TD-6**.

**Architecture:** Bounded contexts `roster` (schema de prêmios) e `performance` (`src/performance/infrastructure/etl/leaguepedia/`). O `CargoClient` já existente consulta `IndividualAchievements` e `TournamentResults`. Funções puras em `awards_parser.py` normalizam texto de prêmios e torneios. `LeaguepediaAwardsLoader` grava `player_awards` e atualiza `team_seasons.final_standing`. CLI `scripts.etl_leaguepedia_awards` orquestra a transação e exibe relatório estruturado.

**Tech Stack:** Python 3.12, PostgreSQL, SQLAlchemy 2.0, Alembic, httpx, pytest.

---

## Global Constraints

- Python 3.12, `from __future__ import annotations` em todo arquivo novo.
- `ruff check .` limpo (configurado em `backend/pyproject.toml`).
- Funções puras de `awards_parser.py` nunca importam SQLAlchemy nem httpx.
- `awards_loader.py` e `awards_service.py` **nunca** executam `commit()` — apenas a CLI e testes de integração commitam.
- Nenhum teste unitário faz chamada de rede real — requests Cargo via `httpx.MockTransport`.
- Regra de commits: **NUNCA incluir nomes ou IDs de tasks nos commits** (ex: usar `feat(roster): catalogo de premios e schema de player_awards`, nunca `feat: task 1`).
- Comandos CLI com `rtk` (ex: `rtk python -m pytest ...`, `rtk git ...`).

---

## File Structure

**Novos arquivos:**
- `backend/alembic/versions/0011_awards_and_player_awards.py` — Migration para tabelas `awards` e `player_awards`.
- `backend/src/performance/infrastructure/etl/leaguepedia/awards_parser.py` — Funções puras (`parse_award_code`, `is_playoff_event`, `match_tournament_to_season`).
- `backend/src/performance/infrastructure/etl/leaguepedia/awards_loader.py` — `LeaguepediaAwardsLoader` (upsert `player_awards` e update `team_seasons.final_standing`).
- `backend/src/performance/infrastructure/etl/leaguepedia/awards_service.py` — `LeaguepediaAwardsService` e dataclass `AwardsSyncReport`.
- `backend/scripts/etl_leaguepedia_awards/__init__.py` — Pacote da CLI.
- `backend/scripts/etl_leaguepedia_awards/__main__.py` — Entrypoint da CLI (`main(argv)`).

**Arquivos modificados:**
- `backend/src/roster/domain/entities.py` — Modelos `Award` e `PlayerAward`.
- `backend/src/interfaces/api/deps.py` — Correção oportunista do **TD-6** (`session.rollback()` no `except`).
- `backend/tests/test_migrations.py` — Adiciona `awards` e `player_awards` nas tabelas esperadas.
- `docs/TECH_DEBT.md` — Move **TD-25** e **TD-6** para `## Resolvidos`.
- `CLAUDE.md` e `README.md` — Documenta comando da nova CLI.

**Novos testes:**
- `backend/tests/performance/infrastructure/etl/leaguepedia/test_awards_parser.py`
- `backend/tests/performance/infrastructure/etl/leaguepedia/test_awards_loader.py`
- `backend/tests/performance/infrastructure/etl/leaguepedia/test_awards_service.py`
- `backend/tests/scripts/test_etl_leaguepedia_awards_argparse.py`
- `backend/tests/scripts/test_etl_leaguepedia_awards.py`

---

## Task 1: Migration 0011 + Entidades `Award` e `PlayerAward`

**Files:**
- Modify: `backend/src/roster/domain/entities.py`
- Create: `backend/alembic/versions/0011_awards_and_player_awards.py`
- Modify: `backend/tests/test_migrations.py`

- [ ] **Step 1: Adicionar entidades no model `roster/domain/entities.py`**

Em `backend/src/roster/domain/entities.py`, adicione as classes `Award` e `PlayerAward`:

```python
class Award(Base):
    """Catálogo parametrizado de prêmios (MVP, All-Pro, Rookie)."""

    __tablename__ = "awards"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True)
    name: Mapped[str] = mapped_column(String(64))
    default_weight: Mapped[float] = mapped_column(
        Numeric(4, 2, asdecimal=False), server_default="1.0"
    )
    description: Mapped[str | None] = mapped_column(String(256), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class PlayerAward(Base):
    """Premiação individual conquistada por um pro-player numa season."""

    __tablename__ = "player_awards"
    __table_args__ = (
        UniqueConstraint("player_id", "season_id", "award_id", name="uq_player_season_award"),
        Index("idx_player_awards_player", "player_id"),
        Index("idx_player_awards_season", "season_id"),
        Index("idx_player_awards_award", "award_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="CASCADE"))
    season_id: Mapped[int] = mapped_column(ForeignKey("seasons.id", ondelete="CASCADE"))
    award_id: Mapped[int] = mapped_column(ForeignKey("awards.id", ondelete="RESTRICT"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    player: Mapped[Player] = relationship()
    season: Mapped[Season] = relationship()
    award: Mapped[Award] = relationship()
```

- [ ] **Step 2: Criar a migração Alembic `0011_awards_and_player_awards.py`**

Crie `backend/alembic/versions/0011_awards_and_player_awards.py`:

```python
"""awards and player_awards catalog

Revision ID: 0011
Revises: 0010
Create Date: 2026-09-05 18:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None

_INITIAL_AWARDS = [
    {"code": "SPLIT_MVP", "name": "Split MVP", "default_weight": 10.0, "description": "Melhor jogador do split regular"},
    {"code": "FINALS_MVP", "name": "Finals MVP", "default_weight": 8.0, "description": "Melhor jogador da grande final"},
    {"code": "ALL_PRO_1ST", "name": "1st All-Pro Team", "default_weight": 5.0, "description": "Melhor jogador do role na seleção do split"},
    {"code": "ALL_PRO_2ND", "name": "2nd All-Pro Team", "default_weight": 3.0, "description": "Segundo melhor jogador do role no split"},
    {"code": "ALL_PRO_3RD", "name": "3rd All-Pro Team", "default_weight": 1.5, "description": "Terceiro melhor jogador do role no split"},
    {"code": "ROOKIE_OF_SPLIT", "name": "Rookie of the Split", "default_weight": 4.0, "description": "Melhor estreante da temporada"},
]


def upgrade() -> None:
    awards_table = op.create_table(
        "awards",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("code", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=64), nullable=False),
        sa.Column("default_weight", sa.Numeric(precision=4, scale=2), server_default="1.0", nullable=False),
        sa.Column("description", sa.String(length=256), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_awards")),
        sa.UniqueConstraint("code", name=op.f("uq_awards_code")),
    )

    op.create_table(
        "player_awards",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("player_id", sa.Integer(), nullable=False),
        sa.Column("season_id", sa.Integer(), nullable=False),
        sa.Column("award_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["award_id"], ["awards.id"], name=op.f("fk_player_awards_award_id_awards"), ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["player_id"], ["players.id"], name=op.f("fk_player_awards_player_id_players"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["season_id"], ["seasons.id"], name=op.f("fk_player_awards_season_id_seasons"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_player_awards")),
        sa.UniqueConstraint("player_id", "season_id", "award_id", name="uq_player_season_award"),
    )
    op.create_index("idx_player_awards_player", "player_awards", ["player_id"], unique=False)
    op.create_index("idx_player_awards_season", "player_awards", ["season_id"], unique=False)
    op.create_index("idx_player_awards_award", "player_awards", ["award_id"], unique=False)

    op.bulk_insert(awards_table, _INITIAL_AWARDS)


def downgrade() -> None:
    op.drop_index("idx_player_awards_award", table_name="player_awards")
    op.drop_index("idx_player_awards_season", table_name="player_awards")
    op.drop_index("idx_player_awards_player", table_name="player_awards")
    op.drop_table("player_awards")
    op.drop_table("awards")
```

- [ ] **Step 3: Atualizar `tests/test_migrations.py`**

Em `backend/tests/test_migrations.py`:
Adicione `"awards"` e `"player_awards"` ao conjunto `EXPECTED_TABLES`.

- [ ] **Step 4: Executar migração e testar**

```bash
cd backend
rtk python -m alembic upgrade head
rtk python -m pytest tests/test_migrations.py -v
rtk python -m alembic check
```

Expected: migração aplica sem erros, `test_migrations.py` passa e `alembic check` reporta `No new upgrade operations detected`.

- [ ] **Step 5: Commit**

```bash
rtk git add backend/src/roster/domain/entities.py backend/alembic/versions/0011_awards_and_player_awards.py backend/tests/test_migrations.py
rtk git commit -m "feat(roster): tabelas de catalogo de premios e premios de jogadores com seed inicial"
```

---

## Task 2: Resolução Oportunista do TD-6 em `deps.py`

**Files:**
- Modify: `backend/src/interfaces/api/deps.py`
- Test: `backend/tests/interfaces/`

- [ ] **Step 1: Escrever teste de rollback em exceção**

Crie ou adicione em `backend/tests/interfaces/test_deps_session.py`:

```python
from __future__ import annotations

from unittest.mock import MagicMock, patch
import pytest

from src.interfaces.api.deps import get_session


def test_get_session_rolls_back_on_unhandled_exception():
    mock_session = MagicMock()
    with patch("src.interfaces.api.deps.SessionLocal", return_value=mock_session):
        gen = get_session()
        session = next(gen)
        assert session == mock_session

        with pytest.raises(RuntimeError, match="boom"):
            gen.throw(RuntimeError("boom"))

        mock_session.rollback.assert_called_once()
        mock_session.close.assert_called_once()
```

- [ ] **Step 2: Rodar teste para verificar falha**

```bash
cd backend
rtk python -m pytest tests/interfaces/test_deps_session.py -v
```

Expected: FAIL (rollback not called).

- [ ] **Step 3: Implementar rollback no `deps.py`**

Em `backend/src/interfaces/api/deps.py`:

```python
def get_session() -> Generator[Session, None, None]:
    session = SessionLocal()
    try:
        yield session
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
```

- [ ] **Step 4: Rodar teste para verificar sucesso**

```bash
cd backend
rtk python -m pytest tests/interfaces/test_deps_session.py -v
```

Expected: 1 PASS.

- [ ] **Step 5: Commit**

```bash
rtk git add backend/src/interfaces/api/deps.py backend/tests/interfaces/test_deps_session.py
rtk git commit -m "fix(interfaces): rollback explicito de sessao ao capturar excecao"
```

---

## Task 3: Funções Puras `awards_parser.py`

**Files:**
- Create: `backend/src/performance/infrastructure/etl/leaguepedia/awards_parser.py`
- Create: `backend/tests/performance/infrastructure/etl/leaguepedia/test_awards_parser.py`

- [ ] **Step 1: Escrever os testes unitários**

Crie `backend/tests/performance/infrastructure/etl/leaguepedia/test_awards_parser.py`:

```python
from __future__ import annotations

import pytest

from src.performance.infrastructure.etl.leaguepedia.awards_parser import (
    is_playoff_event,
    match_tournament_to_season,
    parse_award_code,
)


@pytest.mark.parametrize(
    "description,expected",
    [
        ("Regular Season MVP", "SPLIT_MVP"),
        ("Split MVP", "SPLIT_MVP"),
        ("Player of the Split", "SPLIT_MVP"),
        ("MVP", "SPLIT_MVP"),
        ("Finals MVP", "FINALS_MVP"),
        ("Playoff MVP", "FINALS_MVP"),
        ("1st All-Pro Team", "ALL_PRO_1ST"),
        ("All-Pro 1st Team", "ALL_PRO_1ST"),
        ("2nd All-Pro Team", "ALL_PRO_2ND"),
        ("All-Pro 2nd Team", "ALL_PRO_2ND"),
        ("3rd All-Pro Team", "ALL_PRO_3RD"),
        ("All-Pro 3rd Team", "ALL_PRO_3RD"),
        ("Rookie of the Split", "ROOKIE_OF_SPLIT"),
        ("Outstanding Rookie", "ROOKIE_OF_SPLIT"),
        ("Coach of the Split", None),
        ("Man of the Match", None),
        ("", None),
        (None, None),
    ],
)
def test_parse_award_code(description, expected):
    assert parse_award_code(description) == expected


@pytest.mark.parametrize(
    "event,expected",
    [
        ("LCK 2024 Spring Playoffs", True),
        ("CBLOL 2024 Split 1 Playoffs", True),
        ("LCS 2024 Championship", True),
        ("LEC 2024 Season Finals", True),
        ("LCK 2024 Spring Season", False),
        ("CBLOL 2024 Split 1", False),
    ],
)
def test_is_playoff_event(event, expected):
    assert is_playoff_event(event) is expected


def test_match_tournament_to_season():
    lookup = {
        ("LCK", 2024, "Spring"): 101,
        ("CBLOL", 2024, "Split 1"): 102,
    }
    assert match_tournament_to_season("LCK 2024 Spring Season", lookup) == 101
    assert match_tournament_to_season("LCK/2024 Season/Spring Season", lookup) == 101
    assert match_tournament_to_season("LCK 2024 Spring Playoffs", lookup) == 101
    assert match_tournament_to_season("CBLOL 2024 Split 1", lookup) == 102
    assert match_tournament_to_season("Unknown Event 2025", lookup) is None
```

- [ ] **Step 2: Rodar testes para verificar falha**

```bash
cd backend
rtk python -m pytest tests/performance/infrastructure/etl/leaguepedia/test_awards_parser.py -v
```

Expected: FAIL com `ModuleNotFoundError`.

- [ ] **Step 3: Implementar `awards_parser.py`**

Crie `backend/src/performance/infrastructure/etl/leaguepedia/awards_parser.py`:

```python
"""Funções puras de normalização de prêmios e torneios do Leaguepedia Cargo.

Sem I/O, sem dependência de banco de dados.
"""
from __future__ import annotations

import re

_AWARD_PATTERNS: list[tuple[re.Pattern, str]] = [
    (re.compile(r"\b(?:finals?|playoffs?)\s+mvp\b", re.IGNORECASE), "FINALS_MVP"),
    (re.compile(r"\b(?:regular\s+season\s+mvp|split\s+mvp|player\s+of\s+the\s+split|^mvp$)\b", re.IGNORECASE), "SPLIT_MVP"),
    (re.compile(r"\b(?:1st\s+all-pro|all-pro\s+1st)\b", re.IGNORECASE), "ALL_PRO_1ST"),
    (re.compile(r"\b(?:2nd\s+all-pro|all-pro\s+2nd)\b", re.IGNORECASE), "ALL_PRO_2ND"),
    (re.compile(r"\b(?:3rd\s+all-pro|all-pro\s+3rd)\b", re.IGNORECASE), "ALL_PRO_3RD"),
    (re.compile(r"\b(?:rookie\s+of\s+the\s+split|outstanding\s+rookie)\b", re.IGNORECASE), "ROOKIE_OF_SPLIT"),
]

_PLAYOFF_PATTERNS: list[re.Pattern] = [
    re.compile(r"\bplayoffs?\b", re.IGNORECASE),
    re.compile(r"\bchampionship\b", re.IGNORECASE),
    re.compile(r"\bseason\s+finals\b", re.IGNORECASE),
]


def parse_award_code(description: str | None) -> str | None:
    if not description:
        return None
    cleaned = description.strip()
    for pattern, code in _AWARD_PATTERNS:
        if pattern.search(cleaned):
            return code
    return None


def is_playoff_event(event_name: str | None) -> bool:
    if not event_name:
        return False
    return any(p.search(event_name) for p in _PLAYOFF_PATTERNS)


def match_tournament_to_season(
    event_or_page: str | None,
    seasons_lookup: dict[tuple[str, int, str], int],
) -> int | None:
    if not event_or_page:
        return None
    normalized = event_or_page.replace("/", " ").strip()

    for (league, year, split), season_id in seasons_lookup.items():
        if league.lower() in normalized.lower() and str(year) in normalized:
            # Checa correspondência do split
            split_cleaned = split.replace("Season", "").strip().lower()
            if split_cleaned in normalized.lower():
                return season_id
    return None
```

- [ ] **Step 4: Rodar testes para verificar sucesso**

```bash
cd backend
rtk python -m pytest tests/performance/infrastructure/etl/leaguepedia/test_awards_parser.py -v
```

Expected: todos os testes PASS.

- [ ] **Step 5: Commit**

```bash
rtk git add backend/src/performance/infrastructure/etl/leaguepedia/awards_parser.py backend/tests/performance/infrastructure/etl/leaguepedia/test_awards_parser.py
rtk git commit -m "feat(performance): parser puro para premios e eventos de playoff do Leaguepedia"
```

---

## Task 4: Loader `awards_loader.py`

**Files:**
- Create: `backend/src/performance/infrastructure/etl/leaguepedia/awards_loader.py`
- Create: `backend/tests/performance/infrastructure/etl/leaguepedia/test_awards_loader.py`

- [ ] **Step 1: Escrever testes unitários para o loader**

Crie `backend/tests/performance/infrastructure/etl/leaguepedia/test_awards_loader.py`:

```python
from __future__ import annotations

import pytest
from sqlalchemy import select

from src.performance.infrastructure.etl.leaguepedia.awards_loader import (
    LeaguepediaAwardsLoader,
)
from src.roster.domain.entities import Award, Player, PlayerAward, Region, Season, Team, TeamSeason, League

pytestmark = pytest.mark.db


def test_loader_records_award_and_is_idempotent(db_session):
    region = Region(name="Korea", code="KR")
    db_session.add(region)
    league = League(region=region, name="LCK")
    db_session.add(league)
    season = Season(league=league, year=2024, split_name="Spring", patch_start="14.1", patch_end="14.8", start_date="2024-01-01")
    db_session.add(season)
    player = Player(handle="Chovy")
    db_session.add(player)
    db_session.flush()

    loader = LeaguepediaAwardsLoader(db_session)
    inserted_1 = loader.record_player_award(player.id, season.id, "SPLIT_MVP")
    db_session.flush()
    assert inserted_1 is True

    # Idempotência: re-executar com a mesma tupla não duplica nem quebra
    inserted_2 = loader.record_player_award(player.id, season.id, "SPLIT_MVP")
    db_session.flush()
    assert inserted_2 is False

    awards = db_session.scalars(select(PlayerAward).where(PlayerAward.player_id == player.id)).all()
    assert len(awards) == 1
    assert awards[0].award.code == "SPLIT_MVP"


def test_loader_updates_team_standing(db_session):
    region = Region(name="Korea", code="KR")
    db_session.add(region)
    league = League(region=region, name="LCK")
    db_session.add(league)
    season = Season(league=league, year=2024, split_name="Spring", patch_start="14.1", patch_end="14.8", start_date="2024-01-01")
    team = Team(name="Gen.G", short_code="GEN", region=region)
    db_session.add_all([season, team])
    db_session.flush()

    team_season = TeamSeason(team_id=team.id, season_id=season.id, final_standing=None)
    db_session.add(team_season)
    db_session.flush()

    loader = LeaguepediaAwardsLoader(db_session)
    updated = loader.update_team_standing(team.id, season.id, place_number=1)
    db_session.flush()
    assert updated is True

    db_session.refresh(team_season)
    assert team_season.final_standing == 1
```

- [ ] **Step 2: Rodar teste para verificar falha**

```bash
cd backend
rtk python -m pytest tests/performance/infrastructure/etl/leaguepedia/test_awards_loader.py -v
```

Expected: FAIL com `ModuleNotFoundError`.

- [ ] **Step 3: Implementar `awards_loader.py`**

Crie `backend/src/performance/infrastructure/etl/leaguepedia/awards_loader.py`:

```python
"""Loader do banco de dados para prêmios e colocações finais de temporada."""
from __future__ import annotations

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from src.roster.domain.entities import Award, PlayerAward, TeamSeason


class LeaguepediaAwardsLoader:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._awards_cache: dict[str, int] = {}

    def _get_award_id(self, code: str) -> int | None:
        if not self._awards_cache:
            rows = self._session.execute(select(Award.code, Award.id)).all()
            self._awards_cache = {code: aid for code, aid in rows}
        return self._awards_cache.get(code)

    def record_player_award(
        self, player_id: int, season_id: int, award_code: str
    ) -> bool:
        award_id = self._get_award_id(award_code)
        if not award_id:
            return False

        stmt = (
            insert(PlayerAward)
            .values(player_id=player_id, season_id=season_id, award_id=award_id)
            .on_conflict_do_nothing(
                index_elements=["player_id", "season_id", "award_id"]
            )
        )
        res = self._session.execute(stmt)
        return res.rowcount > 0

    def update_team_standing(
        self, team_id: int, season_id: int, place_number: int
    ) -> bool:
        stmt = (
            update(TeamSeason)
            .where(
                TeamSeason.team_id == team_id,
                TeamSeason.season_id == season_id,
            )
            .values(final_standing=place_number)
        )
        res = self._session.execute(stmt)
        return res.rowcount > 0
```

- [ ] **Step 4: Rodar teste para verificar sucesso**

```bash
cd backend
rtk python -m pytest tests/performance/infrastructure/etl/leaguepedia/test_awards_loader.py -v
```

Expected: 2 PASS.

- [ ] **Step 5: Commit**

```bash
rtk git add backend/src/performance/infrastructure/etl/leaguepedia/awards_loader.py backend/tests/performance/infrastructure/etl/leaguepedia/test_awards_loader.py
rtk git commit -m "feat(performance): loader para upsert de player_awards e update de team_seasons final_standing"
```

---

## Task 5: Serviço `awards_service.py`

**Files:**
- Create: `backend/src/performance/infrastructure/etl/leaguepedia/awards_service.py`
- Create: `backend/tests/performance/infrastructure/etl/leaguepedia/test_awards_service.py`

- [ ] **Step 1: Escrever testes unitários com MockTransport**

Crie `backend/tests/performance/infrastructure/etl/leaguepedia/test_awards_service.py`:

```python
from __future__ import annotations

from dataclasses import dataclass
from unittest.mock import MagicMock
import pytest

from src.performance.infrastructure.etl.leaguepedia.awards_service import (
    AwardsSyncReport,
    LeaguepediaAwardsService,
)


class _FakeCargoClient:
    def __init__(self, achievements_data: list[dict], results_data: list[dict]) -> None:
        self._achievements = achievements_data
        self._results = results_data

    def query(self, tables: str, fields: str, *, where: str | None = None, order_by: str | None = None) -> list[dict]:
        if tables == "IndividualAchievements":
            return self._achievements
        if tables == "TournamentResults":
            return self._results
        return []


def test_service_syncs_awards_and_standings():
    achievements = [
        {"Player": "Faker", "OverviewPage": "LCK 2024 Spring Season", "Description": "All-Pro 1st Team"},
        {"Player": "Unknown", "OverviewPage": "LCK 2024 Spring Season", "Description": "Split MVP"},
    ]
    results = [
        {"Event": "LCK 2024 Spring Playoffs", "Team": "T1", "Place_Number": "2"},
        {"Event": "LCK 2024 Spring Season", "Team": "T1", "Place_Number": "1"},  # Não é playoff, ignorado
    ]
    client = _FakeCargoClient(achievements, results)
    redirect_map = {"faker": "Faker"}
    overrides = {}
    
    loader = MagicMock()
    loader.record_player_award.return_value = True
    loader.update_team_standing.return_value = True

    seasons_lookup = {("LCK", 2024, "Spring"): 1}
    players_by_page = {"Faker": 42}
    teams_by_name = {"T1": 10}

    service = LeaguepediaAwardsService(
        client=client,
        loader=loader,
        redirect_map=redirect_map,
        overrides=overrides,
    )

    report = service.sync(
        seasons_lookup=seasons_lookup,
        players_by_page=players_by_page,
        teams_by_name=teams_by_name,
    )

    assert report.awards_inserted == 1
    assert report.standings_updated == 1
    assert len(report.unmatched_players) == 1
    assert report.unmatched_players[0][0] == "Unknown"
```

- [ ] **Step 2: Rodar teste para verificar falha**

```bash
cd backend
rtk python -m pytest tests/performance/infrastructure/etl/leaguepedia/test_awards_service.py -v
```

Expected: FAIL com `ModuleNotFoundError`.

- [ ] **Step 3: Implementar `awards_service.py`**

Crie `backend/src/performance/infrastructure/etl/leaguepedia/awards_service.py`:

```python
"""Serviço orquestrador para extração de prêmios e colocações do Leaguepedia."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from src.performance.infrastructure.etl.leaguepedia.awards_parser import (
    is_playoff_event,
    match_tournament_to_season,
    parse_award_code,
)


class _CargoClient(Protocol):
    def query(
        self, tables: str, fields: str, *, where: str | None = None, order_by: str | None = None
    ) -> list[dict]: ...


class _AwardsLoader(Protocol):
    def record_player_award(self, player_id: int, season_id: int, award_code: str) -> bool: ...
    def update_team_standing(self, team_id: int, season_id: int, place_number: int) -> bool: ...


@dataclass(frozen=True)
class AwardsSyncReport:
    awards_inserted: int
    standings_updated: int
    unmatched_players: list[tuple[str, str]]
    unmatched_teams: list[tuple[str, str]]


class LeaguepediaAwardsService:
    def __init__(
        self,
        client: _CargoClient,
        loader: _AwardsLoader,
        redirect_map: dict[str, str],
        overrides: dict[str, str],
    ) -> None:
        self._client = client
        self._loader = loader
        self._redirect_map = redirect_map
        self._overrides = overrides

    def _resolve_player_id(self, player_name: str, players_by_page: dict[str, int]) -> int | None:
        key = player_name.strip().lower()
        canonical_page = self._overrides.get(key) or self._redirect_map.get(key) or player_name.strip()
        return players_by_page.get(canonical_page) or players_by_page.get(player_name.strip())

    def sync(
        self,
        seasons_lookup: dict[tuple[str, int, str], int],
        players_by_page: dict[str, int],
        teams_by_name: dict[str, int],
    ) -> AwardsSyncReport:
        awards_inserted = 0
        standings_updated = 0
        unmatched_players: list[tuple[str, str]] = []
        unmatched_teams: list[tuple[str, str]] = []

        # 1. Buscar Prêmios Individuais
        achievements = self._client.query(
            "IndividualAchievements",
            "IndividualAchievements.Player, IndividualAchievements.OverviewPage, IndividualAchievements.Description",
            where="IndividualAchievements.Description LIKE '%MVP%' OR IndividualAchievements.Description LIKE '%All-Pro%' OR IndividualAchievements.Description LIKE '%Rookie%'",
        )

        for item in achievements:
            raw_player = item.get("Player") or ""
            raw_desc = item.get("Description") or ""
            raw_event = item.get("OverviewPage") or ""

            award_code = parse_award_code(raw_desc)
            if not award_code:
                continue

            season_id = match_tournament_to_season(raw_event, seasons_lookup)
            if not season_id:
                continue

            player_id = self._resolve_player_id(raw_player, players_by_page)
            if not player_id:
                unmatched_players.append((raw_player, raw_desc))
                continue

            if self._loader.record_player_award(player_id, season_id, award_code):
                awards_inserted += 1

        # 2. Buscar Colocações de Playoff
        results = self._client.query(
            "TournamentResults",
            "TournamentResults.Event, TournamentResults.Team, TournamentResults.Place_Number",
            where="TournamentResults.Place_Number IS NOT NULL",
        )

        for res in results:
            event = res.get("Event") or ""
            if not is_playoff_event(event):
                continue

            season_id = match_tournament_to_season(event, seasons_lookup)
            if not season_id:
                continue

            raw_team = res.get("Team") or ""
            team_id = teams_by_name.get(raw_team.strip())
            if not team_id:
                unmatched_teams.append((raw_team, event))
                continue

            try:
                place = int(res.get("Place_Number"))
            except (ValueError, TypeError):
                continue

            if self._loader.update_team_standing(team_id, season_id, place):
                standings_updated += 1

        return AwardsSyncReport(
            awards_inserted=awards_inserted,
            standings_updated=standings_updated,
            unmatched_players=unmatched_players,
            unmatched_teams=unmatched_teams,
        )
```

- [ ] **Step 4: Rodar teste para verificar sucesso**

```bash
cd backend
rtk python -m pytest tests/performance/infrastructure/etl/leaguepedia/test_awards_service.py -v
```

Expected: 1 PASS.

- [ ] **Step 5: Commit**

```bash
rtk git add backend/src/performance/infrastructure/etl/leaguepedia/awards_service.py backend/tests/performance/infrastructure/etl/leaguepedia/test_awards_service.py
rtk git commit -m "feat(performance): servico de orquestracao de premios individuais e standings de playoff"
```

---

## Task 6: CLI `scripts.etl_leaguepedia_awards` + Testes de Integração

**Files:**
- Create: `backend/scripts/etl_leaguepedia_awards/__init__.py`
- Create: `backend/scripts/etl_leaguepedia_awards/__main__.py`
- Create: `backend/tests/scripts/test_etl_leaguepedia_awards_argparse.py`
- Create: `backend/tests/scripts/test_etl_leaguepedia_awards.py`

- [ ] **Step 1: Escrever teste de argparse da CLI**

Crie `backend/tests/scripts/test_etl_leaguepedia_awards_argparse.py`:

```python
from __future__ import annotations

import pytest
from scripts.etl_leaguepedia_awards.__main__ import _parse_args


def test_argparse_requires_filters():
    with pytest.raises(SystemExit):
        _parse_args([])


def test_argparse_accepts_all():
    args = _parse_args(["--all"])
    assert args.all is True


def test_argparse_accepts_season_id():
    args = _parse_args(["--season-id", "12"])
    assert args.season_id == 12
```

- [ ] **Step 2: Implementar entrypoint da CLI**

Crie `backend/scripts/etl_leaguepedia_awards/__init__.py` (vazio) e `backend/scripts/etl_leaguepedia_awards/__main__.py`:

```python
"""CLI para ingestão de prêmios e standings via Leaguepedia Cargo API."""
from __future__ import annotations

import argparse
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.performance.infrastructure.etl.leaguepedia.awards_loader import (
    LeaguepediaAwardsLoader,
)
from src.performance.infrastructure.etl.leaguepedia.awards_service import (
    AwardsSyncReport,
    LeaguepediaAwardsService,
)
from src.performance.infrastructure.etl.leaguepedia.cargo_client import CargoClient
from src.performance.infrastructure.etl.leaguepedia.overrides import load_overrides
from src.performance.infrastructure.etl.leaguepedia.redirects import fetch_redirect_map
from src.roster.domain.entities import Player, Season, Team
from src.shared_kernel.database import SessionLocal


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="scripts.etl_leaguepedia_awards")
    parser.add_argument("--all", action="store_true", help="Processar todas as temporadas")
    parser.add_argument("--season-id", type=int, help="ID da season")
    parser.add_argument("--league", type=str, help="Código ou nome da liga")
    parser.add_argument("--year", type=int, help="Ano da temporada")
    args = parser.parse_args(argv)
    if not args.all and not args.season_id and not (args.league and args.year):
        parser.error("Informe --all, --season-id ou --league + --year")
    return args


def _load_lookups(session: Session, args: argparse.Namespace) -> tuple[dict, dict, dict]:
    stmt = select(Season)
    if args.season_id:
        stmt = stmt.where(Season.id == args.season_id)
    seasons = session.scalars(stmt).all()

    seasons_lookup: dict[tuple[str, int, str], int] = {
        (s.league.name, s.year, s.split_name): s.id for s in seasons
    }

    players = session.scalars(select(Player)).all()
    players_by_page = {p.handle: p.id for p in players}

    teams = session.scalars(select(Team)).all()
    teams_by_name = {t.name: t.id for t in teams}
    teams_by_name.update({t.short_code: t.id for t in teams})

    return seasons_lookup, players_by_page, teams_by_name


def _print_report(report: AwardsSyncReport) -> None:
    print("Leaguepedia Awards & Standings ETL")
    print(f"  Prêmios inseridos: {report.awards_inserted}")
    print(f"  Standings de times atualizados: {report.standings_updated}")
    if report.unmatched_players:
        print(f"  Jogadores não casados ({len(report.unmatched_players)}):")
        for p, d in report.unmatched_players[:5]:
            print(f"    {p}: {d}")
    if report.unmatched_teams:
        print(f"  Times não casados ({len(report.unmatched_teams)}):")
        for t, e in report.unmatched_teams[:5]:
            print(f"    {t} em {e}")


def main(argv: list[str] | None = None) -> None:
    args = _parse_args(argv)
    session = SessionLocal()
    try:
        seasons_lookup, players_by_page, teams_by_name = _load_lookups(session, args)
        if not seasons_lookup:
            raise SystemExit("Nenhuma temporada encontrada para os filtros fornecidos.")

        client = CargoClient()
        try:
            redirect_map = fetch_redirect_map(client)
            overrides = load_overrides()
            loader = LeaguepediaAwardsLoader(session)
            service = LeaguepediaAwardsService(
                client=client,
                loader=loader,
                redirect_map=redirect_map,
                overrides=overrides,
            )
            report = service.sync(seasons_lookup, players_by_page, teams_by_name)
        finally:
            client.close()

        session.commit()
    finally:
        session.close()

    _print_report(report)


if __name__ == "__main__":
    main()
```

- [ ] **Step 3: Escrever teste de integração com banco de dados**

Crie `backend/tests/scripts/test_etl_leaguepedia_awards.py`:

```python
from __future__ import annotations

import pytest
from sqlalchemy import select

import scripts.etl_leaguepedia_awards.__main__ as cli
from src.roster.domain.entities import League, Player, PlayerAward, Region, Season, Team, TeamSeason
from src.shared_kernel.database import SessionLocal

pytestmark = pytest.mark.db


class _MockCargoClient:
    def __init__(self, *args, **kwargs) -> None:
        pass

    def close(self) -> None:
        pass

    def query(self, tables: str, fields: str, *, where: str | None = None, order_by: str | None = None) -> list[dict]:
        if tables == "PlayerRedirects":
            return [{"AllName": "Faker", "OverviewPage": "Faker"}]
        if tables == "IndividualAchievements":
            return [{"Player": "Faker", "OverviewPage": "LCK 2024 Spring Season", "Description": "All-Pro 1st Team"}]
        if tables == "TournamentResults":
            return [{"Event": "LCK 2024 Spring Playoffs", "Team": "T1", "Place_Number": "1"}]
        return []


def test_main_cli_syncs_awards_and_standings(monkeypatch, capsys):
    session = SessionLocal()
    try:
        region = Region(name="Korea", code="KR")
        session.add(region)
        league = League(region=region, name="LCK")
        session.add(league)
        season = Season(league=league, year=2024, split_name="Spring", patch_start="14.1", patch_end="14.8", start_date="2024-01-01")
        session.add(season)
        player = Player(handle="Faker")
        session.add(player)
        team = Team(name="T1", short_code="T1", region=region)
        session.add(team)
        session.flush()

        team_season = TeamSeason(team_id=team.id, season_id=season.id, final_standing=None)
        session.add(team_season)
        session.commit()
        sid = season.id
        tsid = team_season.id
    finally:
        session.close()

    monkeypatch.setattr(cli, "CargoClient", _MockCargoClient)
    cli.main(["--all"])

    out = capsys.readouterr().out
    assert "Prêmios inseridos: 1" in out
    assert "Standings de times atualizados: 1" in out

    check_session = SessionLocal()
    try:
        awards = check_session.scalars(select(PlayerAward).where(PlayerAward.season_id == sid)).all()
        assert len(awards) == 1
        assert awards[0].award.code == "ALL_PRO_1ST"

        ts = check_session.get(TeamSeason, tsid)
        assert ts.final_standing == 1
    finally:
        check_session.close()
```

- [ ] **Step 4: Rodar testes da CLI**

```bash
cd backend
rtk python -m pytest tests/scripts/test_etl_leaguepedia_awards_argparse.py tests/scripts/test_etl_leaguepedia_awards.py -v
```

Expected: todos os testes PASS.

- [ ] **Step 5: Commit**

```bash
rtk git add backend/scripts/etl_leaguepedia_awards/ backend/tests/scripts/test_etl_leaguepedia_awards*.py
rtk git commit -m "feat(scripts): CLI etl_leaguepedia_awards para ingestao de premios e standings"
```

---

## Task 7: Atualização de Documentação e Débitos Técnicos

**Files:**
- Modify: `docs/TECH_DEBT.md`
- Modify: `docs/BACKLOG.md`
- Modify: `CLAUDE.md`
- Modify: `README.md`

- [ ] **Step 1: Atualizar `docs/TECH_DEBT.md`**

Mover **TD-25** e **TD-6** para `## Resolvidos`:
- **TD-25**: `team_seasons.final_standing` preenchido a partir de `TournamentResults` do Leaguepedia via `scripts.etl_leaguepedia_awards`.
- **TD-6**: `get_session()` em `deps.py` adiciona `session.rollback()` no bloco `except:`.
- Atualizar a lista de fila e a data da última atualização.

- [ ] **Step 2: Atualizar `docs/BACKLOG.md`**

Marcar **E3b** como concluído (`✅`) na tabela de histórico e na fila atual.

- [ ] **Step 3: Atualizar `CLAUDE.md` e `README.md`**

Adicionar comando da CLI `python -m scripts.etl_leaguepedia_awards` e notas sobre prêmios/standings.

- [ ] **Step 4: Rodar suíte completa de testes e linter**

```bash
cd backend
rtk python -m pytest -q
rtk python -m ruff check .
rtk python -m alembic check
```

Expected: 100% testes verdes, linter limpo, sem migrações pendentes.

- [ ] **Step 5: Commit**

```bash
rtk git add docs/TECH_DEBT.md docs/BACKLOG.md CLAUDE.md README.md
rtk git commit -m "docs: resolucao de debitos tecnicos TD-25 e TD-6 com conclusao do E3b"
```
