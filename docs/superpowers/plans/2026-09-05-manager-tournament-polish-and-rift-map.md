# Polimento do Mundial do Manager e Novo Mapa do Summoner's Rift — Plano de Implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implementar as melhorias visuais e táticas do Manager: exibir overalls e químicas adversárias no torneio (TD-M3-1), alinhar perfeitamente as conexões dos playoffs (TD-M3-2), substituir o mapa SVG no RiftBoard pela arte oficial em alta resolução (`/img/rift.png`), e resolver o débito técnico TD-33.

**Architecture:** Frontend em Next.js 15 / React 19 / Tailwind CSS no diretório `frontend/`, backend em Python 3.12 / FastAPI no diretório `backend/`. Enriquecer o dicionário `teamsById` com `overall` e `chemistry` já presentes em `TournamentTeam`, renderizar badges estilizados de OVR/Sinergia, substituir a geometria rígida de conectores por layout relativo responsivo alinhado aos centros dos cards, e integrar a imagem oficial de Summoner's Rift com vinhetas e pedestais táteis.

**Tech Stack:** Next.js 15, React 19, Tailwind CSS, Python 3.12, Pytest, Ruff.

---

### Task 1: Exibição de Overalls e Sinergias no Mundial (TD-M3-1)

**Files:**
- Modify: `frontend/components/manager/tournament/TournamentDashboard.tsx`
- Modify: `frontend/components/manager/tournament/GroupStageView.tsx`
- Modify: `frontend/components/manager/tournament/TournamentBracketView.tsx`
- Modify: `frontend/components/manager/tournament/MatchResultModal.tsx`

- [x] **Step 1: Enriquecer `teamsById` em `TournamentDashboard.tsx`**
  - Em `frontend/components/manager/tournament/TournamentDashboard.tsx`, atualizar o reducer de `teamsById` para incluir `overall` e `chemistry` da interface `TournamentTeam`.

- [x] **Step 2: Exibir badge de OVR na tabela e nos cards de partida em `GroupStageView.tsx`**
  - Atualizar `teamsById` com `overall` e `chemistry`.
  - Na tabela dos Grupos A e B, incluir badge de OVR ao lado do nome da equipe.
  - Nos cards de partidas de cada rodada, incluir badge de OVR para o Time A e Time B.

- [x] **Step 3: Exibir badge de OVR na chave de playoffs em `TournamentBracketView.tsx`**
  - Atualizar `teamsById` com `overall` e `chemistry`.
  - Em `renderSeriesCard`, renderizar badge compacto de OVR junto ao nome do Time A e Time B.

- [x] **Step 4: Exibir OVR e Sinergia no cabeçalho comparativo em `MatchResultModal.tsx`**
  - Atualizar a prop `teamsById` para aceitar `overall?: number` e `chemistry?: number`.
  - Abaixo do nome de cada equipe no placar, renderizar badges estilizados de OVR e % de Sinergia.

- [x] **Step 5: Verificar compilação e tipagem**
  - Rodar: `rtk npm run lint` e `rtk npm run build` no diretório `frontend/`.
  - Esperado: Sucesso sem erros de lint ou build.

- [x] **Step 6: Commit**
  - `rtk git add frontend/components/manager/tournament/`
  - `rtk git commit -m "feat(manager): exibicao de overalls e sinergias das equipes adversarias no mundial"`

---

### Task 2: Alinhamento Pixel-Perfect dos Conectores da Árvore de Playoffs (TD-M3-2)

**Files:**
- Modify: `frontend/components/manager/tournament/TournamentBracketView.tsx`

- [x] **Step 1: Refatorar o layout dos pares e conectores da chave de playoffs**
  - Em `frontend/components/manager/tournament/TournamentBracketView.tsx`, substituir as alturas fixas arbitrárias (`h-[230px]` e `h-[480px]`) e SVGs desvinculados por um layout em que os conectores se acoplam diretamente à altura real dos pares de cards:
    - Cada par de Quartas (QF1+QF2 e QF3+QF4) e Semifinais (SF1+SF2) gera ramificações com linhas centradas exatamente na metade de cada card (50%) convergindo para a série seguinte.
    - Garantir que cards com texto extra (como o botão do usuário "Ver resumo da série") não quebrem o alinhamento das linhas.

- [x] **Step 2: Verificar compilação e consistência visual**
  - Rodar: `rtk npm run lint` e `rtk npm run build` no diretório `frontend/`.
  - Esperado: Sucesso sem erros de lint ou build.

- [x] **Step 3: Commit**
  - `rtk git add frontend/components/manager/tournament/TournamentBracketView.tsx`
  - `rtk git commit -m "fix(manager): alinhamento responsivo e preciso dos conectores da arvore de playoffs"`

---

### Task 3: Novo Mapa Oficial do Summoner's Rift no RiftBoard

**Files:**
- Modify: `frontend/components/manager/RiftBoard.tsx`

- [x] **Step 1: Substituir SVG vetorial pela imagem de alta resolução `/img/rift.png`**
  - Em `frontend/components/manager/RiftBoard.tsx`:
    - Importar e renderizar a imagem `/img/rift.png` preenchendo o container quadrado (1:1).
    - Adicionar sobreposição de vinheta radial escura e bordas chanfradas hexagonais/douradas de League of Legends para manter contraste e legibilidade máximos para as cartas e pedestais.
    - Manter os pedestais táteis das 5 posições (`TOP`, `JUNGLE`, `MID`, `ADC`, `SUPPORT`) precisamente posicionados sobre as respectivas rotas e selva.
    - Manter o badge de título "Summoner's Rift" e as cantoneiras decorativas douradas.

- [x] **Step 2: Verificar compilação e tipagem**
  - Rodar: `rtk npm run lint` e `rtk npm run build` no diretório `frontend/`.
  - Esperado: Sucesso sem erros de lint ou build.

- [x] **Step 3: Commit**
  - `rtk git add frontend/components/manager/RiftBoard.tsx`
  - `rtk git commit -m "feat(manager): integracao do mapa oficial do summoners rift em alta resolucao no rift board"`

---

### Task 4: Limpeza do Débito Técnico TD-33 (Backend)

**Files:**
- Modify: `backend/src/manager/application/tournament_simulator.py`

- [x] **Step 1: Remover import não-usado de `GameResult`**
  - Em `backend/src/manager/application/tournament_simulator.py`, remover `GameResult` dos imports de `src.simulation.domain.entities`.

- [x] **Step 2: Rodar testes e linter do backend**
  - Rodar: `rtk python -m pytest tests/manager`
  - Rodar: `rtk ruff check .`
  - Esperado: 100% testes passando e linter limpo.

- [x] **Step 3: Commit**
  - `rtk git add backend/src/manager/application/tournament_simulator.py`
  - `rtk git commit -m "refactor(manager): remocao de import nao utilizado em tournament_simulator"`

---

### Task 5: Atualização do Registro Central de Débitos Técnicos (TECH_DEBT.md)

**Files:**
- Modify: `docs/TECH_DEBT.md`

- [x] **Step 1: Mover TD-M3-1, TD-M3-2 e TD-33 para a seção "Resolvidos"**
  - Registrar as resoluções com detalhes das correções e componentes envolvidos.
  - Atualizar data de última revisão e status geral dos débitos.

- [x] **Step 2: Rodar suíte de testes de regressão do projeto**
  - Backend: `rtk python -m pytest` (422+ testes).
  - Frontend: `rtk npm run build`.

- [x] **Step 3: Commit**
  - `rtk git add docs/TECH_DEBT.md`
  - `rtk git commit -m "docs(tech-debt): registrar resolucao de TD-M3-1, TD-M3-2 e TD-33"`
