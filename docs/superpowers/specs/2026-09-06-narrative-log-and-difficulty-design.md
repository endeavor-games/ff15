# Design Spec: Narrative Log Detalhado, Sistema de Dificuldades & Clean UI

**Data:** 2026-09-06  
**Status:** Aprovado em Brainstorming  
**Autor:** Antigravity & Ranier Couto  
**Local:** `docs/superpowers/specs/2026-09-06-narrative-log-and-difficulty-design.md`

---

## 1. Visão Geral e Objetivos

O objetivo desta especificação é elevar a qualidade da experiência competitiva e narrativa do **FF15**, abordando três pilares essenciais solicitados pelo usuário:

1. **Narrative Log Detalhado e Envolvente nas Séries (MD3/MD5):**
   - Substituir o texto corrido e acumulado por uma estrutura de **3 atos por Game** (*Early Game*, *Mid Game*, *Late Game*).
   - Apresentar as partidas em um **Carrossel Passo a Passo** no modal de resultados (`[Jogo 1] ➔ [Jogo 2] ➔ [Jogo 3] ➔ [Resumo da Série]`), permitindo acompanhar a reviravolta de cada partida sem poluição visual.

2. **Sistema de Dificuldades (Draft & Simulação):**
   - Introduzir **2 Modos de Jogo**:
     - **Normal (Competitivo Padrão):** Overalls e Elos visíveis; distribuição de raridade equilibrada; simulação padrão.
     - **Desafiante (Hardcore):**
       - **Draft às Cegas Nativo (Estilo 7a0):** O `overall` e o `elo` ficam estritamente ocultos (`overall: null`) durante as 5 rodadas de draft. O jogador escala puramente pelo conhecimento real da rota, pro-player, time e ano. As notas são reveladas na tela de escalação travada (`ROSTER_LOCKED`).
       - **Raridade Punitiva:** Menor chance de rolar cartas de tier alto (Challenger/GM) no draft.
       - **Simulação com Oponentes Reforçados:** Adversários no mata-mata têm maior consistência tática e punem drafts desequilibrados.

3. **Despoluição Visual (Clean UI inspirada em LOLdle e 7a0.com.br):**
   - **Simplificação do `PlayerCard`:** Remoção do grande emblema decorativo central e badges redundantes de coorte/amostra. Foco no essencial: **Rota, Bandeira + Nick, Time · Ano e Medalha de OVR** (ou `?` no modo Desafiante).
   - **Backdrop Atmosférico Runeterra:** Incorporação da imagem `runeterra-landscape.jpg` com overlay escuro suave (`opacity-20`) no hero do lobby do Manager, preservando total legibilidade e estética de cliente oficial de League of Legends.

---

## 2. Arquitetura e Modelos de Dados (Backend)

### 2.1. Estrutura Narrativa por Partida (`GameNarrative`)

No módulo `backend/src/simulation/domain/narrative.py`:

```python
@dataclass(frozen=True)
class GameActNarrative:
    phase: str  # "early" | "mid" | "late"
    title: str  # Ex: "Fase de Rotas & First Blood", "Controle de Objetivos", "Teamfight Decisiva"
    description: str  # Descrição imersiva com nomes de jogadores, lanes e jogadas-chave

@dataclass(frozen=True)
class GameNarrative:
    game_number: int       # 1, 2, 3...
    winner_name: str
    loser_name: str
    duration_min: int      # Ex: 26 a 42 min (calculado com base na disparidade)
    kills_winner: int      # Ex: 18
    kills_loser: int       # Ex: 9
    mvp_handle: str | None # Jogador destaque do game
    acts: list[GameActNarrative]  # Exatamente 3 atos (early, mid, late)
```

No modelo `SimulatedMatch` (`backend/src/simulation/domain/model.py`):
- Campo adicional: `games_narrative: list[GameNarrative] = field(default_factory=list)`
- O campo existente `narrative_log: list[str]` é mantido retrocompatível, contendo um resumo executivo de cada game.

### 2.2. Gerador Dinâmico de 3 Atos

A função `describe_game_acts(...)` em `narrative.py` recebe:
- Os dois times (escalações, overalls por role e entrosamento).
- O vencedor do jogo e o seed/randômico.
- Gera os 3 atos:
  1. **Early Game:** Destaca first blood ou pressão na lane com maior gap de rating (ex: *"Faker conquista o First Blood no meio após gank preciso..."*).
  2. **Mid Game:** Disputa de dragões ou arauto e transição de torres.
  3. **Late Game:** Luta decisiva de Barão / Elder Dragon e push no Nexus pelo time vencedor.

### 2.3. Sistema de Dificuldade no Manager

#### Modelo `Run` (`backend/src/manager/domain/model.py`):
- Novo campo: `difficulty: str = "normal"` (valores permitidos: `"normal"`, `"challenger"`).

#### Pesos de Distribuição de Raridade no Draft (`backend/src/manager/domain/draft.py` & card pool repo):
- **Modo Normal:**
  - Tier Alto (Master, GM, Challenger: OVR >= 71): ~15% a 20%
  - Tier Intermediário (Gold, Plat, Emerald: OVR 41–70): ~55% a 60%
  - Tier Base (Iron, Bronze, Silver: OVR <= 40): ~25%
- **Modo Desafiante:**
  - Tier Alto (OVR >= 71): ~5% (cartas estrelas são raras e valiosas)
  - Tier Intermediário (OVR 41–70): ~65%
  - Tier Base (OVR <= 40): ~30%

#### Serialização com "Draft às Cegas" Nativo:
- No router da API do Manager (`backend/interfaces/api/routers/manager.py`):
  - Ao serializar `CardOut`:
    - Se `run.difficulty == "challenger"` e `run.status == RunStatus.DRAFTING`:
      - `CardOut.overall = None`
      - `CardOut.cohort_size = 0`
    - Quando `run.status != RunStatus.DRAFTING` (ex: `ROSTER_LOCKED`, `TOURNAMENT_GROUPS`, etc.):
      - `CardOut.overall` é exposto normalmente com a nota real!

#### Simulação com Oponentes Punitivos:
- No `tournament_simulator.py` / `engine.py`:
  - No modo `"challenger"`, a IA adversária no mata-mata recebe consistência elevada (menor desvio padrão estocástico a favor de zebras do jogador), punindo quintetos sem sinergia ou com lanes fracas.

---

## 3. Interface e Experiência do Usuário (Frontend)

### 3.1. Seletor de Dificuldade no Lobby (`frontend/app/manager/page.tsx`)
- Card seletor direto e elegante com 2 botões de rádio/cards:
  - **Normal:** Ícone de escudo azul/dourado. *"Experiência balanceada. Notas de Overall visíveis e distribuição clássica."*
  - **Desafiante:** Ícone de elo Desafiante ciano/dourado. *"Draft às Cegas (overalls ocultos até travar o time), cartas lendárias escassas e IA implacável."*
- Ao disparar `api.startRun({ difficulty })`, o backend inicializa a temporada com a dificuldade configurada.
- Badge discreta no cabeçalho da run: `NORMAL` ou `DESAFIANTE`.

### 3.2. Background Runeterra no Hero
- Imagem: `/img/runeterra-landscape.jpg` integrada no Hero do Manager Lobby (`frontend/app/manager/page.tsx`).
- Estilo: `bg-cover bg-center` com overlay escuro `bg-lol-stone-950/80 backdrop-blur-[1px]` e vinheta dourada sutil nas bordas, garantindo 100% de legibilidade para o título e botões.

### 3.3. Clean UI no `PlayerCard.tsx`
- **O que sai:**
  - O emblema central gigante com círculos concêntricos e aura.
  - As tags/labels textuais explícitas de elo (ex: badge com texto `"DESAFIANTE"` ou `"MESTRE"`), que poluem o cabeçalho. A identidade do elo é comunicada com muito mais elegância pelas **bordas, brilhos temáticos (`tier.cardBorder`, `tier.cardGlow`) e gradiente da medalha**, deixando a UI limpa e moderna.
  - Textos de amostra/cohort secundários.
  - Excesso de filigranas sobrepostas.
- **O que fica (Foco no Essencial):**
  - **Topo:** Badge de Rota (`[MID]`) à esquerda; Medalha de OVR à direita (com valor numérico ou `?` misterioso se `overall === null`).
  - **Identidade do Elo:** Expressa puramente pelas cores e brilhos das bordas da carta, sem textos redundantes. No modo Desafiante às Cegas, a borda e medalha usam o tom neutro/pedra enigmático (`BLIND`), sem entregar o elo antecipadamente.
  - **Centro:** Bandeira emoji de nacionalidade + Nick do jogador em destaque (Cinzel Bold), com Time e Temporada logo abaixo (`T1 · 2023`).
  - **Base:** Botão de seleção Hextech direto e limpo.
  - **Responsividade:** Cards mais compactos e leves, cabendo os 5 na mão sem necessidade de scroll horizontal forçado no desktop.

### 3.4. Carrossel Passo a Passo no `MatchResultModal.tsx`
- **Estado do Modal:**
  - `activeGameIndex: number` (0 a N-1).
- **Abas Superiores:**
  - Indicadores clicáveis: `[ Jogo 1 ]`, `[ Jogo 2 ]`, `[ Jogo 3 ]`, `[ Resumo da Série ]`.
  - Placar consolidado no cabeçalho (ex: `Seu Time 2 - 1 T1`).
- **Card do Jogo Ativo:**
  - Placar de abates (`18 - 11`) e duração (`31 min`).
  - Lista dos **3 Atos**:
    - 🟢 **Fase de Rotas:** First blood e controle de lanes.
    - 🔵 **Objetivos:** Dragões e Arauto.
    - 🔴 **Desfecho:** Luta de Barão e GG.
- **Navegação:**
  - Botão `[← Jogo Anterior]` (desabilitado no Jogo 1).
  - Botão `[Próximo Jogo →]` (avança para o próximo jogo ou para o resumo final).
  - No resumo final: Botão principal `[Continuar no Torneio]`.

---

## 4. Tipagem e Contratos Frontend (`lib/types.ts`)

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

export interface SimulatedMatch {
  // campos existentes...
  games_narrative?: GameNarrative[];
}

export interface Card {
  player_season_id: number;
  handle: string;
  role: Role;
  overall?: number | null; // pode ser nulo durante o draft às cegas
  cohort_size: number;
  team_name: string;
  season_year: number;
  season_split: string;
  region_code: string;
  country?: string | null;
}
```

---

## 5. Estratégia de Testes e Validação (TDD)

1. **Backend:**
   - `test_narrative.py`: Validar geração de `GameNarrative` com 3 atos e duração crível.
   - `test_draft_service.py`: Validar inicialização de run com `difficulty="challenger"` e pesos de raridade.
   - `test_manager_api.py`: Validar que em run `challenger` no status `DRAFTING`, `overall` é retornado como `None`, e ao travar (`ROSTER_LOCKED`), o `overall` é retornado preenchido.
   - `test_tournament_simulator.py`: Validar simulação e propagação de `games_narrative` para `SimulatedMatch`.
2. **Frontend:**
   - `tiers.test.mjs`: Validar comportamento de `getRankedTier(null)` retornando placeholder `BLIND`.
   - `MatchResultModal`: Validar navegação de jogos (1 a N) no carrossel.
   - Typecheck (`rtk npx tsc --noEmit`) e Linter (`rtk npm run lint`).
   - Suite completa de 450+ testes de backend passando (`rtk python -m pytest`).
