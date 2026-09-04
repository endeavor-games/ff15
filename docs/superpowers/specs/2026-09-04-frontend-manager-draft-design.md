# Design Doc — Frontend do FF15: Modo Manager (Draft no Rift por Rodadas) e Hub de Simulação

**Status:** Aprovado  
**Data:** 2026-09-04  
**Épico:** Frontend & Modo Manager (M4 / Frontend Integrado)

---

## 1. Objetivo & Contexto

O objetivo deste projeto é construir a interface de usuário completa do **FF15** em Next.js 15 (React 19 + Tailwind CSS) com foco prioritário no **Modo Manager (Draft)**, enriquecido com a experiência visual do **mapa de Summoner's Rift** e adaptado para a dinâmica de **Draft por Rodadas com Re-roll Global**.

Como objetivo secundário ("breve ênfase para o item 2"), o frontend deve atuar como um **Hub de Simulação**, conectando o time recém-draftado a um botão de **"Simular Partida Teste"** contra elencos clássicos (ex: T1, Gen.G) com visualizador de fases (`LANING` $\rightarrow$ `OBJECTIVES` $\rightarrow$ `TEAMFIGHT`) e narrative log, além de visualização de standings/brackets de ligas.

---

## 2. Decisões de Design Travadas

1. **Mecânica de Draft por Rodadas**:
   - O draft ocorre em **5 rodadas** consecutivas (uma para cada escolha de posição até fechar os 5 titulares).
   - Em cada rodada, a mesa oferece **5 cartas**, sorteadas entre as posições que ainda estão vagas (`open_roles`).
   - O jogador escolhe **1 carta**. Essa carta é travada no slot correspondente daquela posição.
   - As outras 4 cartas são descartadas e uma nova rodada começa com 5 novas cartas para as posições restantes.
   - Quando os 5 slots são preenchidos, o status transiciona para `ROSTER_LOCKED`.
2. **Re-roll Global**:
   - Orçamento global de 3 re-rolls por run (`rerolls_remaining` começa em 3).
   - Um re-roll consome 1 do saldo e renova as 5 cartas da mão da rodada atual de uma só vez (incrementando o contador de re-rolls usados).
3. **Persistência e Zero Migrações**:
   - As tabelas existentes `manager_runs` e `manager_run_slots` já contêm todo o estado necessário:
     - `manager_runs.rerolls_remaining` (3 a 0) $\rightarrow$ `rerolls_used = 3 - rerolls_remaining`.
     - `manager_runs.seed` (BigInteger).
     - `manager_run_slots` (5 linhas: `TOP`, `JUG`, `MID`, `BOT`, `SUP`).
     - $\text{round} = 1 + \text{count}(\text{slots com pick})$.
   - A mão da rodada atual é uma função determinística pura e não precisa ser persistida em tabela adicional.
4. **Layout Visual: Mapa Tático de Summoner's Rift (Opção A)**:
   - Tabuleiro central estilizado com o mapa de Summoner's Rift (rio em SVG/CSS, as 3 rotas e áreas de selva).
   - 5 pedestais de slots geograficamente posicionados (`TOP` top-left, `JUG` selva, `MID` centro, `BOT` e `SUP` bot-right).
   - Mão da Rodada enfileirada horizontalmente logo abaixo do mapa com as 5 cartas da rodada e botão de Re-roll Global.
   - Ao passar o mouse sobre uma carta da mão, o pedestal correspondente no mapa acende com iluminação de foco.
5. **Transição Pós-Draft (`ROSTER_LOCKED`)**:
   - Exibição das estatísticas do time montado: Overall Médio e Química de Equipe ($\pm 5\%$, mesma região/nacionalidade).
   - Ação imediata: botão **"Simular Partida Teste"** contra time clássico da base em série BO1/BO3.

---

## 3. Arquitetura do Backend (`src/manager`)

### 3.1. Domínio Puro (`src/manager/domain/draft.py`)

Substituição da lógica antiga de pacotes individuais pela função determinística de rodada:

```python
@dataclass(frozen=True)
class PoolCard:
    player_season_id: int
    player_id: int
    overall: float
    role: Role

def draft_round_hand(
    seed: int,
    round_number: int,
    rerolls_used: int,
    open_roles: list[Role],
    pools_by_role: dict[Role, list[PoolCard]],
    already_picked_player_ids: set[int],
) -> list[PoolCard]:
    """Retorna as 5 cartas oferecidas na rodada atual.
    
    Determinístico sobre (seed, round_number, rerolls_used).
    Distribui as 5 cartas entre open_roles sem repetir player_id.
    """
```

### 3.2. Application & Ports (`src/manager/application/run_service.py`)

A classe `RunView` passa a expor:
- `id: int`
- `seed: int`
- `status: str` (`DRAFTING`, `ROSTER_LOCKED`, `ABANDONED`)
- `round: int` (1 a 5, ou 5 se finalizado)
- `rerolls_remaining: int` (3 a 0)
- `slots: list[SlotView]` (os 5 slots, cada um com `role: Role` e `picked: Card | None`)
- `hand: list[Card] | None` (as 5 cartas da rodada atual, ou `None` se `ROSTER_LOCKED`)

Métodos do `RunService`:
- `start_run(seed: int | None = None) -> RunView`: Cria run, inicializa 5 slots vagos e gera a mão da Rodada 1. Abandona run ativa anterior se houver.
- `get_run(run_id: int) -> RunView`: Reconstrói a run, seus slots e a mão da rodada atual sob demanda.
- `pick(run_id: int, player_season_id: int) -> RunView`: Valida se a run está em `DRAFTING`, se a carta pertence à mão atual e se a role da carta está vaga. Preenche o slot e avança a rodada (ou trava em `ROSTER_LOCKED` se completar 5 slots).
- `reroll(run_id: int) -> RunView`: Valida `DRAFTING` e `rerolls_remaining > 0`. Decrementa `rerolls_remaining` e regenera a mão com 5 novas cartas para as roles abertas.
- `list_runs() -> list[RunSummary]`: Listagem de histórico.

### 3.3. Routers FastAPI (`interfaces/api/routers/manager.py`)

- `POST /runs` $\rightarrow$ `RunOut`
- `GET /runs` $\rightarrow$ `list[RunSummaryOut]`
- `GET /runs/{run_id}` $\rightarrow$ `RunOut`
- `POST /runs/{run_id}/pick` (Body: `{ "player_season_id": int }`) $\rightarrow$ `RunOut`
- `POST /runs/{run_id}/reroll` $\rightarrow$ `RunOut`

Configuração de CORS no FastAPI:
- Em `interfaces/api/main.py`, inclusão do `CORSMiddleware` liberando origens locais (`http://localhost:3000`, `http://127.0.0.1:3000`).

---

## 4. Arquitetura do Frontend (Next.js 15 + React 19 + Tailwind CSS)

### 4.1. Estrutura de Arquivos

```
frontend/
├── app/
│   ├── layout.tsx                # Shell da aplicação (fonte, fundo escuro, NavBar global)
│   ├── page.tsx                  # Redireciona ou renderiza /manager
│   ├── manager/
│   │   └── page.tsx              # Página principal: Lobby, Draft no Rift, Roster Locked
│   ├── simulation/
│   │   └── page.tsx              # Simulador de partida rápida (Exhibition BO1/BO3/BO5)
│   └── leagues/
│       └── page.tsx              # Visualizador de standings e chave de playoffs
├── components/
│   ├── NavBar.tsx                # Header global com links e status de conexão
│   ├── manager/
│   │   ├── RiftBoard.tsx         # Tabuleiro SVG/CSS do Summoner's Rift e pedestais
│   │   ├── DraftHand.tsx         # Fileira com as 5 cartas da rodada e botão de Re-roll
│   │   ├── PlayerCard.tsx        # Card individual com tier de cor (ouro/azul/cinza)
│   │   └── RosterLockedView.tsx  # Resumo do time completo, química e botão de simulação
│   ├── simulation/
│   │   ├── MatchViewer.tsx       # Placar de fases, bola de neve e narrative log
│   │   └── TeamSelector.tsx      # Seletor de adversários para a partida
│   └── ui/
│       ├── Badge.tsx
│       └── Modal.tsx
└── lib/
    ├── api.ts                    # Cliente HTTP tipado (fetch para http://localhost:8000)
    └── types.ts                  # Interfaces TypeScript correspondentes aos DTOs
```

### 4.2. Componentes Principais

1. **`RiftBoard.tsx`**:
   - Renderização gráfica do mapa do Rift (gradiente escuro `#090e17` a `#112233`, rio azul translúcido e rotas desenhadas em SVG).
   - Posicionamento absoluto dos 5 slots nos pontos táticos:
     - `TOP` ($x: 10\%, y: 15\%$)
     - `JUG` ($x: 28\%, y: 35\%$)
     - `MID` ($x: 50\%, y: 50\%$)
     - `BOT` ($x: 82\%, y: 82\%$)
     - `SUP` ($x: 90\%, y: 85\%$)
   - Estado de hover reativo: destacar a rota no mapa quando o usuário passar o mouse no card daquela role na mão da rodada.
2. **`PlayerCard.tsx`**:
   - Badges visuais de qualidade pelo overall:
     - $\ge 85$: Borda Dourada / Hextech Gold (Lendário)
     - $75 - 84$: Borda Ciano / Piltover Blue (Raro)
     - $< 75$: Borda Prateada / Iron (Comum)
   - Exibição de handle, overall, role, time e ano da carta.
3. **`MatchViewer.tsx`**:
   - Visualização das 3 fases: `LANING`, `OBJECTIVES`, `TEAMFIGHT`.
   - Barras de probabilidade de vitória de cada time refletindo o carry-over acumulado.
   - Narrative log formatado como feed de eventos da partida.

---

## 5. Estratégia de Testes e Validação

1. **Backend Tests**:
   - `tests/manager/domain/test_draft.py`:
     - Testar determinismo de `draft_round_hand(seed, round, rerolls_used)`.
     - Testar que a mão tem exatamente 5 cartas pertencentes às `open_roles`.
     - Testar que não há duplicação de `player_id`.
     - Testar esgotamento de roles vagas.
   - `tests/manager/application/test_run_service.py`:
     - Testar ciclo completo: start $\rightarrow$ 5 picks $\rightarrow$ `ROSTER_LOCKED`.
     - Testar 3 rerolls consecutivos $\rightarrow$ 4º reroll levanta erro `NoRerollsLeft`.
     - Testar pick de carta inexistente na mão atual (`CardNotInPack`).
   - `tests/interfaces/test_manager_api.py`:
     - Testar contratos HTTP: `/runs`, `/runs/{id}/pick`, `/runs/{id}/reroll`.
   - Rodar suíte completa `pytest` garantindo 0 falhas e 0 quebras no restante do sistema.
2. **Frontend Quality**:
   - Executar `npm run lint` e `npm run build` no `frontend/` com zero erros de compilação ou tipo.
   - Validação interativa da UI no navegador.

---

## 6. Documentação & Higiene

- Atualizar `CLAUDE.md` com os novos endpoints de rodadas e instruções de desenvolvimento frontend.
- Registrar notas de design e resolução em `docs/TECH_DEBT.md`.
- Manter código formatado e livre de warnings.
