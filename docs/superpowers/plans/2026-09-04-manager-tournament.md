# Modo Manager: Torneio Mundial dos Campeões (M3) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implementar a competição do Modo Manager onde o elenco draftado disputa o Mundial dos Campeões contra 7 equipes reais de elite, com Fase de Grupos (MD1) e Playoffs eliminatórios (Quartas e Semis MD3, Grande Final MD5), com persistência de estado e interface completa no estilo LoL Esports.

**Architecture:** O bounded context `manager` é estendido com a entidade `ManagerRunTournament` e um serviço de domínio puro para chaveamento e classificação (`src/manager/domain/tournament.py`). Um adapter conecta o elenco das 5 cartas do usuário ao `MatchSimulator` existente (respeitando overalls congelados e entrosamento). A API FastAPI expõe o ciclo de vida em `/runs/{id}/tournament` e o frontend Next.js 15 exibe tabelas de grupos, árvore de playoffs e modal interativo da partida.

**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy 2.0, PostgreSQL, Alembic, NumPy, Next.js 15 (React 19), TypeScript, Tailwind CSS, pytest.

---

## File Structure

| Arquivo | Responsabilidade |
|---|---|
| `backend/src/manager/domain/entities.py` | Modelo `ManagerRunTournament` com relação 1:1 com `ManagerRun` |
| `backend/alembic/versions/0008_manager_tournament.py` | Migration criando tabela `manager_run_tournaments` |
| `backend/src/manager/domain/tournament.py` | Domínio puro: estrutura de 8 times, grupos A e B, classificação e chaveamento de playoffs |
| `backend/src/manager/application/tournament_simulator.py` | Adapter de força/química do time do Manager e simulação via `MatchSimulator` |
| `backend/src/manager/application/tournament_service.py` | Orquestração do ciclo de vida: `start_tournament`, `play_next_round`, `get_tournament` |
| `backend/src/manager/infrastructure/sqlalchemy/tournament_repo.py` | Repositório SQLAlchemy para persistência do torneio |
| `backend/interfaces/api/routers/manager.py` | Endpoints `POST /runs/{id}/tournament/start`, `POST /runs/{id}/tournament/play-round`, `GET /runs/{id}/tournament` |
| `backend/tests/manager/domain/test_tournament.py` | Testes unitários do chaveamento, grupos e classificação |
| `backend/tests/manager/application/test_tournament_service.py` | Testes do serviço de torneio e avanço de rodadas |
| `backend/tests/interfaces/test_manager_tournament_api.py` | Testes de integração dos endpoints da API |
| `frontend/lib/types.ts` | Tipos TypeScript do torneio, grupos, partidas e playoffs |
| `frontend/lib/api.ts` | Métodos da API para start, play-round e getTournament |
| `frontend/components/manager/tournament/GroupStageView.tsx` | Tabela dos Grupos A e B e lista de confrontos da rodada |
| `frontend/components/manager/tournament/TournamentBracketView.tsx` | Chave visual de Playoffs (Quartas, Semis, Final) |
| `frontend/components/manager/tournament/MatchResultModal.tsx` | Modal com banner de vitória/derrota, placar e narrative log |
| `frontend/components/manager/tournament/TournamentDashboard.tsx` | Dashboard principal orquestrando grupos, playoffs e ações |
| `frontend/components/manager/RosterLockedView.tsx` | Botão primário para iniciar o campeonato mundial |
| `frontend/app/manager/page.tsx` | Integração do ciclo de vida do torneio na tela principal |

---

### Task 1: Migration 0008 e Modelo `ManagerRunTournament`

**Files:**
- Modify: `backend/src/manager/domain/entities.py`
- Create: `backend/alembic/versions/0008_manager_tournament.py`
- Modify: `backend/tests/conftest.py`
- Modify: `backend/tests/test_migrations.py`
- Test: `backend/tests/test_migrations.py`

- [x] **Step 1: Escrever teste para a nova tabela de migração**

Em `backend/tests/test_migrations.py`:
Adicionar `"manager_run_tournaments"` ao conjunto `EXPECTED_TABLES`.

- [x] **Step 2: Rodar o teste para verificar falha**

Run: `rtk python -m pytest tests/test_migrations.py`
Expected: FAIL indicando que `manager_run_tournaments` não existe nas tabelas esperadas.

- [x] **Step 3: Atualizar `backend/src/manager/domain/entities.py`**

Adicionar a entidade `ManagerRunTournament` e a relação em `ManagerRun`:

```python
class ManagerRun(Base):
    # ... campos existentes ...
    tournament: Mapped[ManagerRunTournament | None] = relationship(
        "ManagerRunTournament",
        back_populates="run",
        uselist=False,
        cascade="all, delete-orphan",
    )

class ManagerRunTournament(Base):
    __tablename__ = "manager_run_tournaments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("manager_runs.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    current_phase: Mapped[str] = mapped_column(String(32), nullable=False, default="GROUPS")
    current_round: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=1)
    state_data: Mapped[dict] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    run: Mapped[ManagerRun] = relationship("ManagerRun", back_populates="tournament")
```

- [x] **Step 4: Criar migration `0008_manager_tournament.py`**

Criar `backend/alembic/versions/0008_manager_tournament.py`:
```python
"""Cria tabela manager_run_tournaments vinculada a manager_runs

Revision ID: 0008_manager_tournament
Revises: 0007_manager_run
Create Date: 2026-09-04
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0008_manager_tournament"
down_revision = "0007_manager_run"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table(
        "manager_run_tournaments",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("run_id", sa.Integer(), nullable=False),
        sa.Column("current_phase", sa.String(length=32), nullable=False),
        sa.Column("current_round", sa.SmallInteger(), nullable=False, server_default="1"),
        sa.Column("state_data", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["run_id"], ["manager_runs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("run_id"),
    )

def downgrade() -> None:
    op.drop_table("manager_run_tournaments")
```

- [x] **Step 5: Atualizar `backend/tests/conftest.py`**

Adicionar `"manager_run_tournaments"` a `_ALL_TABLES` (após `manager_runs`).

- [x] **Step 6: Executar migração e rodar testes**

Run:
```bash
rtk alembic upgrade head
rtk python -m pytest tests/test_migrations.py
```
Expected: PASS

- [x] **Step 7: Commit**

```bash
rtk git add backend/src/manager/domain/entities.py backend/alembic/versions/0008_manager_tournament.py backend/tests/conftest.py backend/tests/test_migrations.py
rtk git commit -m "feat(manager): modelo e migration 0008 para manager_run_tournaments"
```

---

### Task 2: Domínio Puro do Torneio — Grupos, Standings e Chaveamento

**Files:**
- Create: `backend/src/manager/domain/tournament.py`
- Test: `backend/tests/manager/domain/test_tournament.py`

- [x] **Step 1: Escrever testes unitários em `tests/manager/domain/test_tournament.py`**

Testar:
- `create_tournament_state`: gera 2 grupos de 4 times (Seu Time no Grupo A + 7 adversários), 3 rodadas com 2 jogos por rodada em cada grupo.
- `update_standings`: computa vitórias, derrotas, saldo de jogos e aplica critérios de desempate determinísticos (vitórias $\rightarrow$ head-to-head $\rightarrow$ saldo).
- `build_playoff_bracket`: gera Quartas de Final cruzadas (1ºA x 4ºB, 2ºA x 3ºB, 1ºB x 4ºA, 2ºB x 3ºA) no formato BO3.
- `advance_playoff_bracket`: avança vencedores para Semifinais (BO3) e Grande Final (BO5).

- [x] **Step 2: Rodar o teste para verificar falha**

Run: `rtk python -m pytest tests/manager/domain/test_tournament.py`
Expected: FAIL com `ModuleNotFoundError: No module named 'src.manager.domain.tournament'`

- [x] **Step 3: Implementar `src/manager/domain/tournament.py`**

Implementar classes puras (sem SQLAlchemy nem FastAPI):
- `TournamentTeam(id: int, name: str, is_user: bool, overall: float, chemistry: float, team_season_id: int | None)`
- `TournamentMatch(id: str, phase: str, round_num: int, group_name: str | None, team_a_id: int, team_b_id: int, match_format: str, played: bool, winner_id: int | None, score_a: int, score_b: int, narrative_log: list | None)`
- `GroupStanding(team_id: int, wins: int, losses: int, games_won: int, games_lost: int, rank: int)`
- `PlayoffSeries(slot: str, round_num: int, fmt: str, team_a_id: int | None, team_b_id: int | None, winner_id: int | None, score_a: int, score_b: int, played: bool)`
- Funções: `create_initial_tournament_state`, `calculate_group_standings`, `create_playoff_bracket`, `advance_playoffs`.

- [x] **Step 4: Rodar os testes de domínio**

Run: `rtk python -m pytest tests/manager/domain/test_tournament.py`
Expected: PASS

- [x] **Step 5: Commit**

```bash
rtk git add backend/src/manager/domain/tournament.py backend/tests/manager/domain/test_tournament.py
rtk git commit -m "feat(manager): regras de domínio puro do torneio (grupos, standings e playoffs)"
```

---

### Task 3: Application — Adapters de Simulação de Partida para o Manager

**Files:**
- Create: `backend/src/manager/application/tournament_simulator.py`
- Test: `backend/tests/manager/application/test_tournament_simulator.py`

- [x] **Step 1: Escrever testes unitários em `tests/manager/application/test_tournament_simulator.py`**

Testar:
- `ManagerTeamStrengthAdapter`: retorna os 5 overalls de role das cartas do jogador para `team_id == 0`, e delega para o repository para `team_id > 0`.
- `ManagerChemistryAdapter`: calcula entrosamento real das 5 cartas para `team_id == 0`, e delega para `ChemistryRosterSource` para `team_id > 0`.
- Simulação de partida (BO1, BO3, BO5) entre Time do Usuário e Time Real gerando `SimulatedMatch` com vencedor e log narrativo.

- [x] **Step 2: Rodar o teste para verificar falha**

Run: `rtk python -m pytest tests/manager/application/test_tournament_simulator.py`
Expected: FAIL

- [x] **Step 3: Implementar `backend/src/manager/application/tournament_simulator.py`**

Conectar com `src.simulation.application.match_simulator.MatchSimulator`:
- Unificar o resolvedor de força e entrosamento.
- Produzir série simulada determinística sem necessidade de seed manual.

- [x] **Step 4: Rodar os testes**

Run: `rtk python -m pytest tests/manager/application/test_tournament_simulator.py`
Expected: PASS

- [x] **Step 5: Commit**

```bash
rtk git add backend/src/manager/application/tournament_simulator.py backend/tests/manager/application/test_tournament_simulator.py
rtk git commit -m "feat(manager): adapters de força e entrosamento para simulação do time do manager"
```

---

### Task 4: Application & Repo — `TournamentService` e `TournamentRepo`

**Files:**
- Create: `backend/src/manager/infrastructure/sqlalchemy/tournament_repo.py`
- Create: `backend/src/manager/application/tournament_service.py`
- Test: `backend/tests/manager/application/test_tournament_service.py`

- [x] **Step 1: Escrever testes do `TournamentService`**

Testar:
- `start_tournament(run_id)`:
  - Valida se `run.status == "ROSTER_LOCKED"` (levanta erro se não for).
  - Sorteia 7 times reais com titulares.
  - Cria registro em `manager_run_tournaments` e atualiza `manager_runs.status = "TOURNAMENT_GROUPS"`.
- `play_next_round(run_id)`:
  - Executa a rodada 1 de grupos: retorna estado com rodada 1 jogada e dados da partida do usuário.
  - Executa rodadas 2 e 3: ao término da rodada 3, gera a chave de Quartas de Final e status muda para `TOURNAMENT_PLAYOFFS`.
  - Executa Quartas de Final (MD3) $\rightarrow$ Semifinais (MD3) $\rightarrow$ Grande Final (MD5) $\rightarrow$ status muda para `COMPLETED`.
- `get_tournament(run_id)`:
  - Retorna o estado atualizado.

- [x] **Step 2: Rodar o teste para verificar falha**

Run: `rtk python -m pytest tests/manager/application/test_tournament_service.py`
Expected: FAIL

- [x] **Step 3: Implementar `TournamentRepo` e `TournamentService`**

Implementar o serviço consumindo o repositório, os adapters e o motor de simulação.

- [x] **Step 4: Rodar os testes**

Run: `rtk python -m pytest tests/manager/application/test_tournament_service.py`
Expected: PASS

- [x] **Step 5: Commit**

```bash
rtk git add backend/src/manager/infrastructure/sqlalchemy/tournament_repo.py backend/src/manager/application/tournament_service.py backend/tests/manager/application/test_tournament_service.py
rtk git commit -m "feat(manager): TournamentService orquestrando fases de grupos e playoffs"
```

---

### Task 5: Backend API — Routers do Torneio da Run

**Files:**
- Modify: `backend/interfaces/api/routers/manager.py`
- Test: `backend/tests/interfaces/test_manager_tournament_api.py`

- [x] **Step 1: Escrever testes de API em `test_manager_tournament_api.py`**

Testar:
- `POST /runs/{run_id}/tournament/start`: retorna 200 com grupos e 8 times.
- `POST /runs/{run_id}/tournament/play-round`: retorna 200 com estado da rodada e `last_user_match`.
- `GET /runs/{run_id}/tournament`: retorna 200 com estado completo.
- Erros: 404 se run não existe, 409 se tentar iniciar torneio em run com draft incompleto.

- [x] **Step 2: Rodar o teste para verificar falha**

Run: `rtk python -m pytest tests/interfaces/test_manager_tournament_api.py`
Expected: FAIL com 404/405 nos novos endpoints.

- [x] **Step 3: Implementar endpoints em `interfaces/api/routers/manager.py`**

Adicionar schemas `TournamentOut`, `RoundPlayOut` e endpoints:
- `@router.post("/{run_id}/tournament/start", response_model=TournamentOut)`
- `@router.post("/{run_id}/tournament/play-round", response_model=RoundPlayOut)`
- `@router.get("/{run_id}/tournament", response_model=TournamentOut)`

- [x] **Step 4: Rodar suíte completa de testes do backend**

Run: `rtk python -m pytest tests/`
Expected: PASS (todos os testes passando).

- [x] **Step 5: Commit**

```bash
rtk git add backend/interfaces/api/routers/manager.py backend/tests/interfaces/test_manager_tournament_api.py
rtk git commit -m "feat(api): endpoints de início, rodada e consulta do torneio do manager"
```

---

### Task 6: Frontend — Tipagem TypeScript e Métodos de API

**Files:**
- Modify: `frontend/lib/types.ts`
- Modify: `frontend/lib/api.ts`

- [x] **Step 1: Atualizar `frontend/lib/types.ts`**

Adicionar interfaces:
- `TournamentTeam`
- `GroupStandingRow`
- `GroupMatch`
- `PlayoffSeries`
- `TournamentState`
- `RoundPlayResult`

- [x] **Step 2: Atualizar `frontend/lib/api.ts`**

Adicionar métodos:
- `api.startTournament(runId: number): Promise<TournamentState>`
- `api.playTournamentRound(runId: number): Promise<RoundPlayResult>`
- `api.getTournament(runId: number): Promise<TournamentState>`

- [x] **Step 3: Validar TypeScript**

Run: `rtk proxy npx tsc --noEmit`
Expected: PASS com 0 erros.

- [x] **Step 4: Commit**

```bash
rtk git add frontend/lib/types.ts frontend/lib/api.ts
rtk git commit -m "feat(frontend): tipos e métodos de cliente HTTP para o torneio do manager"
```

---

### Task 7: Frontend — Componentes Visuais de Tabela, Chaveamento e Partida

**Files:**
- Create: `frontend/components/manager/tournament/GroupStageView.tsx`
- Create: `frontend/components/manager/tournament/TournamentBracketView.tsx`
- Create: `frontend/components/manager/tournament/MatchResultModal.tsx`

- [x] **Step 1: Implementar `GroupStageView.tsx`**

- Renderizar Grupos A e B lado a lado com estilo de LoL Esports (dourado, obsidiana, filigrana).
- Destacar o time do usuário com badge dourado `VOCÊ` e borda luminosa.
- Exibir cards de confrontos da rodada (com status "Finalizado" ou "Próximo Jogo").

- [x] **Step 2: Implementar `TournamentBracketView.tsx`**

- Renderizar chaveamento de 3 fases: Quartas de Final (MD3) $\rightarrow$ Semifinais (MD3) $\rightarrow$ Grande Final (MD5).
- Exibir cards dos confrontos com nomes, placares da série e destaque para o time do usuário.
- Ícone de Taça de Campeão na Grande Final.

- [x] **Step 3: Implementar `MatchResultModal.tsx`**

- Modal com banner épico de Vitória ou Derrota.
- Placar da série (1-0 na MD1, 2-1 na MD3, 3-2 na MD5).
- Resumo das 3 fases (`Laning`, `Objetivos`, `Teamfight`) com barra de probabilidade.
- Narrative log com feed de eventos.
- Botão "Continuar Torneio".

- [x] **Step 4: Validar TypeScript**

Run: `rtk proxy npx tsc --noEmit`
Expected: PASS com 0 erros.

- [x] **Step 5: Commit**

```bash
rtk git add frontend/components/manager/tournament/
rtk git commit -m "feat(frontend): componentes visuais de grupos, chaveamento de playoffs e modal de partida"
```

---

### Task 8: Frontend — Integração do Torneio no Modo Manager

**Files:**
- Create: `frontend/components/manager/tournament/TournamentDashboard.tsx`
- Modify: `frontend/components/manager/RosterLockedView.tsx`
- Modify: `frontend/app/manager/page.tsx`

- [x] **Step 1: Implementar `TournamentDashboard.tsx`**

- Header com Título do Mundial, fase atual, rodada e botão de ação primária:
  - `[ Jogar Rodada {n} ]` na Fase de Grupos
  - `[ Disputar Quartas de Final ]` / `[ Disputar Semifinal ]` / `[ Disputar Grande Final ]` nos Playoffs
  - `[ Iniciar Novo Draft ]` ao término
- Renderização condicional entre `GroupStageView` (fase de grupos) e `TournamentBracketView` (playoffs).
- Abertura automática do `MatchResultModal` ao concluir uma rodada.

- [x] **Step 2: Atualizar `RosterLockedView.tsx`**

- Adicionar botão proeminente dourado: `[ Iniciar Mundial dos Campeões 🏆 ]`.
- Ao clicar, invoca `api.startTournament(run.id)` e notifica a tela principal.

- [x] **Step 3: Atualizar `app/manager/page.tsx`**

- Reconhecer os status `TOURNAMENT_GROUPS`, `TOURNAMENT_PLAYOFFS`, `COMPLETED`.
- Carregar automaticamente o estado do torneio com `api.getTournament(run.id)` se a run estiver em fase de torneio.
- Renderizar `TournamentDashboard` quando a run estiver em fase de competição.

- [x] **Step 4: Validar TypeScript e Build**

Run:
```bash
rtk proxy npx tsc --noEmit
rtk npm run build
```
Expected: PASS com 0 erros.

- [x] **Step 5: Commit**

```bash
rtk git add frontend/components/manager/ frontend/app/manager/page.tsx
rtk git commit -m "feat(frontend): integração completa do torneio no ciclo de vida do Modo Manager"
```

---

### Task 9: Validação Geral Integrada e Documentação

**Files:**
- Modify: `docs/TECH_DEBT.md`
- Modify: `README.md`
- Modify: `CLAUDE.md`

- [x] **Step 1: Rodar todas as suítes de teste de backend**

Run: `rtk python -m pytest tests/`
Expected: 100% de aprovação em todos os testes.

- [x] **Step 2: Executar build de produção do frontend**

Run (em `frontend/`): `rtk npm run build`
Expected: Build gerado com sucesso.

- [x] **Step 3: Atualizar documentações**

- Atualizar `docs/TECH_DEBT.md` marcando M3 como concluído.
- Atualizar `README.md` e `CLAUDE.md` com os endpoints do torneio e instruções de uso.

- [x] **Step 4: Commit final**

```bash
rtk git add docs/TECH_DEBT.md README.md CLAUDE.md
rtk git commit -m "docs: conclusão do marco M3 (Torneio Mundial dos Campeões do Modo Manager)"
```
