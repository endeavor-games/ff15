# Reformulação Visual Hextech & Identidade League of Legends Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Transformar a interface visual do FF15 em uma experiência fiel ao cliente e estética oficial do League of Legends, implementando o sistema unificado dos 9 Elos (Ferro a Desafiante) por Overall (0-100), redesenhando o PlayerCard no estilo híbrido (Loading Screen + TCG), refinando a barra de navegação global com as rotas oficiais e integrando os badges de tier nos componentes de torneio.

**Architecture:** Módulo central de elos (`frontend/lib/tiers.ts`) e bandeiras de países (`frontend/lib/flags.ts`) consumidos de forma desacoplada por `PlayerCard.tsx`, `NavBar.tsx` e componentes de torneio. No backend, extensão aditiva no `Card` (`country`) a partir da tabela `Player.country` existente do ETL E3a para viabilizar nacionalidades reais nos cards.

**Tech Stack:** Next.js 15 (App Router), React 19, Tailwind CSS 3.4, TypeScript 5.6, Python 3.12 / FastAPI / SQLAlchemy, Node 24 Native Test Runner (`node --test`), Pytest.

---

### Task 1: Core Domain Utilities — Ranked Tiers & Flags

**Files:**
- Create: `frontend/lib/tiers.ts`
- Create: `frontend/lib/flags.ts`
- Create: `frontend/tests/lib/tiers.test.mjs`
- Create: `frontend/tests/lib/flags.test.mjs`

- [ ] **Step 1: Escrever teste unitário para os 9 tiers de elo e bandeiras**

Crie `frontend/tests/lib/tiers.test.mjs`:
```javascript
import test from "node:test";
import assert from "node:assert/strict";
import { getRankedTier } from "../../lib/tiers.ts";

test("getRankedTier mapeia corretamente os 9 elos por faixa de overall", () => {
  // Ferro: 0-20
  assert.equal(getRankedTier(0).id, "IRON");
  assert.equal(getRankedTier(20).id, "IRON");

  // Bronze: 21-30
  assert.equal(getRankedTier(21).id, "BRONZE");
  assert.equal(getRankedTier(30).id, "BRONZE");

  // Prata: 31-40
  assert.equal(getRankedTier(31).id, "SILVER");
  assert.equal(getRankedTier(40).id, "SILVER");

  // Ouro: 41-50
  assert.equal(getRankedTier(41).id, "GOLD");
  assert.equal(getRankedTier(50).id, "GOLD");

  // Platina: 51-60
  assert.equal(getRankedTier(51).id, "PLATINUM");
  assert.equal(getRankedTier(60).id, "PLATINUM");

  // Esmeralda: 61-70
  assert.equal(getRankedTier(61).id, "EMERALD");
  assert.equal(getRankedTier(70).id, "EMERALD");

  // Mestre: 71-80
  assert.equal(getRankedTier(71).id, "MASTER");
  assert.equal(getRankedTier(80).id, "MASTER");

  // Grandmaster: 81-90
  assert.equal(getRankedTier(81).id, "GRANDMASTER");
  assert.equal(getRankedTier(90).id, "GRANDMASTER");

  // Challenger: 91-100
  assert.equal(getRankedTier(91).id, "CHALLENGER");
  assert.equal(getRankedTier(100).id, "CHALLENGER");
});

test("getRankedTier lida com limites e valores decimais/arredondados", () => {
  assert.equal(getRankedTier(-5).id, "IRON");
  assert.equal(getRankedTier(105).id, "CHALLENGER");
  assert.equal(getRankedTier(70.4).id, "EMERALD");
  assert.equal(getRankedTier(70.6).id, "MASTER");
});
```

Crie `frontend/tests/lib/flags.test.mjs`:
```javascript
import test from "node:test";
import assert from "node:assert/strict";
import { getCountryFlag } from "../../lib/flags.ts";

test("getCountryFlag mapeia países e códigos para emojis", () => {
  assert.equal(getCountryFlag("South Korea"), "🇰🇷");
  assert.equal(getCountryFlag("KR"), "🇰🇷");
  assert.equal(getCountryFlag("Brazil"), "🇧🇷");
  assert.equal(getCountryFlag("BR"), "🇧🇷");
  assert.equal(getCountryFlag("China"), "🇨🇳");
  assert.equal(getCountryFlag("CN"), "🇨🇳");
  assert.equal(getCountryFlag("United States"), "🇺🇸");
  assert.equal(getCountryFlag("US"), "🇺🇸");
});

test("getCountryFlag lida com nulo ou desconhecido", () => {
  assert.equal(getCountryFlag(null), "🌐");
  assert.equal(getCountryFlag(undefined), "🌐");
  assert.equal(getCountryFlag("Atlantis"), "🌐");
});
```

- [ ] **Step 2: Rodar o teste para verificar que falha**

Run: `node --test tests/lib/tiers.test.mjs tests/lib/flags.test.mjs` (em `frontend/`)  
Expected: FAIL com módulo não encontrado.

- [ ] **Step 3: Implementar `frontend/lib/tiers.ts` e `frontend/lib/flags.ts`**

Crie `frontend/lib/tiers.ts`:
```typescript
export type RankedTierId =
  | "IRON"
  | "BRONZE"
  | "SILVER"
  | "GOLD"
  | "PLATINUM"
  | "EMERALD"
  | "MASTER"
  | "GRANDMASTER"
  | "CHALLENGER";

export interface RankedTierConfig {
  id: RankedTierId;
  label: string;
  minOverall: number;
  maxOverall: number;
  color: string;
  badgeBg: string;
  badgeText: string;
  badgeBorder: string;
  cardBorder: string;
  cardGlow: string;
  medalBg: string;
  medalText: string;
}

export const RANKED_TIERS: Record<RankedTierId, RankedTierConfig> = {
  IRON: {
    id: "IRON",
    label: "Ferro",
    minOverall: 0,
    maxOverall: 20,
    color: "#5b5a56",
    badgeBg: "bg-[#252525]",
    badgeText: "text-[#a19f99]",
    badgeBorder: "border-[#5b5a56]",
    cardBorder: "border-[#5b5a56]/80",
    cardGlow: "shadow-[0_0_12px_rgba(91,90,86,0.25)]",
    medalBg: "from-[#383734] via-[#222120] to-[#141413]",
    medalText: "text-[#a19f99]",
  },
  BRONZE: {
    id: "BRONZE",
    label: "Bronze",
    minOverall: 21,
    maxOverall: 30,
    color: "#8c513a",
    badgeBg: "bg-[#331c14]",
    badgeText: "text-[#cd7d5d]",
    badgeBorder: "border-[#8c513a]",
    cardBorder: "border-[#8c513a]/80",
    cardGlow: "shadow-[0_0_12px_rgba(140,81,58,0.3)]",
    medalBg: "from-[#8c513a] via-[#593222] to-[#26140c]",
    medalText: "text-[#fed7aa]",
  },
  SILVER: {
    id: "SILVER",
    label: "Prata",
    minOverall: 31,
    maxOverall: 40,
    color: "#80919c",
    badgeBg: "bg-[#1e272e]",
    badgeText: "text-[#b8c7d1]",
    badgeBorder: "border-[#80919c]",
    cardBorder: "border-[#80919c]/80",
    cardGlow: "shadow-[0_0_12px_rgba(128,145,156,0.3)]",
    medalBg: "from-[#80919c] via-[#485460] to-[#1e272e]",
    medalText: "text-[#f1f2f6]",
  },
  GOLD: {
    id: "GOLD",
    label: "Ouro",
    minOverall: 41,
    maxOverall: 50,
    color: "#c8aa6e",
    badgeBg: "bg-[#2a200e]",
    badgeText: "text-[#f0e6d2]",
    badgeBorder: "border-[#c8aa6e]",
    cardBorder: "border-[#c8aa6e]",
    cardGlow: "shadow-[0_0_15px_rgba(200,170,110,0.35)]",
    medalBg: "from-[#f0e6d2] via-[#c8aa6e] to-[#785a28]",
    medalText: "text-[#010a13]",
  },
  PLATINUM: {
    id: "PLATINUM",
    label: "Platina",
    minOverall: 51,
    maxOverall: 60,
    color: "#4e9996",
    badgeBg: "bg-[#0d2a29]",
    badgeText: "text-[#80f5ec]",
    badgeBorder: "border-[#4e9996]",
    cardBorder: "border-[#4e9996]",
    cardGlow: "shadow-[0_0_15px_rgba(78,153,150,0.35)]",
    medalBg: "from-[#80f5ec] via-[#4e9996] to-[#164e4c]",
    medalText: "text-[#010a13]",
  },
  EMERALD: {
    id: "EMERALD",
    label: "Esmeralda",
    minOverall: 61,
    maxOverall: 70,
    color: "#10b981",
    badgeBg: "bg-[#064e3b]/80",
    badgeText: "text-[#6ee7b7]",
    badgeBorder: "border-[#10b981]",
    cardBorder: "border-[#10b981]",
    cardGlow: "shadow-[0_0_16px_rgba(16,185,129,0.4)]",
    medalBg: "from-[#6ee7b7] via-[#10b981] to-[#064e3b]",
    medalText: "text-[#010a13]",
  },
  MASTER: {
    id: "MASTER",
    label: "Mestre",
    minOverall: 71,
    maxOverall: 80,
    color: "#9d4edd",
    badgeBg: "bg-[#3c096c]/80",
    badgeText: "text-[#d8b4fe]",
    badgeBorder: "border-[#9d4edd]",
    cardBorder: "border-[#9d4edd]",
    cardGlow: "shadow-[0_0_18px_rgba(157,78,221,0.45)]",
    medalBg: "from-[#e0aaff] via-[#9d4edd] to-[#3c096c]",
    medalText: "text-[#ffffff]",
  },
  GRANDMASTER: {
    id: "GRANDMASTER",
    label: "Grão-Mestre",
    minOverall: 81,
    maxOverall: 90,
    color: "#e63946",
    badgeBg: "bg-[#540b0e]/80",
    badgeText: "text-[#fca5a5]",
    badgeBorder: "border-[#e63946]",
    cardBorder: "border-[#e63946]",
    cardGlow: "shadow-[0_0_20px_rgba(230,57,70,0.5)]",
    medalBg: "from-[#fca5a5] via-[#e63946] to-[#540b0e]",
    medalText: "text-[#ffffff]",
  },
  CHALLENGER: {
    id: "CHALLENGER",
    label: "Desafiante",
    minOverall: 91,
    maxOverall: 100,
    color: "#0ac8b9",
    badgeBg: "bg-gradient-to-r from-[#0ac8b9]/30 to-[#f0e6d2]/30",
    badgeText: "text-[#f0e6d2]",
    badgeBorder: "border-[#f0e6d2]",
    cardBorder: "border-[#f0e6d2]",
    cardGlow: "shadow-[0_0_24px_rgba(10,200,185,0.6),inset_0_0_12px_rgba(240,230,210,0.3)]",
    medalBg: "from-[#f0e6d2] via-[#0ac8b9] to-[#042838]",
    medalText: "text-[#010a13]",
  },
};

export function getRankedTier(overall: number): RankedTierConfig {
  const rounded = Math.round(overall);
  if (rounded <= 20) return RANKED_TIERS.IRON;
  if (rounded <= 30) return RANKED_TIERS.BRONZE;
  if (rounded <= 40) return RANKED_TIERS.SILVER;
  if (rounded <= 50) return RANKED_TIERS.GOLD;
  if (rounded <= 60) return RANKED_TIERS.PLATINUM;
  if (rounded <= 70) return RANKED_TIERS.EMERALD;
  if (rounded <= 80) return RANKED_TIERS.MASTER;
  if (rounded <= 90) return RANKED_TIERS.GRANDMASTER;
  return RANKED_TIERS.CHALLENGER;
}
```

Crie `frontend/lib/flags.ts`:
```typescript
const COUNTRY_FLAGS: Record<string, string> = {
  // Ásia / LCK / LPL / PCS
  KR: "🇰🇷",
  "South Korea": "🇰🇷",
  Korea: "🇰🇷",
  CN: "🇨🇳",
  China: "🇨🇳",
  TW: "🇹🇼",
  Taiwan: "🇹🇼",
  HK: "🇭🇰",
  "Hong Kong": "🇭🇰",
  JP: "🇯🇵",
  Japan: "🇯🇵",
  VN: "🇻🇳",
  Vietnam: "🇻🇳",

  // Américas / LCS / CBLOL / LLA
  BR: "🇧🇷",
  Brazil: "🇧🇷",
  US: "🇺🇸",
  USA: "🇺🇸",
  "United States": "🇺🇸",
  CA: "🇨🇦",
  Canada: "🇨🇦",
  AR: "🇦🇷",
  Argentina: "🇦🇷",
  CL: "🇨🇱",
  Chile: "🇨🇱",
  MX: "🇲🇽",
  Mexico: "🇲🇽",

  // Europa / LEC
  DK: "🇩🇰",
  Denmark: "🇩🇰",
  DE: "🇩🇪",
  Germany: "🇩🇪",
  FR: "🇫🇷",
  France: "🇫🇷",
  ES: "🇪🇸",
  Spain: "🇪🇸",
  SE: "🇸🇪",
  Sweden: "🇸🇪",
  PL: "🇵🇱",
  Poland: "🇵🇱",
  GB: "🇬🇧",
  UK: "🇬🇧",
  "United Kingdom": "🇬🇧",
  TR: "🇹🇷",
  Turkey: "🇹🇷",
  AU: "🇦🇺",
  Australia: "🇦🇺",
};

export function getCountryFlag(country: string | null | undefined): string {
  if (!country) return "🌐";
  const trimmed = country.trim();
  return COUNTRY_FLAGS[trimmed] || "🌐";
}
```

- [ ] **Step 4: Rodar o teste para verificar aprovação**

Run: `node --test tests/lib/tiers.test.mjs tests/lib/flags.test.mjs` (em `frontend/`)  
Expected: PASS (todas as asserções passam).

- [ ] **Step 5: Commit**

```bash
rtk git add frontend/lib/tiers.ts frontend/lib/flags.ts frontend/tests/lib/tiers.test.mjs frontend/tests/lib/flags.test.mjs
rtk git commit -m "feat(frontend): adicionar sistema unificado dos 9 elos e mapeador de bandeiras"
```

---

### Task 2: Backend Card Data Enrichment — Pass Country in Card Serializer

**Files:**
- Modify: `backend/src/manager/application/ports.py`
- Modify: `backend/src/manager/infrastructure/sqlalchemy/card_pool_repo.py`
- Modify: `frontend/lib/types.ts`
- Modify / Test: `backend/tests/manager/infrastructure/test_card_pool_repo.py` (ou teste correspondente)

- [ ] **Step 1: Escrever teste no backend garantindo que `cards_by_ids` retorna `country`**

Em `backend/tests/manager/infrastructure/test_card_pool_repo.py`:
Verificar se o objeto `Card` possui o campo `country` populado com a nacionalidade do jogador (`Player.country`).

- [ ] **Step 2: Rodar o teste para verificar falha**

Run: `rtk python -m pytest backend/tests/manager/infrastructure/test_card_pool_repo.py` (se existir)  
Expected: FAIL com TypeError ou AttributeError.

- [ ] **Step 3: Adicionar `country` a `Card` e `SqlAlchemyCardPoolRepo.cards_by_ids`**

Em `backend/src/manager/application/ports.py`:
```python
@dataclass(frozen=True)
class Card:
    player_season_id: int
    handle: str
    role: Role
    overall: float
    cohort_size: int
    team_name: str
    season_year: int
    season_split: str
    region_code: str
    country: str | None = None
```

Em `backend/src/manager/infrastructure/sqlalchemy/card_pool_repo.py`:
Incluir `Player.country` na query `cards_by_ids`:
```python
stmt = (
    select(
        PlayerSeasonProfile.id,
        Player.handle,
        PlayerSeasonProfile.role,
        PlayerSeasonOverall.overall,
        PlayerSeasonOverall.cohort_size,
        Team.name,
        Season.year,
        Season.split_name,
        Region.code,
        Player.country,
    )
    ...
)
```
E instanciar `Card` repassando `country=r[9]`.

Em `frontend/lib/types.ts`:
Adicionar `country?: string | null;` à interface `Card`.

- [ ] **Step 4: Rodar suíte de testes backend**

Run: `rtk python -m pytest backend/tests/manager/`  
Expected: PASS sem erros.

- [ ] **Step 5: Commit**

```bash
rtk git add backend/src/manager/application/ports.py backend/src/manager/infrastructure/sqlalchemy/card_pool_repo.py frontend/lib/types.ts
rtk git commit -m "feat(manager): enriquecer cards com nacionalidade do jogador vinda do banco"
```

---

### Task 3: Global Styles & NavBar LoL Client

**Files:**
- Modify: `frontend/app/globals.css`
- Modify: `frontend/components/NavBar.tsx`

- [ ] **Step 1: Adicionar estilos e classes de chanfro e filigrana em `globals.css`**

Em `frontend/app/globals.css`, garantir classes para:
- Molduras e cantos chanfrados com acentos LoL.
- Efeitos luminosos de hover para abas do cliente.
- Sombras e gradientes de fundo metálico.

- [ ] **Step 2: Atualizar `NavBar.tsx` com as abas completas e sem o indicador de API**

Em `frontend/components/NavBar.tsx`:
1. Remover o estado `apiStatus`, seu `useEffect` e o elemento `<div role="status">` do cabeçalho.
2. Atualizar `NAV_ITEMS` com as 3 abas principais:
```typescript
const NAV_ITEMS: NavItem[] = [
  { name: "Modo Manager", sublabel: "Draft no Rift", href: "/manager" },
  { name: "Simulador Rápido", sublabel: "Custom", href: "/simulation" },
  { name: "Ligas Oficiais", sublabel: "Temporada", href: "/leagues" },
];
```
3. Estilizar as abas no formato oficial do cliente LoL:
   - Fundo `bg-lol-stone-900/95` com borda superior `border-t-2 border-lol-gold-400` e borda inferior sutil `border-b border-lol-gold-500/30`.
   - Abas ativas com gradiente vertical dourado translúcido, borda destacada e sombra suave.

- [ ] **Step 3: Verificar integridade de compilação do TypeScript e Lint**

Run: `rtk npx tsc --noEmit` (em `frontend/`)  
Run: `rtk npm run lint` (em `frontend/`)  
Expected: 0 erros, saída limpa.

- [ ] **Step 4: Commit**

```bash
rtk git add frontend/app/globals.css frontend/components/NavBar.tsx
rtk git commit -m "feat(ui): remodelar navbar no estilo lol client com links das ligas e simulador"
```

---

### Task 4: PlayerCard Híbrido (Loading Screen + TCG Tático)

**Files:**
- Modify: `frontend/components/manager/PlayerCard.tsx`

- [ ] **Step 1: Refatorar `PlayerCard.tsx` com o sistema dos 9 elos, bandeira e medalhão**

Em `frontend/components/manager/PlayerCard.tsx`:
1. Importar `getRankedTier` de `@/lib/tiers` e `getCountryFlag` de `@/lib/flags`.
2. Substituir `getCardTier` ("legendary", "rare", "common") pelo novo `getRankedTier(card.overall)`.
3. Adicionar:
   - Medalhão chanfrado com o Overall no canto superior direito (`tier.medalBg`, `tier.medalText`).
   - Tag do Elo com nome oficial em português (ex: `DESAFIANTE`, `ESMERALDA`, `MESTRE`).
   - Bandeira do país (`getCountryFlag(card.country)`) ao lado do nome do jogador.
   - Cantos filigranados LoL (`.lol-corner-tl`, `.lol-corner-tr`, `.lol-corner-bl`, `.lol-corner-br`).
   - Borda e sombra de glow dinâmicos (`tier.cardBorder`, `tier.cardGlow`).
   - Dados táticos refinados: Time, Ano, Split, Região e tamanho do Cohort.
4. Preservar suporte total aos 3 tamanhos (`compact`, `normal`, `large`), estados de hover, pick e disabled.

- [ ] **Step 2: Verificar integridade de compilação do TypeScript e Lint**

Run: `rtk npx tsc --noEmit` (em `frontend/`)  
Run: `rtk npm run lint` (em `frontend/`)  
Expected: 0 erros, tipagem 100% estrita.

- [ ] **Step 3: Commit**

```bash
rtk git add frontend/components/manager/PlayerCard.tsx
rtk git commit -m "feat(manager): refatorar card de jogador com estilo hibrido lol e 9 tiers de elo"
```

---

### Task 5: LoL Ranked Tiers nos Componentes de Torneio (Grupos, Chaveamento e Modal)

**Files:**
- Modify: `frontend/components/manager/tournament/GroupStageView.tsx`
- Modify: `frontend/components/manager/tournament/TournamentBracketView.tsx`
- Modify: `frontend/components/manager/tournament/MatchResultModal.tsx`

- [ ] **Step 1: Integrar `getRankedTier` na tabela e cards da Fase de Grupos**

Em `frontend/components/manager/tournament/GroupStageView.tsx`:
- Importar `getRankedTier` de `@/lib/tiers`.
- Utilizar `tier.badgeBorder`, `tier.badgeBg` e `tier.badgeText` nos badges de Overall dos times (ex: `OVR 82` com estilo de Grão-Mestre).

- [ ] **Step 2: Integrar `getRankedTier` na Chave de Playoffs**

Em `frontend/components/manager/tournament/TournamentBracketView.tsx`:
- Importar `getRankedTier` de `@/lib/tiers`.
- Renderizar os badges de Overall de cada time na chave com a cor e moldura do elo respectivo.

- [ ] **Step 3: Integrar `getRankedTier` no Modal de Resultado do Confronto**

Em `frontend/components/manager/tournament/MatchResultModal.tsx`:
- Importar `getRankedTier` de `@/lib/tiers`.
- Estilizar o cabeçalho comparativo dos dois times com os badges dos seus elos.

- [ ] **Step 4: Verificar integridade de compilação do TypeScript e Lint**

Run: `rtk npx tsc --noEmit` (em `frontend/`)  
Run: `rtk npm run lint` (em `frontend/`)  
Expected: 0 erros, compilação bem-sucedida.

- [ ] **Step 5: Commit**

```bash
rtk git add frontend/components/manager/tournament/
rtk git commit -m "feat(tournament): aplicar cores e badges dos 9 elos nos componentes do mundial"
```

---

### Task 6: Validação Final, Build e Testes Globais

**Files:**
- Modify (se necessário): documentação em `docs/BACKLOG.md` e `docs/TECH_DEBT.md`

- [ ] **Step 1: Rodar os testes unitários do frontend**

Run: `node --test tests/lib/tiers.test.mjs tests/lib/flags.test.mjs` (em `frontend/`)  
Expected: PASS.

- [ ] **Step 2: Rodar o build completo do Next.js**

Run: `rtk npm run build` (em `frontend/`)  
Expected: Build do Next.js 15 compilado com sucesso, páginas estáticas e dinâmicas geradas sem erros.

- [ ] **Step 3: Rodar a suíte completa de testes do backend**

Run: `rtk python -m pytest` (em `backend/`)  
Expected: 422+ testes passando sem falhas.

- [ ] **Step 4: Atualizar `docs/BACKLOG.md` e `docs/TECH_DEBT.md` com os itens de UI concluídos**

Registrar no histórico e na fila que a reformulação visual Hextech, os 9 elos por Overall, as bandeiras de país e a nova navegação foram implementados.

- [ ] **Step 5: Commit final de encerramento**

```bash
rtk git add docs/BACKLOG.md docs/TECH_DEBT.md
rtk git commit -m "docs: atualizar backlog e debitos com a entrega da reformulacao visual hextech"
```
