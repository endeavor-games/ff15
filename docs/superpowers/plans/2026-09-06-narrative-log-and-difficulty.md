# Narrative Log Detalhado, Sistema de Dificuldades & Clean UI Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implementar o Narrative Log detalhado em 3 atos com carrossel jogo a jogo nas séries de playoffs, o Sistema de Dificuldades (Normal vs Desafiante com Draft às Cegas nativo) e a despoluição visual (Clean UI inspirada em 7a0 e LOLdle com backdrop Runeterra).

**Architecture:** No backend, modelamos `GameNarrative` com 3 atos por partida (`early`, `mid`, `late`), enriquecendo a simulação e o serializador da API com ocultação estrita de Overall no modo Desafiante durante o draft. No frontend, criamos um carrossel interativo passo a passo no `MatchResultModal`, simplificamos o `PlayerCard` eliminando ruídos visuais e integramos o seletor de dificuldade e hero com backdrop de Runeterra.

**Tech Stack:** Python 3.14, FastAPI, SQLAlchemy 2.0, PostgreSQL, Pytest, Next.js 14 (App Router), TypeScript, Tailwind CSS, Node test runner.

---

### Task 1: Backend Domain — Structured GameNarrative & 3-Act Narrative Generator

**Files:**
- Modify: `backend/src/simulation/domain/entities.py`
- Modify: `backend/src/simulation/domain/narrative.py`
- Test: `backend/tests/simulation/domain/test_narrative.py`

- [ ] **Step 1: Escrever os testes que falham para `GameNarrative` e `build_games_narrative`**

Adicionar em `backend/tests/simulation/domain/test_narrative.py`:
```python
from src.simulation.domain.entities import GameResult, PhaseResult
from src.simulation.domain.narrative import (
    GameActNarrative,
    GameNarrative,
    build_games_narrative,
)
from src.shared_kernel.value_objects import Phase


def test_build_games_narrative_generates_3_acts_per_game():
    pr1 = PhaseResult(phase=Phase.LANING, raw_margin=2.0, state_entering=0.0, effective_diff=2.0, win_probability_a=0.65)
    pr2 = PhaseResult(phase=Phase.OBJECTIVES, raw_margin=1.5, state_entering=1.0, effective_diff=2.5, win_probability_a=0.70)
    pr3 = PhaseResult(phase=Phase.TEAMFIGHT, raw_margin=2.0, state_entering=1.5, effective_diff=3.5, win_probability_a=0.75)

    g1 = GameResult(game_number=1, blue_side_is_a=True, winner_is_a=True, phase_results=[pr1, pr2, pr3])
    g2 = GameResult(game_number=2, blue_side_is_a=False, winner_is_a=False, phase_results=[pr1, pr2, pr3])

    narratives = build_games_narrative([g1, g2], label_a="T1", label_b="Gen.G")

    assert len(narratives) == 2

    # Game 1
    gn1 = narratives[0]
    assert isinstance(gn1, GameNarrative)
    assert gn1.game_number == 1
    assert gn1.winner_name == "T1"
    assert gn1.loser_name == "Gen.G"
    assert 20 <= gn1.duration_min <= 45
    assert gn1.kills_winner > gn1.kills_loser
    assert len(gn1.acts) == 3
    assert gn1.acts[0].phase == "early"
    assert gn1.acts[1].phase == "mid"
    assert gn1.acts[2].phase == "late"
    assert "T1" in gn1.acts[0].description or "T1" in gn1.acts[2].description

    # Game 2
    gn2 = narratives[1]
    assert gn2.game_number == 2
    assert gn2.winner_name == "Gen.G"
    assert gn2.loser_name == "T1"
    assert len(gn2.acts) == 3
```

- [ ] **Step 2: Rodar o teste para verificar a falha**

Run: `rtk python -m pytest backend/tests/simulation/domain/test_narrative.py`
Expected: FAIL com `ImportError: cannot import name 'GameActNarrative'`

- [ ] **Step 3: Implementar `GameActNarrative`, `GameNarrative` e `build_games_narrative`**

Em `backend/src/simulation/domain/entities.py`, adicionar as dataclasses:
```python
@dataclass(frozen=True)
class GameActNarrative:
    phase: str  # "early" | "mid" | "late"
    title: str
    description: str


@dataclass(frozen=True)
class GameNarrative:
    game_number: int
    winner_name: str
    loser_name: str
    duration_min: int
    kills_winner: int
    kills_loser: int
    acts: list[GameActNarrative]
```
E em `SimulatedMatch` adicionar:
```python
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
    games_narrative: list[GameNarrative] = field(default_factory=list)
```

Em `backend/src/simulation/domain/narrative.py`, implementar `build_games_narrative`:
```python
from src.simulation.domain.entities import GameActNarrative, GameNarrative, GameResult, PhaseResult


def build_games_narrative(
    games: list[GameResult], label_a: str, label_b: str
) -> list[GameNarrative]:
    res: list[GameNarrative] = []
    for g in games:
        w, l = (label_a, label_b) if g.winner_is_a else (label_b, label_a)
        tf = g.phase_results[-1] if g.phase_results else None
        p_tf_a = tf.win_probability_a if tf else 0.5
        p_win = p_tf_a if g.winner_is_a else 1.0 - p_tf_a

        # Duração determinística baseada na disparidade
        decisiveness = min(abs(2 * p_win - 1), 1.0)
        mins = round(38 - 12 * decisiveness)

        # Placar de kills determinístico
        base_kills = 14 + round(6 * (1.0 - decisiveness))
        win_kills = base_kills + round(8 * decisiveness)
        lose_kills = max(3, base_kills - round(8 * decisiveness))

        # 3 Atos
        acts: list[GameActNarrative] = []
        laning = g.phase_results[0] if len(g.phase_results) >= 1 else None
        obj = g.phase_results[1] if len(g.phase_results) >= 2 else None

        a_won_laning = (laning.win_probability_a >= 0.52) if laning else False
        b_won_laning = (laning.win_probability_a <= 0.48) if laning else False
        winner_won_laning = (a_won_laning and g.winner_is_a) or (b_won_laning and not g.winner_is_a)
        loser_won_laning = (b_won_laning and g.winner_is_a) or (a_won_laning and not g.winner_is_a)

        if winner_won_laning:
            early_desc = f"{w} abriu vantagem com First Blood rápido e controle das rotas laterais."
        elif loser_won_laning:
            early_desc = f"{l} começou pressionando forte as lanes, abrindo vantagem de barricadas."
        else:
            early_desc = "Fase de rotas estudada e parelha, com trocas calculadas e farm equilibrado."
        acts.append(GameActNarrative(phase="early", title="Fase de Rotas & Early Game", description=early_desc))

        a_won_obj = (obj.win_probability_a >= 0.52) if obj else False
        b_won_obj = (obj.win_probability_a <= 0.48) if obj else False
        winner_won_obj = (a_won_obj and g.winner_is_a) or (b_won_obj and not g.winner_is_a)
        loser_won_obj = (b_won_obj and g.winner_is_a) or (a_won_obj and not g.winner_is_a)

        if winner_won_obj:
            mid_desc = f"{w} dominou a visão no rio e converteu Dragões elementais em sequência."
        elif loser_won_obj:
            mid_desc = f"{l} contestou a selva com agressividade e garantiu o Arauto do Vale."
        else:
            mid_desc = "Lutas caóticas em torno dos bônus de dragão sem vantagem clara para nenhum lado."
        acts.append(GameActNarrative(phase="mid", title="Controle de Objetivos Neutros", description=mid_desc))

        if not winner_won_laning and not winner_won_obj:
            late_desc = f"Virada épica! Mesmo em desvantagem, {w} encaixou uma luta perfeita na rota do meio e fechou o jogo aos {mins}min."
        elif winner_won_laning and winner_won_obj:
            late_desc = f"Controle absoluto! {w} garantiu o Barão Na'Shor e empurrou até o Nexus sem dar chances ao adversário."
        else:
            late_desc = f"Em teamfight tensa no covil do Barão, {w} levou a melhor e marchou para a vitória aos {mins}min."
        acts.append(GameActNarrative(phase="late", title="Luta Decisiva & Queda do Nexus", description=late_desc))

        res.append(
            GameNarrative(
                game_number=g.game_number,
                winner_name=w,
                loser_name=l,
                duration_min=mins,
                kills_winner=win_kills,
                kills_loser=lose_kills,
                acts=acts,
            )
        )
    return res
```

Também em `backend/src/simulation/application/match_simulator.py`:
Invocar `games_narrative = build_games_narrative(games, label_a, label_b)` e passá-lo ao instanciar `SimulatedMatch`.

- [ ] **Step 4: Rodar os testes de simulação e verificar sucesso**

Run: `rtk python -m pytest backend/tests/simulation/`
Expected: PASS (todos os testes passando)

- [ ] **Step 5: Commit**

Run:
```bash
rtk git add backend/src/simulation/domain/entities.py backend/src/simulation/domain/narrative.py backend/src/simulation/application/match_simulator.py backend/tests/simulation/domain/test_narrative.py
rtk git commit -m "feat(simulation): estruturar narrativa por jogo com 3 atos e metricas de duracao e abates"
```

---

### Task 2: Backend Domain & Infrastructure — Difficulty System in Manager Run & Draft Machine

**Files:**
- Modify: `backend/src/manager/domain/entities.py`
- Modify: `backend/src/manager/domain/draft.py`
- Modify: `backend/src/manager/infrastructure/sqlalchemy/card_pool_repo.py`
- Modify: `backend/src/manager/infrastructure/sqlalchemy/run_repo.py`
- Modify: `backend/src/manager/application/run_service.py`
- Test: `backend/tests/manager/domain/test_draft.py`
- Test: `backend/tests/manager/application/test_run_service.py`

- [ ] **Step 1: Escrever testes para raridade de draft e persistência de dificuldade da Run**

Em `backend/tests/manager/domain/test_draft.py`, adicionar:
```python
from src.manager.domain.draft import (
    CHALLENGER_DRAFT_RARITY,
    DEFAULT_DRAFT_RARITY,
    PoolCard,
    draft_round_hand,
)
from src.shared_kernel.value_objects import Role


def test_challenger_rarity_reduces_high_tier_frequency():
    # Cria pool com cartas de vários tiers
    pool = [
        PoolCard(player_season_id=i, player_id=i, overall=92.0, role=Role.MID)
        for i in range(1, 10)
    ] + [
        PoolCard(player_season_id=i, player_id=i, overall=65.0, role=Role.MID)
        for i in range(10, 60)
    ]
    # Compara contagem de cartas 90+ em 50 amostragens
    high_normal = 0
    high_challenger = 0
    for s in range(50):
        h_norm = draft_round_hand(s, 1, 0, {Role.MID}, pool, rarity_config=DEFAULT_DRAFT_RARITY)
        h_chal = draft_round_hand(s, 1, 0, {Role.MID}, pool, rarity_config=CHALLENGER_DRAFT_RARITY)
        if any(c.overall >= 90.0 for c in h_norm):
            high_normal += 1
        if any(c.overall >= 90.0 for c in h_chal):
            high_challenger += 1
    assert high_challenger < high_normal
```

Em `backend/tests/manager/application/test_run_service.py`, testar que `start_run(difficulty="challenger")` armazena `run.difficulty == "challenger"`.

- [ ] **Step 2: Rodar os testes para verificar a falha**

Run: `rtk python -m pytest backend/tests/manager/domain/test_draft.py backend/tests/manager/application/test_run_service.py`
Expected: FAIL (argumentos/constantes não definidos)

- [ ] **Step 3: Implementar a lógica de dificuldade no domínio e repositórios**

1. Em `backend/src/manager/domain/draft.py`:
Definir:
```python
CHALLENGER_DRAFT_RARITY = DraftRarityConfig(
    weight_below_70=120.0,
    weight_70_to_78=40.0,
    weight_79_to_89=10.0,
    weight_90_plus=3.0,
)
```
Passar `rarity_config: DraftRarityConfig` opcional para `draft_round_hand` e `draft_pack`.

2. Em `backend/src/manager/domain/entities.py`:
Adicionar coluna `difficulty`:
```python
class ManagerRun(Base):
    __tablename__ = "manager_runs"
    # ... campos existentes ...
    difficulty: Mapped[str] = mapped_column(
        String(32), server_default="normal", default="normal"
    )
```

3. Em `backend/src/manager/infrastructure/sqlalchemy/card_pool_repo.py`:
No método `round_hand`: aceitar `difficulty: str = "normal"` e selecionar `CHALLENGER_DRAFT_RARITY` quando `difficulty == "challenger"`.

4. Em `backend/src/manager/application/run_service.py`:
Em `start_run(self, seed: int | None = None, difficulty: str = "normal") -> ManagerRun`:
Gravar `difficulty=difficulty` na criação da run e propagar para `card_pool_repo.round_hand(..., difficulty=difficulty)`.

- [ ] **Step 4: Rodar os testes para verificar se passam**

Run: `rtk python -m pytest backend/tests/manager/`
Expected: PASS

- [ ] **Step 5: Commit**

Run:
```bash
rtk git add backend/src/manager/domain/entities.py backend/src/manager/domain/draft.py backend/src/manager/infrastructure/sqlalchemy/card_pool_repo.py backend/src/manager/application/run_service.py backend/tests/manager/domain/test_draft.py backend/tests/manager/application/test_run_service.py
rtk git commit -m "feat(manager): adicionar sistema de dificuldade com raridade calibrada para desafiante"
```

---

### Task 3: Backend API & Tournament Simulator — Blind Draft Serialization & Games Narrative Persistence

**Files:**
- Modify: `backend/src/manager/domain/tournament.py`
- Modify: `backend/src/manager/application/tournament_simulator.py`
- Modify: `backend/interfaces/api/routers/manager.py`
- Test: `backend/tests/interfaces/test_manager_api.py`
- Test: `backend/tests/manager/application/test_tournament_simulator.py`

- [ ] **Step 1: Escrever testes na API e no simulator para Draft às Cegas e games_narrative**

Em `backend/tests/interfaces/test_manager_api.py`:
1. Testar que `POST /runs` com payload `{"difficulty": "challenger"}` cria run com `difficulty == "challenger"`.
2. Testar que na resposta de `POST /runs` e `GET /runs/{id}` no status `DRAFTING`, os cards em `hand` possuem `overall == None` e `cohort_size == 0`.
3. Testar que após dar `POST /runs/{id}/pick` até travar o elenco (`ROSTER_LOCKED`), os cards dos slots e da run têm seus `overall` reais revelados (números válidos).
4. Testar que partidas de torneio retornam `games_narrative` com a lista de jogos e atos.

- [ ] **Step 2: Rodar o teste para verificar a falha**

Run: `rtk python -m pytest backend/tests/interfaces/test_manager_api.py`
Expected: FAIL

- [ ] **Step 3: Implementar Blind Draft na API e games_narrative no Tournament**

1. Em `backend/src/manager/domain/tournament.py`:
Adicionar a `TournamentMatch`:
```python
games_narrative: list[dict] | None = None
```

2. Em `backend/src/manager/application/tournament_simulator.py`:
Em `simulate_match`:
```python
games_narr = build_games_narrative(sim.games, label_a, label_b)
match.games_narrative = [asdict(gn) for gn in games_narr]
```

3. Em `backend/interfaces/api/routers/manager.py`:
- Em `StartRunIn`:
  ```python
  class StartRunIn(BaseModel):
      seed: int | None = Field(default=None, ge=0, lt=2**63)
      difficulty: str = Field(default="normal")
  ```
- Em `CardOut`:
  ```python
  class CardOut(BaseModel):
      player_season_id: int
      handle: str
      role: str
      overall: float | None = None
      cohort_size: int = 0
      team_name: str
      season_year: int
      season_split: str
      region_code: str
      country: str | None = None
  ```
- Em `RunOut` e `RunSummaryOut`:
  Adicionar `difficulty: str = "normal"`.
- Atualizar `_card_out(c: Card, hide_overall: bool = False) -> CardOut`:
  ```python
  def _card_out(c: Card, hide_overall: bool = False) -> CardOut:
      return CardOut(
          player_season_id=c.player_season_id,
          handle=c.handle,
          role=c.role.value,
          overall=None if hide_overall else c.overall,
          cohort_size=0 if hide_overall else c.cohort_size,
          team_name=c.team_name,
          season_year=c.season_year,
          season_split=c.season_split,
          region_code=c.region_code,
          country=c.country,
      )
  ```
- Em `_run_out(run, hand)`:
  ```python
  is_blind = (run.difficulty == "challenger" and run.status == "DRAFTING")
  ```
  Passar `hide_overall=is_blind` tanto para a mão (`hand`) quanto para os cards dos slots durante o draft.

- [ ] **Step 4: Rodar todos os testes de backend para verificar sucesso**

Run: `rtk python -m pytest backend/tests/`
Expected: PASS (450+ testes passando)

- [ ] **Step 5: Commit**

Run:
```bash
rtk git add backend/src/manager/domain/tournament.py backend/src/manager/application/tournament_simulator.py backend/interfaces/api/routers/manager.py backend/tests/interfaces/test_manager_api.py backend/tests/manager/application/test_tournament_simulator.py
rtk git commit -m "feat(api): implementar ocultacao de overall no draft desafiante e serializacao de narrativa por jogo"
```

---

### Task 4: Frontend Types & Ranked Tiers — Null Overall & Blind Draft Support

**Files:**
- Modify: `frontend/lib/types.ts`
- Modify: `frontend/lib/tiers.ts`
- Test: `frontend/tests/lib/tiers.test.mjs`

- [ ] **Step 1: Escrever testes unitários em Node para `getRankedTier` com `null` / `undefined`**

Em `frontend/tests/lib/tiers.test.mjs`, adicionar:
```javascript
test("getRankedTier lida graciosamente com overall nulo ou indefinido (Blind Draft)", () => {
  const blindNull = getRankedTier(null);
  assert.equal(blindNull.id, "BLIND");
  assert.equal(blindNull.label, "Às Cegas");

  const blindUndef = getRankedTier(undefined);
  assert.equal(blindUndef.id, "BLIND");
  assert.equal(blindUndef.label, "Às Cegas");
});
```

- [ ] **Step 2: Rodar o teste para verificar a falha**

Run: `node --test frontend/tests/lib/tiers.test.mjs`
Expected: FAIL

- [ ] **Step 3: Atualizar `frontend/lib/types.ts` e `frontend/lib/tiers.ts`**

1. Em `frontend/lib/types.ts`:
```typescript
export type RunDifficulty = "normal" | "challenger";

export interface GameActNarrative {
  phase: "early" | "mid" | "late";
  title: string;
  description: string;
}

export interface GameNarrative {
  game_number: number;
  winner_name: string;
  loser_name: string;
  duration_min: number;
  kills_winner: number;
  kills_loser: number;
  mvp_handle?: string | null;
  acts: GameActNarrative[];
}

export interface Card {
  player_season_id: number;
  handle: string;
  role: Role;
  overall?: number | null;
  cohort_size: number;
  team_name: string;
  season_year: number;
  season_split: string;
  region_code: string;
  country?: string | null;
}

export interface Run {
  id: number;
  seed: number;
  status: RunStatus;
  difficulty?: RunDifficulty;
  round: number;
  rerolls_remaining: number;
  slots: Slot[];
  hand: Card[] | null;
}

export interface TournamentMatch {
  // ... campos existentes ...
  games_narrative?: GameNarrative[];
}
```

2. Em `frontend/lib/tiers.ts`:
Expandir `RankedTierId`:
```typescript
export type RankedTierId =
  | "BLIND"
  | "IRON"
  | "BRONZE"
  | "SILVER"
  | "GOLD"
  | "PLATINUM"
  | "EMERALD"
  | "MASTER"
  | "GRANDMASTER"
  | "CHALLENGER";
```
Adicionar configuração para `BLIND`:
```typescript
BLIND: {
  id: "BLIND",
  label: "Às Cegas",
  minOverall: 0,
  maxOverall: 0,
  color: "#939393",
  badgeBg: "bg-lol-stone-800/90",
  badgeText: "text-lol-stone-300",
  badgeBorder: "border-lol-stone-600/60",
  cardBorder: "border-lol-stone-600/50",
  cardGlow: "shadow-[0_0_15px_rgba(120,120,120,0.2)]",
  medalBg: "from-lol-stone-800 to-lol-stone-900",
  medalText: "text-lol-stone-300",
},
```
Em `getRankedTier(overall: number | null | undefined): RankedTierConfig`:
Se `overall === null || overall === undefined || Number.isNaN(overall)`, retornar `RANKED_TIERS.BLIND`.

- [ ] **Step 4: Rodar os testes e verificar typecheck**

Run:
- `node --test frontend/tests/lib/tiers.test.mjs`
- `rtk npx tsc --noEmit` (na pasta frontend)
Expected: PASS

- [ ] **Step 5: Commit**

Run:
```bash
rtk git add frontend/lib/types.ts frontend/lib/tiers.ts frontend/tests/lib/tiers.test.mjs
rtk git commit -m "feat(frontend): adicionar tier blind e tipos de narrativa por jogo e dificuldade"
```

---

### Task 5: Frontend Component — Clean PlayerCard with Blind Draft Mode & Border-Only Tier Identity

**Files:**
- Modify: `frontend/components/manager/PlayerCard.tsx`

- [ ] **Step 1: Refatorar `PlayerCard.tsx` eliminando excesso visual, removendo labels textuais de elo e suportando Blind Draft**

1. Remover a tag/label textual explícita com o nome do elo (ex: badge com `"DESAFIANTE"` ou `"MESTRE"`). A identidade de raridade e ranking passa a ser transmitida com muito mais sofisticação pela **borda colorida (`tier.cardBorder`), sombra com brilho (`tier.cardGlow`) e gradiente da medalha**, deixando a interface muito mais limpa.
2. Remover o bloco de anéis concêntricos/emblema central gigantesco (`isLarge ? ... : ...` com radial-gradient) e metadados redundantes de coorte/amostra.
3. Tratar `card.overall == null` (Modo Desafiante / Draft às Cegas):
   - Exibir no medalhão um `?` com estilo enigmático em pedra Hextech.
   - Borda neutra/pedra sombria (`BLIND`), sem vazar o elo real da carta antecipadamente.
4. Manter a legibilidade de: Rota, Bandeira + Nick, Time · Temporada (`T1 · 2023`) e Botão de Pick.
5. Tornar as dimensões mais compactas e equilibradas para visualização limpa de 5 cards na mesma linha.

- [ ] **Step 2: Verificar types e linter**

Run:
- `rtk npx tsc --noEmit` (no frontend)
- `rtk npm run lint` (no frontend)
Expected: 0 erros, 0 avisos

- [ ] **Step 3: Commit**

Run:
```bash
rtk git add frontend/components/manager/PlayerCard.tsx
rtk git commit -m "refactor(manager): despoluir card de jogador e exibir badge misteriosa no draft as cegas"
```

---

### Task 6: Frontend Component — Step-by-Step Series Carousel in MatchResultModal

**Files:**
- Modify: `frontend/components/manager/tournament/MatchResultModal.tsx`

- [ ] **Step 1: Implementar navegação de Carrossel jogo a jogo**

1. Adicionar estado:
   ```typescript
   const [activeTab, setActiveTab] = useState<number>(0); // 0..N-1 para jogos, N para resumo
   ```
2. Parsear `match.games_narrative` (ou fallback seguro extraindo blocos de `match.narrative_log`).
3. Renderizar barra de tabs de passos:
   - `[ Jogo 1 ]`, `[ Jogo 2 ]`, etc., e `[ Resumo da Série ]`.
4. Para o jogo ativo:
   - Header do jogo: Placar de abates, duração da partida e vencedor.
   - 3 Atos narrativos estilizados com cards limpos e ícones temáticos:
     - 🟢 **Early Game (Rotas):** `act.title` e `act.description`
     - 🔵 **Mid Game (Objetivos):** `act.title` e `act.description`
     - 🔴 **Late Game (Decisão):** `act.title` e `act.description`
5. Rodapé com navegação intuitiva:
   - `[← Jogo Anterior]`
   - `[Próximo Jogo →]`
   - No Resumo: `[Avançar no Torneio]`.

- [ ] **Step 2: Verificar types e linter**

Run:
- `rtk npx tsc --noEmit` (no frontend)
- `rtk npm run lint` (no frontend)
Expected: 0 erros, 0 avisos

- [ ] **Step 3: Commit**

Run:
```bash
rtk git add frontend/components/manager/tournament/MatchResultModal.tsx
rtk git commit -m "feat(tournament): transformar modal de resultado em carrossel passo a passo jogo a jogo"
```

---

### Task 7: Frontend Page & Lobby — Difficulty Selector, Runeterra Hero & Clean UI

**Files:**
- Modify: `frontend/app/manager/page.tsx`
- Modify: `frontend/lib/api.ts`

- [ ] **Step 1: Atualizar `api.startRun` para aceitar `difficulty`**

Em `frontend/lib/api.ts`:
```typescript
startRun: (params?: { seed?: number; difficulty?: "normal" | "challenger" }): Promise<Run> =>
  fetchJson<Run>("/runs", {
    method: "POST",
    body: JSON.stringify(params || {}),
  }),
```

- [ ] **Step 2: Adicionar Seletor de Dificuldade e Hero com Backdrop Runeterra**

Em `frontend/app/manager/page.tsx`:
1. Adicionar estado:
   ```typescript
   const [selectedDifficulty, setSelectedDifficulty] = useState<RunDifficulty>("normal");
   ```
2. No Hero do Manager:
   - Adicionar background de imagem:
     ```tsx
     <div className="absolute inset-0 bg-[url('/img/runeterra-landscape.jpg')] bg-cover bg-center opacity-25" />
     <div className="absolute inset-0 bg-gradient-to-b from-lol-stone-950/80 via-lol-stone-950/90 to-lol-stone-950" />
     ```
3. Seletor de 2 Modos:
   - Cards com botões selecionáveis: **Normal** vs **Desafiante (Draft às Cegas)**.
   - Descrições curtas e sucintas.
4. Passar `{ difficulty: selectedDifficulty }` em `handleStartRun()`.
5. Exibir badge discreta de dificuldade na barra superior do draft ativo (`TEMPORADA #X • DESAFIANTE`).
6. Recolher ou compactar o histórico de temporadas anteriores para manter a tela inicial limpa e focada.

- [ ] **Step 3: Verificar types, linter e build do Next.js**

Run:
- `rtk npx tsc --noEmit` (no frontend)
- `rtk npm run lint` (no frontend)
- `rtk npm run build` (no frontend)
Expected: 0 erros

- [ ] **Step 4: Commit**

Run:
```bash
rtk git add frontend/lib/api.ts frontend/app/manager/page.tsx
rtk git commit -m "feat(manager): adicionar seletor de dificuldade, hero com backdrop runeterra e ui despoluida"
```

---

### Task 8: End-to-End System Verification & Regression Suite

**Files:**
- Test suite completa de backend e frontend

- [ ] **Step 1: Executar suite completa de testes de backend**

Run: `rtk python -m pytest` (em `backend/`)
Expected: 450+ PASS, 0 FAIL

- [ ] **Step 2: Executar testes de frontend e validação de build**

Run:
- `node --test tests/lib/tiers.test.mjs tests/lib/flags.test.mjs` (em `frontend/`)
- `rtk npx tsc --noEmit` (em `frontend/`)
- `rtk npm run lint` (em `frontend/`)
Expected: All pass with 0 errors

- [ ] **Step 3: Verificar git status e branch limpa**

Run: `rtk git status`
Expected: Working tree clean, sincronizado e sem débitos técnicos.
