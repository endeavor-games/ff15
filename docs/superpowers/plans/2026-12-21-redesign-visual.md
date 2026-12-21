# Redesign visual do FF15: plano de construção

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Trocar o visual de todas as rotas públicas do FF15 pela direção aprovada (cliente do LoL, carta em coluna com foto) e tirar do frontend os números inventados.

**Architecture:** Uma mudança pequena na API primeiro. Depois as peças compartilhadas (marca, botão, carta, tabela, chave, resultado) e, por cima delas, uma tela por vez. Toda regra testável fica em `frontend/lib/*.ts`, sem React; os componentes só desenham.

**Tech Stack:** FastAPI + SQLAlchemy, Next.js 15, React 19, Tailwind 3, `node --test`.

**Spec:** `docs/superpowers/specs/2026-12-21-redesign-visual-design.md`. Leia os dois. O protótipo em `docs/mockups/direcao-visual/` decide qualquer dúvida visual.

## Global Constraints

- Branch única `feat/redesign-visual`, criada da `main`. Nada vai para a `main` antes do fim. Push e PR só com pedido do usuário.
- Nenhuma dependência nova.
- Cores: fundo `#010a13`, dourado `#c8aa6e`, dourado escuro `#785a28`, texto claro `#f0e6d2`, texto comum `#b9b4a0`, ciano `#0ac8b9` (só foco e posição em destaque).
- Cinzel (títulos, nomes, notas, menu, botões) e Source Sans 3 (resto), por `next/font/google`.
- Botão só com texto. Um botão principal por tela; ação menor é link.
- Proibido: selos, linha pequena acima do título, "•" juntando informações, emoji, seta em botão ou link, brilho, maiúsculas em texto corrido, "OVR", "Overall".
- Vocabulário: Topo, Selva, Meio, Atirador, Suporte; "nota"; "entrosamento"; "Mundial"; MD1, MD3, MD5; "Seu time".
- De 360 a 1440 px sem rolagem lateral da página. Contraste de texto 4,5:1. Foco visível em `#0ac8b9`. Sem transição com `prefers-reduced-motion`.
- Vitória e derrota sempre em palavra, nunca só em cor.
- Arquivos de `frontend/lib/` cobertos por teste não usam o atalho `@/` em imports de valor, porque o `node --test` não o resolve. Entre eles, use caminho relativo com extensão (`./roles.ts`); `import type` pode usar `@/`.
- Carregando: o esqueleto da própria tela, parado, com `aria-busy`. O botão usado troca o texto ("Jogando…") e fica desativado.
- Comandos em Git Bash.
- Commits terminam com `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

**Verificação padrão do frontend** (citada nas tarefas), de dentro de `frontend/`: `npm run lint && npm test && npm run build`, tudo sem erro.

**Verificação visual** (citada nas tarefas): abrir a rota a 1280, 820 e 360 px, conferir contra o protótipo ou o esboço da spec, percorrer com Tab e confirmar `document.documentElement.scrollWidth === innerWidth`.

**Banco:** `pytest` esvazia o banco local. Depois de rodar a suíte com banco, refaça os dados que estavam lá antes (o usuário usa dados reais, não o seed). Use um banco separado de teste, por `DATABASE_URL`, para não tocar neles.

## Review Focus

1. **Recarregar no meio do Mundial com a API falhando:** a pessoa vê o aviso e "Tentar de novo", nunca uma página vazia. (Tarefa 6)
2. **Nota de adversário acima de 100:** no Desafiante os rivais recebem 8% a mais e podem passar de 100. A tela mostra no máximo 100. (Tarefa 2)
3. **Mesmo time em dois anos na Partida rápida:** T1 2023 contra T1 2024. Os dois lados e o vencedor de cada jogo aparecem com o ano. (Tarefa 7)
4. **Clique duplo na carta ou em "Jogar rodada":** só uma ação é enviada. (Tarefas 5 e 6)
5. **Modo às cegas:** nota e elo não vazam pelo nome acessível, pela cor da luz nem pelo nome do arquivo da borda. (Tarefas 2 e 3)

## Arquivos

| Caminho em `frontend/` | Papel |
|---|---|
| `lib/tiers.ts` | Faixas de elo, número da borda e cor da luz |
| `lib/roles.ts` | Nome, desenho e lugar no mapa de cada posição |
| `lib/photos.ts` | Jogador para foto, enquadramento e crédito |
| `lib/flags.ts` | País para bandeira SVG e nome em português |
| `lib/roster.ts` | Nome acessível da carta, fatos de entrosamento |
| `lib/bracket.ts` | Mundial e liga para o mesmo formato de chave |
| `lib/match.ts` | Mundial e partida rápida para o mesmo resultado |
| `components/Brand.tsx`, `Button.tsx`, `Notice.tsx`, `Tabs.tsx`, `ConfirmDialog.tsx`, `TextPage.tsx` | Peças gerais |
| `components/manager/PlayerCard.tsx`, `RoleIcon.tsx`, `Flag.tsx`, `PlayerPhoto.tsx` | A carta |
| `components/GroupTable.tsx`, `Bracket.tsx`, `MatchResult.tsx` | Usadas por Mundial, Ligas e Partida rápida |
| `components/manager/RunLobby.tsx`, `DraftScreen.tsx`, `RiftBoard.tsx`, `TournamentScreen.tsx` | Telas do Manager |

Saem no caminho: `DraftHand`, `RosterLockedView`, a pasta `tournament/`, `components/simulation/MatchViewer`.

---

## Etapa 1: base

### Task 1: Liga, nota do time e entrosamento na API

**Files:**
- Modify: `backend/src/manager/application/ports.py`, `backend/src/manager/infrastructure/sqlalchemy/card_pool_repo.py`, `backend/src/manager/application/tournament_service.py`, `backend/interfaces/api/routers/manager.py`, `frontend/lib/types.ts`
- Test: `backend/tests/interfaces/test_manager_api.py`

**Interfaces:**
- Produces: `Card.league: str = ""` (último campo, com padrão, para não quebrar os fakes); `CardOut.league: str`; `TeamSummary(overall: float, chemistry: float)`; `TournamentService.team_summary(picked_ids: list[int]) -> TeamSummary`; `RunOut.team: TeamSummaryOut | None`. No TypeScript: `Card.league: string` e `Run.team: { overall: number; chemistry: number } | null`.

- [ ] **Step 1: Criar a branch e guardar o que já foi aprovado**

```bash
git switch -c feat/redesign-visual
git add docs/BACKLOG.md docs/superpowers/specs/2026-12-21-redesign-visual-design.md docs/superpowers/plans/2026-12-21-redesign-visual.md
git commit -m "docs: visual redesign spec and plan"
```

- [ ] **Step 2: Escrever os testes que falham**

```python
def _draft_five(client, **body):
    run = client.post("/runs", json={"seed": 15, **body}).json()
    for _ in range(5):
        pick = run["hand"][0]["player_season_id"]
        run = client.post(f"/runs/{run['id']}/pick", json={"player_season_id": pick}).json()
    return run


def test_card_has_league(client):
    card = client.post("/runs", json={"seed": 15}).json()["hand"][0]
    names = {s["league"] for s in client.get("/roster/seasons").json()}
    assert card["league"] in names


def test_team_summary_only_when_locked(client):
    assert client.post("/runs", json={"seed": 15}).json()["team"] is None
    blind = client.post("/runs", json={"seed": 15, "difficulty": "challenger"}).json()
    assert blind["team"] is None


def test_team_summary_matches_tournament(db_session, client):
    run = _draft_five(client)
    run_id = run["id"]
    svc = _tournament_service(db_session)
    picked = [s["picked"]["player_season_id"] for s in run["slots"]]
    summary = svc.team_summary(picked)
    assert run["team"] == {"overall": summary.overall, "chemistry": summary.chemistry}
    assert client.get(f"/runs/{run_id}").json()["team"] == run["team"]
```

`_tournament_service` vem de `interfaces.api.routers.manager`. Em `test_manager_tournament_api.py`, no teste que já inicia o torneio, acrescente: o time com `is_user` tem `overall` e `chemistry` iguais aos de `GET /runs/{id}` → `team`.

- [ ] **Step 3: Rodar e ver falhar**

Run: `python -m pytest tests/interfaces/test_manager_api.py -v`
Expected: FAIL com `KeyError: 'league'` e `KeyError: 'team'`.

- [ ] **Step 4: Implementar**

`cards_by_ids` ganha `League.name` por join em `Season.league_id`. `team_summary` recebe as linhas de `start_tournament` que hoje calculam `user_avg_ov` e `user_chem`, inclusive o elenco reserva, e `start_tournament` passa a chamá-lo. No router, `_run_out(v, session)` preenche `team` quando os cinco lugares têm carta e o status não é `DRAFTING`; todas as rotas que devolvem `RunOut` passam a sessão.

- [ ] **Step 5: Rodar a suíte do backend e o lint**

Run: `python -m pytest -q && ruff check .`
Expected: tudo passa.

- [ ] **Step 6: Atualizar `frontend/lib/types.ts` e fazer o commit**

```bash
git add backend frontend/lib/types.ts
git commit -m "feat(manager): expose league, team rating and chemistry on runs"
```

### Task 2: Regras da carta em `lib/`

**Files:**
- Create: `frontend/lib/roles.ts`, `frontend/lib/photos.ts`, `frontend/lib/roster.ts`
- Modify: `frontend/lib/tiers.ts`, `frontend/lib/flags.ts`
- Test: `frontend/tests/lib/{tiers,flags,photos,roster}.test.mjs`

**Interfaces:**
- Produces:
  - `tiers.ts`: `RankedTierConfig` ganha `frame: number` (Ferro 0 até Desafiante 8, às cegas 9) e `glow: string`. Nova `displayRating(overall: number | null | undefined): string`.
  - `roles.ts`: `ROLES: Role[]`; `ROLE_INFO: Record<Role, { label: string; shape: string; dim?: string; x: number; y: number }>`.
  - `photos.ts`: `interface Photo { src: string; ratio: number; x: number; y: number; zoom: number; credit?: { player: string; author: string; license: string; licenseUrl: string; source: string } }`; `ANONYMOUS: Photo`; `PHOTOS: Record<string, Photo>`; `photoFor(handle: string): Photo`.
  - `flags.ts`: `countryCode(country?: string | null): string | null`; `FLAGS: Record<string, { name: string; svg: string }>`. `getCountryFlag` fica até a Tarefa 9.
  - `roster.ts`: `cardLabel(card: Card, tierLabel: string): string`; `chemistryFacts(cards: Card[], countryName: (c: string) => string): string[]`.

- [ ] **Step 1: Escrever os testes que falham**

```js
// tiers
assert.equal(getRankedTier(0).frame, 0);
assert.equal(getRankedTier(95).frame, 8);
assert.equal(getRankedTier(null).frame, 9);
assert.equal(displayRating(89.6), "90");
assert.equal(displayRating(102.6), "100"); // rival com bônus no Desafiante
assert.equal(displayRating(null), "?");

// photos
assert.equal(photoFor("Faker"), PHOTOS.faker);
assert.equal(photoFor("faker "), PHOTOS.faker);
assert.equal(photoFor("Fakerzinho"), ANONYMOUS);
assert.equal(photoFor("constructor"), ANONYMOUS); // não herda de Object
for (const p of [ANONYMOUS, ...Object.values(PHOTOS)]) {
  assert.ok(p.credit?.author && p.credit.license && p.credit.source);
  assert.ok(fs.existsSync("public" + p.src));
}

// flags: os 20 países das cartas atuais
for (const c of "KR BR CN US FR CA ES PL DK SE CZ BE DE AU NL GR RO BG SI TW".split(" "))
  assert.ok(FLAGS[c].svg && FLAGS[c].name);
assert.equal(countryCode("South Korea"), "KR");
assert.equal(countryCode("XX"), "XX");
assert.equal(countryCode(null), null);

// roster
assert.equal(cardLabel(faker, "Desafiante"), "Faker, Meio, nota 95, Desafiante, T1, LCK 2024");
assert.equal(cardLabel({ ...faker, overall: null }, "Às Cegas"), "Faker, Meio, nota oculta, T1, LCK 2024");
assert.deepEqual(chemistryFacts(tresCoreanosDoisDaT1, nome), ["3 jogadores da Coreia do Sul", "2 jogadores da T1"]);
assert.deepEqual(chemistryFacts(cincoSemRelacao, nome), ["Nenhum jogador em comum de país ou equipe"]);
```

As cartas de exemplo são objetos no próprio teste. `chemistryFacts` ordena por quantidade e, no empate, país antes de equipe. Países sem código contam como sem relação. Para o artigo ("da Coreia do Sul", "do Brasil", "dos Estados Unidos"), `FLAGS[c].name` guarda o nome já com a preposição, e a sigla sozinha é "de XX".

- [ ] **Step 2: Rodar e ver falhar**

Run: `npm test`
Expected: FAIL por módulo ou campo inexistente.

- [ ] **Step 3: Implementar**

- `glow`: mistura de 62% de `E[n][5]` com `E[n][2]`, valores em `carta.js`, escrita como `color-mix(in srgb, …)`. Às cegas: `#8b8f96`.
- `shape` e `dim`: os dois itens de `IC` em `carta.js`.
- `x`, `y` no mapa: Topo 14,16; Selva 31,44; Meio 51,50; Atirador 76,82; Suporte 88,62.
- Enquadramentos: `F` em `carta.js` (proporção, x, y, zoom). Créditos: `fotos/CREDITOS.txt`.
- Bandeiras: aproveite as de `B` em `carta.js` e desenhe as que faltam no mesmo quadro de 30×20.
- `roster.ts` importa `ROLE_INFO` de `./roles.ts`, com a extensão. Para isso, `tsconfig.json` ganha `"allowImportingTsExtensions": true`.

- [ ] **Step 4: Gerar as imagens finais**

`bordas.cjs` passa a gravar em `frontend/public/img/frames/{0..9}.webp`, com 600 px de largura, e ganha a forma `cegas` (só trilhos e cantos, metal cinza, sem topo nem base). As fotos viram WebP em `frontend/public/fotos/`: jogadores com 600 px de altura, anônimo com 1200 px, porque o corte dele usa zoom de 2,35. `runeterra-landscape` e `rift` viram WebP em `frontend/public/img/`; os originais ficam até a Tarefa 9. O protótipo passa a apontar para essas pastas, para não haver duas cópias.

Run: `node docs/mockups/direcao-visual/bordas.cjs && ls -l frontend/public/img/frames frontend/public/fotos`
Expected: 10 bordas e 5 fotos; as cinco maiores combinações de borda e foto somam menos de 400 KB. Se passar, reduza a qualidade do WebP antes do tamanho.

- [ ] **Step 5: Rodar os testes e fazer o commit**

Run: `npm test`
Expected: PASS.

```bash
git add frontend docs/mockups/direcao-visual/{draft.html,cartas-4.html,icones-facetados.html,carta.js,carta.css,bordas.cjs,fotos/CREDITOS.txt}
git commit -m "feat(frontend): card rules, role icons, flags, photos and rank frames"
```

As versões descartadas do protótipo não entram no commit.

### Task 3: Carta

**Files:**
- Create: `frontend/components/manager/{RoleIcon,Flag,PlayerPhoto}.tsx`
- Rewrite: `frontend/components/manager/PlayerCard.tsx`
- Test: `frontend/tests/components/card.test.mjs`

**Interfaces:**
- Consumes: tudo da Tarefa 2.
- Produces: `<PlayerCard card={Card} onPick?={() => void} onAim?={(on: boolean) => void} disabled?={boolean} />`; `<RoleIcon role className? />`; `<Flag country />`; `<PlayerPhoto handle glow shape="card" | "round" />`.

- [ ] **Step 1: Escrever o teste que falha**

O teste lê o código, como já faz o do rodapé: `PlayerCard.tsx` usa `cardLabel(`, `displayRating(` e `getRankedTier(card.overall)`, e não contém `title=`, `OVR` nem `region_code`.

Run: `npm test`. Expected: FAIL.

- [ ] **Step 2: Implementar a carta**

Medidas de `carta.css` (variante `.coluna`) e das funções `imagem` e `carta` de `carta.js`, copiadas sem mudança, em `PlayerCard.module.css`. Com `onPick`, a carta é `<button>`; sem, é `<div role="img">`. O nome acessível vai no elemento externo e o conteúdo fica com `aria-hidden`. Bandeira sem desenho mostra a sigla. A borda usa `<img>` com `loading="eager"`; fora do draft, `lazy`.

`PlayerCard` antigo é usado por `DraftHand`, `RiftBoard` e `RosterLockedView`: até a Tarefa 5, ajuste só as chamadas para compilar.

- [ ] **Step 3: Verificação padrão e comparação**

Coloque a carta do Faker ao lado da de `cartas-4.html` na mesma largura (206 px) e compare. Depois confira uma carta às cegas: "?", borda 9, luz neutra, nome acessível com "nota oculta".

- [ ] **Step 4: Commit**

`git commit -m "feat(frontend): new player card"`

### Task 4: Marca, topo, rodapé e peças gerais

**Files:**
- Create: `frontend/components/{Brand,Button,Notice,Tabs,ConfirmDialog}.tsx`, `frontend/app/icon.svg`
- Rewrite: `frontend/components/{NavBar,Footer}.tsx`
- Modify: `frontend/app/layout.tsx`, `frontend/app/globals.css`, `frontend/tailwind.config.ts`
- Test: `frontend/tests/components/footer.test.mjs`

**Interfaces:**
- Produces: `<Button busyLabel? busy? …buttonProps>` e a classe `btn` para `<Link>`; `<Notice message onRetry? onClose? />` com `role="alert"`; `<Tabs tabs={{ id: string; label: string }[]} value onChange />`; `<ConfirmDialog open title text confirmLabel onConfirm onCancel />` sobre `<dialog>`.

- [ ] **Step 1: Trocar o teste do rodapé**

Continua exigindo `/como-jogar`, `/sobre`, `/faq`, `/termos`, `/privacidade`, `/admin` e `Riot Games`. Passa a exigir `/creditos`, `Leaguepedia` e `Oracle`. Passa a proibir `Campeões Canônicos`, `100%`, `Hextech Engine` e `⚙`.

Run: `npm test`. Expected: FAIL.

- [ ] **Step 2: Implementar**

- Fontes por `next/font/google`, ligadas às variáveis `--font-cinzel` e `--font-sans`; sai o `@import` de `globals.css`.
- Fundo, botão e topo com os valores do `<style>` de `draft.html`. O desenho da marca é o `<svg>` de `.marca` no mesmo arquivo, e também o `icon.svg`.
- Menu: Manager, Partida rápida, Ligas. Abaixo de 700 px, botão "Menu" com `aria-expanded`.
- `Tabs` com `role="tablist"` e setas do teclado.
- `/creditos` ainda não existe: crie a página nesta tarefa, lendo `PHOTOS` e `ANONYMOUS`, com jogador, autor, licença com link e origem.
- As classes `lol-*` antigas continuam até a Tarefa 9.

- [ ] **Step 3: Verificação padrão e visual em `/`, `/creditos` e `/admin`**

O admin precisa continuar legível e funcionando com as novas fontes e cores.

- [ ] **Step 4: Commit**

`git commit -m "feat(frontend): brand, navigation, footer and shared controls"`

**Parada 1:** mostrar topo, rodapé e a carta no site. Seguir só com o ok do usuário.

---

## Etapa 2: Manager até o time completo

### Task 5: Entrada, draft e time completo

**Files:**
- Create: `frontend/components/manager/{RunLobby,DraftScreen}.tsx`
- Rewrite: `frontend/components/manager/RiftBoard.tsx`, `frontend/app/manager/page.tsx`
- Delete: `frontend/components/manager/{DraftHand,RosterLockedView}.tsx`
- Modify: `frontend/lib/roster.ts`
- Test: `frontend/tests/lib/roster.test.mjs`

**Interfaces:**
- Consumes: `PlayerCard`, `Button`, `Notice`, `ConfirmDialog`, `Run.team`, `chemistryFacts`.
- Produces: `rerollText(left: number): string`; `runStatusLabel(status: string): string`; `<RunLobby runs busy onStart(difficulty) onOpen(id) />`; `<DraftScreen run busy startingTournament onPick(id) onReroll onStartTournament onNewDraft onLeave />`; `<RiftBoard slots aimedRole />`.

- [ ] **Step 1: Escrever os testes que falham**

```js
assert.equal(rerollText(3), "Restam 3 trocas até o fim do draft");
assert.equal(rerollText(1), "Resta 1 troca até o fim do draft");
assert.equal(rerollText(0), "Você já usou as 3 trocas");
assert.equal(runStatusLabel("DRAFTING"), "Draft em andamento");
assert.equal(runStatusLabel("ROSTER_LOCKED"), "Time completo");
assert.equal(runStatusLabel("TOURNAMENT_GROUPS"), "Mundial, fase de grupos");
assert.equal(runStatusLabel("TOURNAMENT_PLAYOFFS"), "Mundial, mata-mata");
assert.equal(runStatusLabel("COMPLETED"), "Mundial encerrado");
assert.equal(runStatusLabel("ABANDONED"), "Encerrado");
```

- [ ] **Step 2: Implementar as telas**

- Disposição, tamanhos, textos e ordem no celular: iguais aos de `draft.html`.
- Time completo reutiliza `DraftScreen`: à direita, "Time completo", "Nota do time 84", "Entrosamento 54 de 100", os fatos, "Começar o Mundial" e o link "Fazer outro draft".
- Entrada: esboço da spec, seção 5. Dificuldade em `<input type="radio">`.
- "Começar draft" e "Fazer outro draft" só pedem confirmação se houver uma run em `DRAFTING`, porque a API encerra essa run. Texto: "Isso encerra o draft em andamento." Botão: "Começar outro".
- `page.tsx` mantém o carregamento atual e o tratamento de 404. Um `useRef` de ação em andamento barra o segundo clique antes de o React redesenhar.
- Se a escolha falhar, a mão continua igual e o `Notice` aparece. Depois de escolher pelo teclado, o foco vai para a primeira carta nova ou para "Começar o Mundial".

- [ ] **Step 3: Verificação padrão e visual em `/manager`**

Fazer um draft Normal e um Desafiante até o fim. Conferir: duplo clique numa carta gera um só `POST /pick` na rede; às cegas, a resposta e a tela não têm nota, e ao fechar o time notas e bordas aparecem; derrubar a API antes de uma escolha mostra o aviso e mantém a mão.

- [ ] **Step 4: Commit**

`git commit -m "feat(manager): new lobby, draft and full roster screens"`

**Parada 2:** o usuário joga um draft no site.

---

## Etapa 3: Mundial

### Task 6: Mundial e resultado da partida

**Files:**
- Create: `frontend/lib/{bracket,match}.ts`, `frontend/components/{GroupTable,Bracket,MatchResult}.tsx`, `frontend/components/manager/TournamentScreen.tsx`
- Modify: `frontend/app/manager/page.tsx`
- Delete: `frontend/components/manager/tournament/`
- Test: `frontend/tests/lib/{bracket,match}.test.mjs`

**Interfaces:**
- Produces:

```ts
// bracket.ts
export interface TieSide { name: string; isUser: boolean; score: number | null; won: boolean }
export interface Tie { id: string; a: TieSide | null; b: TieSide | null } // null = "A definir"
export interface Round { title: "Quartas" | "Semifinais" | "Final"; format: string; ties: Tie[] }
export function teamLabel(ts: TeamSeason, all: TeamSeason[]): string;            // "T1, LCK 2024"
export function worldTeamNames(teams: TournamentTeam[], all: TeamSeason[]): Record<number, string>; // "T1, 2023"
export function worldRounds(state: TournamentStateData, names: Record<number, string>): Round[];
export function leagueRounds(ties: PlayoffTie[], names: Record<number, string>): Round[];
export function playLabel(state: TournamentStateData): string | null;
export function worldOutcome(state: TournamentStateData, names: Record<number, string>): string | null;

// match.ts
export interface GameView { number: number; winner: string; minutes: number; kills: [number, number]; acts: { title: "Rotas" | "Objetivos" | "Luta final"; text: string }[] }
export interface MatchView { title: string; a: SideView; b: SideView; games: GameView[]; log: string[] }
export interface SideView { name: string; score: number; details: string }
export function worldMatch(m: TournamentMatch, state: TournamentStateData, names: Record<number, string>): MatchView;
```

`<GroupTable title rows={{ id; name; rating?; wins; losses; diff; isUser }[]} />`, `<Bracket rounds onOpen?(tieId) />`, `<MatchResult match headingLevel />`. A Tarefa 7 usa todos.

- [ ] **Step 1: Escrever os testes que falham**

```js
// chave do Mundial: semifinal 1 recebe QF1 e QF2; semifinal 2 recebe QF3 e QF4
assert.deepEqual(worldRounds(soGrupos, nomes).map(r => r.ties.length), [4, 2, 1]);
assert.equal(worldRounds(soGrupos, nomes)[0].ties[0].a, null);
assert.equal(worldRounds(quartasJogadas, nomes)[0].ties[0].a.won, true);
// chave da liga: a semifinal 1 recebe QF2, então QF2 vem primeiro
assert.deepEqual(leagueRounds(liga, nomes)[0].ties.map(t => t.id), ["QF2", "QF1"]);
// nomes
assert.equal(worldTeamNames([seuTime, t1], temporadas)[0], "Seu time");
assert.equal(worldTeamNames([seuTime, t1], temporadas)[t1.id], "T1, 2023");
assert.equal(worldTeamNames([semCadastro], [])[semCadastro.id], "GEN"); // sem a lista, usa a sigla
// botão
assert.equal(playLabel(rodada2), "Jogar rodada 2");
assert.equal(playLabel(quartas), "Jogar quartas");
assert.equal(playLabel(semis), "Jogar semifinal");
assert.equal(playLabel(final), "Jogar final");
assert.equal(playLabel(encerrado), null);
// fim
assert.equal(worldOutcome(campeao, nomes), "Você é campeão mundial");
assert.equal(worldOutcome(caiuNaSemi, nomes), "T1, 2023 é campeão. Você parou na semifinal.");
assert.equal(worldOutcome(perdeuAFinal, nomes), "T1, 2023 é campeão. Você perdeu a final.");
// resultado, com o seu time no lado B
const v = worldMatch(vitoriaComoB, estado, nomes);
assert.equal(v.title, "Vitória");
assert.equal(v.a.name, "Seu time"); // seu time sempre à esquerda
assert.deepEqual([v.a.score, v.b.score], [2, 1]);
assert.equal(v.a.details, "nota 82, entrosamento 54");
assert.deepEqual(v.games[0].kills, [22, 14]); // sempre lado A, lado B
assert.equal(worldMatch(semNarrativa, estado, nomes).games.length, 0);
```

Os rótulos da API são "Seu Time" e siglas; o vencedor de cada jogo é decidido comparando `winner_name` com o nome do time em `state.teams`. `user_final_rank` pode ser "CAMPEÃO", "VICE-CAMPEÃO", "SEMIFINALISTA" ou "QUARTAS DE FINAL". "QUARTAS DE FINAL" vira "Você parou nas quartas.". O ano sai dos quatro dígitos de `season_name`. Notas sempre por `displayRating`.

- [ ] **Step 2: Rodar e ver falhar, implementar `lib/`, rodar e ver passar**

Run: `npm test`

- [ ] **Step 3: Implementar as telas**

- Disposição: esboços "Mundial" e "Resultado da partida" da spec.
- O resultado é um `<dialog>` aberto com `showModal()`, que já resolve Esc e a volta do foco. Cada jogo é um `<details>`; o primeiro vem com `open`; em MD1 o conteúdo aparece direto.
- "Ver partida" só em jogo seu que já terminou, porque é o único com texto.
- Sem `games_narrative`, o resultado mostra as linhas de `narrative_log`.
- `listTeamSeasons` é buscado uma vez; se falhar, a tela segue com as siglas.
- Se a run está em Mundial e `getTournament` falha, `page.tsx` mostra o `Notice` com "Tentar de novo" em vez de guardar `null` em silêncio.
- No celular, o botão principal fica preso embaixo e a página ganha espaço para ele não cobrir a última linha.

- [ ] **Step 4: Verificação padrão e visual**

Jogar um Mundial inteiro. Conferir: duplo clique em "Jogar rodada 1" gera uma chamada; recarregar no mata-mata volta ao mesmo ponto; com a API parada, recarregar mostra o aviso; Esc fecha o resultado e o foco volta; depois de eliminado dá para avançar até o campeão; no Desafiante nenhuma nota passa de 100.

- [ ] **Step 5: Commit**

`git commit -m "feat(manager): new world championship and match result screens"`

**Parada 3:** o usuário joga um Mundial no site.

---

## Etapa 4: Partida rápida e Ligas

### Task 7: Partida rápida

**Files:**
- Rewrite: `frontend/app/simulation/page.tsx`
- Modify: `frontend/lib/match.ts`
- Delete: `frontend/components/simulation/MatchViewer.tsx`
- Test: `frontend/tests/lib/match.test.mjs`

**Interfaces:**
- Consumes: `teamLabel`, `MatchView`, `MatchResult`.
- Produces: `quickMatch(m: SimulatedMatch, a: { id: number; name: string }, b: { id: number; name: string }): MatchView`.

- [ ] **Step 1: Escrever os testes que falham**

```js
// mesmo time em dois anos: o vencedor vem do id, nunca da sigla
const v = quickMatch(t1ContraT1, { id: 1, name: "T1, LCK 2023" }, { id: 2, name: "T1, LCK 2024" });
assert.equal(v.title, "T1, LCK 2024 venceu");
assert.equal(v.games[0].winner, "T1, LCK 2024");
assert.equal(v.a.details, "entrosamento: +2,1% na força");
assert.equal(v.b.details, "entrosamento: 0% na força");
// rótulo com mais de um split no mesmo ano e liga
assert.equal(teamLabel(verao, comDoisSplits), "T1, LCK 2024 Summer");
```

- [ ] **Step 2: Implementar**

Cada time é um `<input list>` com `<datalist>`; o texto só vale se for igual a um `teamLabel`. Formato em rádios MD1, MD3, MD5. O botão fica ativo com dois times diferentes; o motivo de estar inativo aparece ao lado ("Escolha os dois times", "Escolha times diferentes"). Trocar um time depois do resultado não muda o resultado já mostrado. `?teamA=` e `?teamB=` continuam valendo.

- [ ] **Step 3: Verificação padrão e visual em `/simulation`**

Incluir T1 2023 contra T1 2024 e um id inválido em `?teamA=`.

- [ ] **Step 4: Commit**

`git commit -m "feat(simulation): new quick match screen"`

### Task 8: Ligas

**Files:**
- Rewrite: `frontend/app/leagues/page.tsx`

**Interfaces:**
- Consumes: `leagueRounds`, `GroupTable`, `Bracket`, `Tabs`, `ConfirmDialog`, `Notice`.

- [ ] **Step 1: Verificar se `feat/multiplayer-ready` já entrou na `main`**

Run: `git fetch && git merge-base --is-ancestor origin/feat/multiplayer-ready origin/main && echo entrou`
Se entrou, faça merge da `main` na branch e mantenha a regra dela: "Simular de novo" só com token de administrador, com a nova assinatura de `simulateLeague`. Se não entrou, o link fica para todos, com confirmação: "Isso apaga o resultado atual desta temporada."

- [ ] **Step 2: Implementar**

Seletor de temporada, abas "Classificação" e "Mata-mata". A classificação tem os dois grupos (saldo = jogos vencidos menos perdidos) e, abaixo, "Colocação final" em lista numerada, que já existe hoje e continua. Manter a proteção contra trocar de temporada durante a simulação. Sem simulação: textos da spec.

- [ ] **Step 3: Verificação padrão e visual em `/leagues`**

Numa temporada sem simulação, simular, abrir as duas abas, simular de novo e trocar de temporada enquanto carrega. Faça isso num banco de teste: a simulação grava dados.

- [ ] **Step 4: Commit**

`git commit -m "feat(leagues): new standings and bracket screens"`

**Parada 4:** o usuário vê as duas telas.

---

## Etapa 5: início, textos e limpeza

### Task 9: Início, páginas de texto e limpeza

**Files:**
- Create: `frontend/components/TextPage.tsx`
- Rewrite: `frontend/app/page.tsx`, `frontend/app/{como-jogar,sobre,faq,termos,privacidade}/page.tsx`
- Modify: `frontend/app/globals.css`, `frontend/tailwind.config.ts`, `frontend/lib/{tiers,flags}.ts`, `CLAUDE.md`, `docs/BACKLOG.md`
- Test: `frontend/tests/components/copy.test.mjs`

- [ ] **Step 1: Escrever o teste que falha**

O teste percorre `app/` e `components/`, menos `admin`, e falha se encontrar: `OVR`, `•`, `→`, `&rarr;`, `←`, `&larr;`, `Suíça`, `344`, `50 a 99`, `100%` seguido de palavra, `shadow-[`, `lol-btn`, `lol-frame`, `lol-corner` ou emoji (`/\p{Extended_Pictographic}/u`).

Run: `npm test`. Expected: FAIL, com a lista dos lugares.

- [ ] **Step 2: Implementar o início e as páginas**

- Início: "Monte seu time e jogue o Mundial"; "Escolha cinco jogadores profissionais, um por posição, e enfrente sete times reais."; botão "Começar draft" para `/manager`; três cartas fixas com dados reais da API (Faker, Chovy e Caps de 2024), gravadas no código para a página não depender do servidor. Abaixo, duas linhas com link: "Partida rápida: escolha dois times e veja quem vence." e "Ligas: simule uma temporada inteira."
- "Como jogar": draft, trocas, modo Desafiante, entrosamento e o formato certo: dois grupos de quatro em MD1, todos avançam, quartas e semifinais em MD3, final em MD5. Os nove elos aparecem com a própria borda e a faixa.
- As âncoras `#draft`, `#elos` e `#desafiante` continuam funcionando.
- Sobre, Perguntas, Termos e Privacidade mantêm o conteúdo factual e legal; mudam a forma e saem as frases de propaganda. Não mexa no sentido de Termos e Privacidade. Se a branch multiplayer entrou, vale o texto dela.

- [ ] **Step 3: Limpar**

Apagar de `globals.css`, `tailwind.config.ts` e `tiers.ts` cada classe, cor e campo que `grep` não encontrar mais em `app/`, `components/` e `lib/`. Apagar `getCountryFlag` e as imagens que ninguém usa. O admin ainda usa `text-lol-gold` e cores `lol-*`: o que ele usa fica.

- [ ] **Step 4: Atualizar `CLAUDE.md` e o backlog**

`CLAUDE.md`: descrição das rotas do frontend, componentes novos, como gerar as bordas e como acrescentar uma foto (imagem, linha em `photos.ts`, crédito; só com a pessoa identificada na origem). Backlog: foto dos demais jogadores e direito de imagem.

- [ ] **Step 5: Verificação final**

Verificação padrão, `python -m pytest -q` e `ruff check .` no backend, e a verificação visual em todas as rotas. Na aba de rede, com cache vazio e 360 px, a mão do draft baixa menos de 400 KB em bordas e fotos.

- [ ] **Step 6: Commit**

`git commit -m "feat(frontend): new home and text pages, remove old styles"`

**Parada 5:** o usuário revisa o site inteiro. PR e merge só com o pedido dele.
