# FF15 — Design Spec: Reformulação Visual Hextech & Identidade League of Legends

**Data:** 2026-09-05  
**Status:** Aprovado para Implementação  
**Contexto:** Sub-projeto de Frontend & UI / Evolução de Design System LoL  

---

## 1. Visão Geral & Motivação

O FF15 possui toda a orquestração do Modo Manager, Draft por Rodadas, Torneio Mundial dos Campeões, Simulador Rápido e Simulação de Ligas Oficiais operando no backend e frontend. No entanto, a camada visual de apresentação ainda utilizava estilos genéricos, bordas simplificadas de 3 tiers (`legendary`, `rare`, `common`) e uma barra de navegação que omitia páginas já funcionais (`/simulation` e `/leagues`).

Este design spec estabelece a padronização visual fiel ao **League of Legends Client & Universo Runeterra**, incorporando referências consolidadas da comunidade (`hextech-css`, `Ui.League`, `LOLdle`):
1. **Sistema dos 9 Elos Oficiais do LoL** por faixa de Overall (Ferro a Desafiante).
2. **PlayerCard Híbrido** unindo a silhueta das molduras de carregamento (Loading Screen) com medalhão tático de TCG.
3. **Identidade Hextech & Botões Chanfrados** com filigrana dourada e runic glow.
4. **Navegação Global Unificada** com abas do cliente conectando todas as rotas do projeto.
5. **Remoção de Elementos Técnicos Invasivos** (indicador de API online/offline).

---

## 2. Sistema Unificado dos 9 Elos (Ranked Tiers)

O sistema de Overall (0 a 100) do FF15 é mapeado diretamente para as 9 ligas ranqueadas oficiais do League of Legends. Um novo módulo centralizado [`frontend/lib/tiers.ts`](file:///C:/Users/Ranier%20Couto/Desktop/projects/personal/ff15/frontend/lib/tiers.ts) fornecerá toda a lógica de derivação e classes visuais:

| Tier | Faixa de Overall | Nome em Português | Cor Primária / Hex | Descrição Visual |
|---|---|---|---|---|
| **IRON** | `0 – 20` | Ferro | `#5b5a56` | Aço rústico escuro, textura áspera e fosca |
| **BRONZE** | `21 – 30` | Bronze | `#8c513a` | Cobre metálico avermelhado e terroso |
| **SILVER** | `31 – 40` | Prata | `#80919c` | Prata metálica polida e aço cinzento |
| **GOLD** | `41 – 50` | Ouro | `#c8aa6e` | Dourado nobre clássico com filigrana fina |
| **PLATINUM** | `51 – 60` | Platina | `#4e9996` | Turquesa / ciano metálico com brilho sutil |
| **EMERALD** | `61 – 70` | Esmeralda | `#10b981` | Verde esmeralda vivo com runas luminosas |
| **MASTER** | `71 – 80` | Mestre | `#9d4edd` | Ametista e roxo imperial com aura cintilante |
| **GRANDMASTER** | `81 – 90` | Grão-Mestre | `#e63946` | Rubi / carmesim chamejante com glow escarlate |
| **CHALLENGER** | `91 – 100` | Desafiante | `#0ac8b9` / `#f0e6d2` | Dourado celestial com azul hextech radiante |

### Interface Técnica do Tier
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
```

---

## 3. PlayerCard Híbrido (Loading Screen + TCG Tático)

O componente [`frontend/components/manager/PlayerCard.tsx`](file:///C:/Users/Ranier%20Couto/Desktop/projects/personal/ff15/frontend/components/manager/PlayerCard.tsx) será reestruturado:

### Estrutura Anatômica do Card
1. **Moldura Chanfrada Externa:**
   - Borda metálica de 2px com a cor correspondente ao tier do jogador.
   - Sombra e glow exterior (`cardGlow`) coerentes com o elo (ex: glow esmeralda para 61-70, glow roxo imperial para 71-80, aura dourada/celestial para 91-100).
   - Cantos filigranados com acentos LoL (`.lol-corner-tl`, `.lol-corner-tr`, etc.).
2. **Medalhão de Overall (Canto Superior Direito):**
   - Círculo chanfrado de 42px com gradiente metálico e relevo 3D.
   - Valor numérico inteiro arredondado (ex: `96`), com tipografia de alto contraste e legibilidade imediata.
3. **Identidade do Invocador / Pro Player:**
   - Role Icon SVG com gema de fundo.
   - Handle em destaque (`font-cinzel`, uppercase).
   - Bandeira do país de origem com helper [`frontend/lib/flags.ts`](file:///C:/Users/Ranier%20Couto/Desktop/projects/personal/ff15/frontend/lib/flags.ts) convertendo nomes/códigos de país (ex: `KR` / `South Korea` → `🇰🇷`, `BR` / `Brazil` → `🇧🇷`, etc.).
   - Tag de time e ano da temporada (ex: `T1 • 2023 Spring`).
4. **Área de Arte / Emblema Central:**
   - Fundo radial com iluminação temática da lane (Topo, Selva, Meio, Atirador, Suporte).
   - Emblema central do papel com gema rúnica do tier de elo.
5. **Rodapé Tático:**
   - Badges compactos com a região competitiva (LCK, LPL, LEC, CBLOL, etc.) e o tamanho da amostra (Cohort).
   - Botão de Ação Hextech (ex: "ESCOLHER") com estado selecionado e desabilitado.

---

## 4. Design System Hextech & Estilos Globais

Em [`frontend/app/globals.css`](file:///C:/Users/Ranier%20Couto/Desktop/projects/personal/ff15/frontend/app/globals.css):
* **Botões Hextech Chanfrados:**
  - `.lol-btn-primary`: Fundo escuro texturizado, borda dourada `#c8aa6e`, cantos cortados, hover brilhante.
  - `.lol-btn-gold`: Gradiente dourado nobre, texto escuro, brilho resplandecente.
  - `.lol-btn-cyan`: Gradiente magia hextech azul/ciano `#0ac8b9`.
* **Adornos Filigranados:**
  - Classes utilitárias `.lol-corner-*` para aplicar acentos metálicos dourados nos cantos de cartões e modais.
* **Scrollbars e Superfícies:**
  - Scrollbars personalizadas douradas e fundo `#010a13` (Abissal LoL).

---

## 5. Navegação Global ([`NavBar.tsx`](file:///C:/Users/Ranier%20Couto/Desktop/projects/personal/ff15/frontend/components/NavBar.tsx))

* **Remoção:** Exclusão do indicador de status da API ("API Online / Offline") para manter foco estético no jogo.
* **Rotas Oficiais Expostas:**
  1. **Modo Manager** (`/manager`) — Draft tático de 5 rodadas e Mundial dos Campeões.
  2. **Simulador Rápido** (`/simulation`) — Confronto direto entre 2 times com narrativa de jogo.
  3. **Ligas Oficiais** (`/leagues`) — Tabela de classificação, fase de grupos e playoffs de torneios completos.
* **Design das Abas:**
  - Visual de abas do cliente LoL: borda superior dourada, abas com efeito de iluminação no estado ativo, tipografia `Cinzel` e hover suave.

---

## 6. Integração nos Componentes de Torneio

Os componentes do Mundial do Manager consumiriam o novo sistema de elos:
* [`frontend/components/manager/tournament/GroupStageView.tsx`](file:///C:/Users/Ranier%20Couto/Desktop/projects/personal/ff15/frontend/components/manager/tournament/GroupStageView.tsx):
  - Badges de Overall dos times estilizados com a cor do Elo (ex: time 82 OVR recebe cor e borda de Grão-Mestre).
* [`frontend/components/manager/tournament/TournamentBracketView.tsx`](file:///C:/Users/Ranier%20Couto/Desktop/projects/personal/ff15/frontend/components/manager/tournament/TournamentBracketView.tsx):
  - Cards do chaveamento de playoffs exibindo o badge do Elo do time.
* [`frontend/components/manager/tournament/MatchResultModal.tsx`](file:///C:/Users/Ranier%20Couto/Desktop/projects/personal/ff15/frontend/components/manager/tournament/MatchResultModal.tsx):
  - Cabeçalho do confronto pré/pós-jogo destacando os tiers e sinergia de cada equipe.

---

## 7. Estratégia de Testes e Validação

1. **Testes Unitários:**
   - Criar `frontend/tests/lib/tiers.test.ts` validando o enquadramento de todos os valores de Overall (0 a 100) nos 9 tiers, incluindo valores limítrofes (20, 21, 30, 31, etc.) e valores fora da faixa (< 0 e > 100).
   - Criar `frontend/tests/lib/flags.test.ts` validando o mapeamento correto de países e códigos para seus respectivos emojis e fallbacks.
2. **Testes de Componentes:**
   - Validar a renderização do `PlayerCard` em todos os tamanhos (`compact`, `normal`, `large`) e tiers.
   - Validar a navegação e estados ativos em `NavBar`.
3. **Verificação de Build e Linting:**
   - Executar `npm run lint` sem nenhum warning ou erro.
   - Executar `npm run test` com 100% de aprovação.
   - Executar `npm run build` para garantir integridade no App Router do Next.js 15.
