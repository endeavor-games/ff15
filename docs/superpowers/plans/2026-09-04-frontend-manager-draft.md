# Frontend do FF15: Modo Manager (Draft no Rift por Rodadas) e Hub de Simulação Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Construir a interface de usuário do FF15 em Next.js 15 (React 19 + Tailwind CSS) com um tabuleiro tático do mapa de Summoner's Rift para o Modo Manager, adaptando o backend para a dinâmica de draft por rodadas com 5 cartas e re-roll global, além de fornecer simulação de partida teste e visualizador de ligas.

**Architecture:** O backend (`src/manager`) é adaptado para gerar deterministicamente mãos de 5 cartas por rodada sobre as roles abertas com re-roll global. O frontend em Next.js organiza-se em App Router (`/` / `/manager`, `/simulation`, `/leagues`), consumindo a API FastAPI via um cliente tipado e renderizando o mapa de Summoner's Rift com componentes reativos em Tailwind CSS.

**Tech Stack:** 
- Backend: Python 3.12, FastAPI, SQLAlchemy 2.0, NumPy, pytest
- Frontend: Next.js 15 (App Router), React 19, TypeScript, Tailwind CSS, Heroicons / Lucide-style SVG icons

---

### Task 1: Backend Domain — `DraftMachine.draft_round_hand`

**Files:**
- Modify: `backend/src/manager/domain/draft.py`
- Test: `backend/tests/manager/domain/test_draft.py`

- [ ] **Step 1: Escrever testes unitários para `draft_round_hand`**

Atualizar `backend/tests/manager/domain/test_draft.py` com os testes para a nova função de rodada:

```python
from __future__ import annotations

import pytest
from src.manager.domain.draft import PoolCard, draft_round_hand
from src.shared_kernel.value_objects import Role


def _make_pool_by_role() -> dict[Role, list[PoolCard]]:
    pools: dict[Role, list[PoolCard]] = {}
    card_id = 1
    for role in (Role.TOP, Role.JUNGLE, Role.MID, Role.ADC, Role.SUPPORT):
        # 10 jogadores distintos por role
        pools[role] = [
            PoolCard(player_season_id=card_id + i, player_id=card_id + i, overall=70.0 + i, role=role)
            for i in range(10)
        ]
        card_id += 20
    return pools


def test_draft_round_hand_returns_five_cards_for_open_roles():
    pools = _make_pool_by_role()
    open_roles = [Role.TOP, Role.JUNGLE, Role.MID, Role.ADC, Role.SUPPORT]
    hand = draft_round_hand(
        seed=42,
        round_number=1,
        rerolls_used=0,
        open_roles=open_roles,
        pools_by_role=pools,
        already_picked_player_ids=set(),
    )
    assert len(hand) == 5
    # Todas as cartas sorteadas pertencem a roles abertas
    assert all(c.role in open_roles for c in hand)
    # Não há player_id duplicado na mesma mão
    player_ids = [c.player_id for c in hand]
    assert len(player_ids) == len(set(player_ids))


def test_draft_round_hand_deterministic():
    pools = _make_pool_by_role()
    open_roles = [Role.TOP, Role.MID, Role.ADC]
    h1 = draft_round_hand(99, 2, 0, open_roles, pools, {10})
    h2 = draft_round_hand(99, 2, 0, open_roles, pools, {10})
    assert [c.player_season_id for c in h1] == [c.player_season_id for c in h2]


def test_draft_round_hand_reroll_changes_cards():
    pools = _make_pool_by_role()
    open_roles = [Role.TOP, Role.MID, Role.ADC]
    h0 = draft_round_hand(99, 2, 0, open_roles, pools, set())
    h1 = draft_round_hand(99, 2, 1, open_roles, pools, set())
    assert [c.player_season_id for c in h0] != [c.player_season_id for c in h1]


def test_draft_round_hand_respects_already_picked_players():
    pools = _make_pool_by_role()
    # Jogador 1 (Top) já escolhido
    open_roles = [Role.TOP, Role.JUNGLE]
    hand = draft_round_hand(42, 2, 0, open_roles, pools, already_picked_player_ids={1})
    assert all(c.player_id != 1 for c in hand)
```

- [ ] **Step 2: Rodar o teste para verificar falha**

Run: `rtk pytest tests/manager/domain/test_draft.py`
Expected: FAIL com `ImportError: cannot import name 'draft_round_hand'`

- [ ] **Step 3: Implementar `draft_round_hand` em `src/manager/domain/draft.py`**

Em `backend/src/manager/domain/draft.py`:

```python
"""DraftMachine — geração determinística das mãos de draft por rodada.

Puro: sem I/O, sem SQLAlchemy. A mão de cada rodada é função pura de
(seed, round_number, rerolls_used, open_roles, already_picked_player_ids).
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass

import numpy as np

from src.shared_kernel.value_objects import Role

_ROUND_HAND_SIZE = 5


@dataclass(frozen=True)
class PoolCard:
    player_season_id: int
    player_id: int
    overall: float
    role: Role


def _seed_for_round(seed: int, round_number: int, rerolls_used: int) -> int:
    h = hashlib.sha256(f"{seed}:round:{round_number}:reroll:{rerolls_used}".encode()).digest()
    return int.from_bytes(h[:8], "big")


def draft_round_hand(
    seed: int,
    round_number: int,
    rerolls_used: int,
    open_roles: list[Role],
    pools_by_role: dict[Role, list[PoolCard]],
    already_picked_player_ids: set[int],
) -> list[PoolCard]:
    if not open_roles:
        return []

    rng = np.random.default_rng(_seed_for_round(seed, round_number, rerolls_used))
    
    # Montar o pool elegível de cartas para as roles abertas
    available_by_role: dict[Role, list[PoolCard]] = {}
    for r in open_roles:
        role_cards = sorted(pools_by_role.get(r, []), key=lambda c: c.player_season_id)
        available_by_role[r] = [c for c in role_cards if c.player_id not in already_picked_player_ids]

    hand: list[PoolCard] = []
    seen_in_hand: set[int] = set()

    # Garantir pelo menos 1 carta de cada role aberta, se possível
    roles_order = list(open_roles)
    rng.shuffle(roles_order)
    
    for r in roles_order:
        candidates = [c for c in available_by_role[r] if c.player_id not in seen_in_hand]
        if candidates and len(hand) < _ROUND_HAND_SIZE:
            idx = int(rng.choice(len(candidates)))
            picked = candidates[idx]
            hand.append(picked)
            seen_in_hand.add(picked.player_id)

    # Preencher as vagas restantes até 5 cartas sorteando entre todas as roles abertas
    all_candidates: list[PoolCard] = []
    for r in open_roles:
        all_candidates.extend(available_by_role[r])
    all_candidates.sort(key=lambda c: c.player_season_id)

    while len(hand) < _ROUND_HAND_SIZE:
        remaining = [c for c in all_candidates if c.player_id not in seen_in_hand]
        if not remaining:
            break
        idx = int(rng.choice(len(remaining)))
        picked = remaining[idx]
        hand.append(picked)
        seen_in_hand.add(picked.player_id)

    return hand
```

- [ ] **Step 4: Rodar os testes para verificar aprovação**

Run: `rtk pytest tests/manager/domain/test_draft.py`
Expected: PASS (todos os testes de `test_draft.py` passando).

- [ ] **Step 5: Commit**

```bash
rtk git add backend/src/manager/domain/draft.py backend/tests/manager/domain/test_draft.py
rtk git commit -m "feat(manager): draft_round_hand puro para draft por rodadas"
```

---

### Task 2: Backend Application & Ports — Adaptar `RunService` e `CardPoolRepo`

**Files:**
- Modify: `backend/src/manager/application/ports.py`
- Modify: `backend/src/manager/application/run_service.py`
- Modify: `backend/src/manager/infrastructure/sqlalchemy/card_pool_repo.py`
- Test: `backend/tests/manager/application/test_run_service.py`

- [ ] **Step 1: Atualizar `CardPoolRepo` para incluir `role` em `PoolCard`**

Em `backend/src/manager/infrastructure/sqlalchemy/card_pool_repo.py`, certificar que `PoolCard` tem `role=role`.
Verificar `backend/src/manager/application/ports.py` para compatibilidade com `draft_round_hand`.

- [ ] **Step 2: Atualizar testes em `tests/manager/application/test_run_service.py`**

Ajustar `test_run_service.py` para testar:
- `start_run` retorna `round=1`, `rerolls_remaining=3`, 5 slots vazios, e `hand` com 5 cartas.
- `pick(run_id, player_season_id)` acha a carta na `hand`, preenche o slot correspondente, avança a rodada (`round=2`) e traz nova mão de 5 cartas.
- `pick` com 5 escolhas fecha a run em `ROSTER_LOCKED` e `hand=None`.
- `reroll(run_id)` global consome 1 `rerolls_remaining` e renova as 5 cartas da rodada.
- `reroll` quando `rerolls_remaining == 0` levanta `NoRerollsLeft`.
- `pick` com carta fora da mão levanta `CardNotInPack`.

- [ ] **Step 3: Implementar alterações em `RunService`**

Atualizar `RunService`:
- `SlotView(role: Role, picked: Card | None)` (remover `pack`).
- `RunView(id: int, seed: int, status: str, round: int, rerolls_remaining: int, slots: list[SlotView], hand: list[Card] | None)`.
- `pick(self, run_id: int, player_season_id: int) -> RunView`.
- `reroll(self, run_id: int) -> RunView` (sem parâmetro role!).
- Implementar cálculo de `round = 1 + sum(1 for s in run.slots if s.picked_player_season_id is not None)`.
- Implementar `rerolls_used = 3 - run.rerolls_remaining`.
- Montar `pools_by_role = {r: self._pool.pool_for_role(r) for r in ROLES}`.

- [ ] **Step 4: Rodar os testes de `run_service`**

Run: `rtk pytest tests/manager/application/test_run_service.py`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
rtk git add backend/src/manager/application/ backend/src/manager/infrastructure/ backend/tests/manager/application/
rtk git commit -m "feat(manager): RunService adaptado para rodadas e reroll global"
```

---

### Task 3: Backend API & CORS — Atualizar Routers e `main.py`

**Files:**
- Modify: `backend/interfaces/api/routers/manager.py`
- Modify: `backend/interfaces/api/main.py`
- Test: `backend/tests/interfaces/test_manager_api.py`

- [ ] **Step 1: Atualizar schemas e endpoints em `interfaces/api/routers/manager.py`**

- Alterar `SlotOut`: `role: str`, `picked: CardOut | None`.
- Alterar `RunOut`: `id: int`, `seed: int`, `status: str`, `round: int`, `rerolls_remaining: int`, `slots: list[SlotOut]`, `hand: list[CardOut] | None`.
- Endpoint `POST /runs/{run_id}/pick`:
  - Body: `PickIn(player_season_id: int)`.
  - Handler: `_service(session).pick(run_id, body.player_season_id)`.
- Endpoint `POST /runs/{run_id}/reroll`:
  - Sem `role` no path! `POST /runs/{run_id}/reroll`.
  - Handler: `_service(session).reroll(run_id)`.

- [ ] **Step 2: Adicionar `CORSMiddleware` em `interfaces/api/main.py`**

Em `backend/interfaces/api/main.py`:
```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

- [ ] **Step 3: Atualizar testes em `tests/interfaces/test_manager_api.py`**

Ajustar testes da API para refletir:
- `client.post(f"/runs/{run_id}/pick", json={"player_season_id": pid})`.
- `client.post(f"/runs/{run_id}/reroll")`.
- Validar `data["round"]`, `data["hand"]` e transição para `ROSTER_LOCKED`.

- [ ] **Step 4: Rodar suíte de testes de manager e inteira**

Run: `rtk pytest tests/interfaces/test_manager_api.py`
Run: `rtk pytest -m "not db"`
Expected: PASS (todos passam sem erros).

- [ ] **Step 5: Commit**

```bash
rtk git add backend/interfaces/api/ backend/tests/interfaces/test_manager_api.py
rtk git commit -m "feat(api): endpoints /runs/pick e /runs/reroll globais e CORS habilitado"
```

---

### Task 4: Frontend API Client & Types

**Files:**
- Create: `frontend/lib/types.ts`
- Create: `frontend/lib/api.ts`

- [ ] **Step 1: Criar interfaces TypeScript em `frontend/lib/types.ts`**

Modelar `Card`, `Slot`, `Run`, `RunSummary`, `SimulatedMatch`, `LeagueStandings`:

```typescript
export type Role = "TOP" | "JUNGLE" | "MID" | "ADC" | "SUPPORT";

export interface Card {
  player_season_id: int;
  handle: string;
  role: Role;
  overall: number;
  cohort_size: number;
  team_name: string;
  season_year: number;
  season_split: string;
  region_code: string;
}

export interface Slot {
  role: Role;
  picked: Card | null;
}

export interface Run {
  id: number;
  seed: number;
  status: "DRAFTING" | "ROSTER_LOCKED" | "ABANDONED";
  round: number;
  rerolls_remaining: number;
  slots: Slot[];
  hand: Card[] | null;
}

export interface RunSummary {
  id: number;
  seed: number;
  status: string;
  created_at: string;
}

export interface SimulatedGame {
  game_number: number;
  winner_team_season_id: number;
  laning_diff: number;
  objectives_diff: number;
  teamfight_diff: number;
  win_probability_a: number;
  narrative_log: string[];
}

export interface SimulatedMatch {
  match_id: number;
  team_season_a_id: number;
  team_season_b_id: number;
  format: string;
  score_a: number;
  score_b: number;
  winner_team_season_id: number;
  games: SimulatedGame[];
}
```

- [ ] **Step 2: Implementar cliente HTTP em `frontend/lib/api.ts`**

Implementar funções utilitárias assíncronas consumindo `process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"`.
Incluir tratamento de erro com mensagem amigável.

- [ ] **Step 3: Validar TypeScript**

Run (de dentro de `frontend/`): `npm run lint` ou `npx tsc --noEmit`
Expected: Sem erros de tipagem.

- [ ] **Step 4: Commit**

```bash
rtk git add frontend/lib/
rtk git commit -m "feat(frontend): client de api e tipagens de domínio"
```

---

### Task 5: Frontend Global Layout, Tema & NavBar

**Files:**
- Modify: `frontend/app/globals.css`
- Modify: `frontend/app/layout.tsx`
- Create: `frontend/components/NavBar.tsx`

- [ ] **Step 1: Atualizar tema Hextech/Dark em `globals.css`**

Configurar cores base, fontes sans, scrollbars customizados e animações de glow.

- [ ] **Step 2: Implementar `NavBar.tsx`**

Header com logo FF15, links para:
- `/manager` (Modo Manager)
- `/simulation` (Simulação Rápida)
- `/leagues` (Ligas & Tabelas)
Status indicator com polling em `/health`.

- [ ] **Step 3: Atualizar `layout.tsx`**

Integrar `NavBar` no topo e wrapper com `min-h-screen bg-slate-950 text-slate-100`.

- [ ] **Step 4: Commit**

```bash
rtk git add frontend/app/globals.css frontend/app/layout.tsx frontend/components/NavBar.tsx
rtk git commit -m "feat(frontend): layout global e barra de navegação"
```

---

### Task 6: Frontend Componentes de Domínio — `RiftBoard` e `PlayerCard`

**Files:**
- Create: `frontend/components/manager/PlayerCard.tsx`
- Create: `frontend/components/manager/RiftBoard.tsx`

- [ ] **Step 1: Criar `PlayerCard.tsx`**

Card visual detalhado com:
- Cor de borda por tier (Dourado $\ge 85$, Azul $75-84$, Prata $< 75$).
- Badge com ícone/sigla da role.
- Overall grande em destaque.
- Handle, time, split e região.
- Botão "Escolher (Pick)" quando em modo selecionável.

- [ ] **Step 2: Criar `RiftBoard.tsx`**

Renderizar o mapa de Summoner's Rift:
- SVG com as rotas (Top, Mid, Bot) e rio cruzado.
- 5 posições de pedestais posicionados em coordenadas táticas.
- Exibir card fixado quando o slot estiver preenchido.
- Exibir slot pontilhado pulsante quando estiver vago.
- Suporte a `highlightRole` (acender o pedestal correspondente quando o mouse estiver sobre um card daquela role).

- [ ] **Step 3: Commit**

```bash
rtk git add frontend/components/manager/
rtk git commit -m "feat(frontend): componentes RiftBoard e PlayerCard"
```

---

### Task 7: Frontend Modo Manager — Draft por Rodadas & Roster Locked

**Files:**
- Create: `frontend/components/manager/DraftHand.tsx`
- Create: `frontend/components/manager/RosterLockedView.tsx`
- Modify: `frontend/app/manager/page.tsx`
- Modify: `frontend/app/page.tsx` (redirecionar para `/manager`)

- [ ] **Step 1: Criar `DraftHand.tsx`**

Barra inferior da rodada:
- Exibir as 5 cartas da mão atual lado a lado usando `PlayerCard`.
- Eventos `onHover` para iluminar o pedestal correspondente no `RiftBoard`.
- Botão de ação "Pick" chamando a mutation de pick.

- [ ] **Step 2: Criar `RosterLockedView.tsx`**

Painel do elenco completo:
- Exibir média de Overall dos 5 titulares.
- Cálculo de Química/Entrosamento (sinergia por time e região).
- Botão "Simular Partida Teste" que carrega modal ou navega para `/simulation` com o time configurado.
- Botão "Iniciar Nova Run".

- [ ] **Step 3: Montar `manager/page.tsx`**

Orquestrar o ciclo de vida completo:
- Carregar run ativa (ou exibir tela de Lobby para criar nova).
- Quando `DRAFTING`: exibir header com Stepper de Rodada (1 a 5), contador de Re-rolls, botão de Re-roll global, `RiftBoard` central e `DraftHand` inferior.
- Quando `ROSTER_LOCKED`: exibir `RiftBoard` com os 5 titulares e o painel `RosterLockedView`.

- [ ] **Step 4: Commit**

```bash
rtk git add frontend/components/manager/ frontend/app/
rtk git commit -m "feat(frontend): tela completa do Modo Manager com draft no Rift e fechamento de elenco"
```

---

### Task 8: Frontend Hub de Simulação & Ligas

**Files:**
- Create: `frontend/components/simulation/MatchViewer.tsx`
- Create: `frontend/app/simulation/page.tsx`
- Create: `frontend/app/leagues/page.tsx`

- [ ] **Step 1: Criar `MatchViewer.tsx`**

Visualizador interativo de partida:
- Placar da série (BO1 / BO3 / BO5).
- Visualizador das 3 fases (`LANING`, `OBJECTIVES`, `TEAMFIGHT`) com scores relativos.
- Barra de probabilidade de vitória refletindo a vantagem acumulada.
- Feed narrativo formatado (narrative log).

- [ ] **Step 2: Criar `app/simulation/page.tsx`**

Página de simulação rápida:
- Seletor de Time A e Time B (carregando times da API ou o time da run).
- Seletor de formato BO1/BO3/BO5.
- Botão "Simular Partida" chamando `POST /simulation/matches` e renderizando `MatchViewer`.

- [ ] **Step 3: Criar `app/leagues/page.tsx`**

Visualizador de ligas:
- Seletor de temporadas cadastradas.
- Tabela de classificação (`standings`) e chaveamento de playoffs (`bracket`).

- [ ] **Step 4: Commit**

```bash
rtk git add frontend/components/simulation/ frontend/app/simulation/ frontend/app/leagues/
rtk git commit -m "feat(frontend): hub de simulação de partidas e visualizador de ligas"
```

---

### Task 9: Validação Integrada, Build & Documentação

**Files:**
- Modify: `CLAUDE.md`
- Modify: `docs/TECH_DEBT.md`

- [ ] **Step 1: Executar validações de backend**

Run: `rtk pytest` (todas as suítes passando, zero regressões).

- [ ] **Step 2: Executar validações de frontend**

Run (em `frontend/`): `npm run lint` e `npm run build`.
Garantir zero erros de compilação ou linter.

- [ ] **Step 3: Atualizar documentações**

Atualizar `CLAUDE.md` com os endpoints e instruções de rodar o frontend (`npm run dev`).
Atualizar `docs/TECH_DEBT.md`.

- [ ] **Step 4: Commit final da funcionalidade**

```bash
rtk git add CLAUDE.md docs/TECH_DEBT.md
rtk git commit -m "docs: atualiza documentação com endpoints de draft por rodadas e frontend"
```
