# Telas vivas — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Dar ao draft, ao Mundial, ao início e às ligas movimento que responde a cada ação e resultado, com as cores da partida ao vivo.

**Architecture:** Os cálculos (tempos de entrada, contagem, reordenação) ficam em `lib/motion.ts`, sem React, com testes `node --test`. Um gancho `useEffectsOn()` lê e acompanha a chave "Reduzir efeitos" no site inteiro. Cada tela anima com CSS e `element.animate()`. Sem biblioteca nova.

**Tech Stack:** Next.js 15, React 19, TypeScript, CSS Modules e Tailwind, Web Animations API, `node --test`.

**Spec:** `docs/superpowers/specs/2026-12-21-telas-vivas-design.md`

## Global Constraints

- Nenhuma dependência nova no `package.json`.
- Uma chave só: `ff15_effects` (`lib/effects.ts`). Desligada, cada cena pula para o estado final sem chamar `element.animate`.
- Duração de cada movimento entre 150 e 600 ms. A exceção é a cena de campeão: até 2,5 s, pulável por clique ou Esc.
- Nada espera animação: o clique chama a API na hora, e a cena termina no estado que a API devolver.
- Seu time: azul `#3fc1e0`. Adversário: vermelho `#e8574f`. O dourado é moldura e texto. A cor de elo fica só na carta.
- Nenhum movimento se repete sozinho (sem `infinite`).
- `tests/components/copy.test.mjs` continua passando: sem selo, seta, emoji, "OVR" ou `shadow-[` fora do `inset_2px_0_`.
- Leitor de tela: os textos, a ordem de foco e os `aria-*` atuais não mudam. O que se move fica em elementos com `aria-hidden` ou é o próprio elemento, sem texto novo.
- Nunca rodar `npm run build` em `frontend/.next`. O build vai numa cópia (ver a Tarefa 6).

## Review Focus

1. Dois cliques rápidos em cartas diferentes durante a carta voando: só uma escolha vai à API, e a tela mostra a que a API devolveu.
2. "Trocar cartas" enquanto a mão ainda está chegando: a mão nova substitui a velha sem cartas duplicadas nem animação presa.
3. A escolha falha na API (409 ou rede): a carta volta para a mão, visível, e o draft continua usável.
4. Modo às cegas: a carta virando e a contagem do time completo não mostram a nota em nenhum quadro.
5. Efeitos desligados no meio de uma cena: a cena vai na hora para o estado final, e as próximas não animam.

---

### Task 1: Movimento compartilhado

**Files:**
- Create: `frontend/lib/motion.ts`
- Create: `frontend/components/useEffectsOn.ts`
- Create: `frontend/components/EffectsToggle.tsx`
- Modify: `frontend/lib/effects.ts`, `frontend/components/live/LiveMatch.tsx`
- Test: `frontend/tests/lib/motion.test.mjs`, `frontend/tests/lib/effects.test.mjs`

**Interfaces:**
- Produces:
  - `DEAL_STEP = 90` and `dealDelay(index: number): number`, which returns `index * DEAL_STEP`.
  - `countUp(value: number, elapsedMs: number, durationMs = 600): number`: eases out from 0 to `value` and is rounded. It returns `value` once `elapsedMs >= durationMs`, and 0 when `elapsedMs <= 0`.
  - `shifts(before: string[], after: string[]): Record<string, number>`: for each id in both lists, how many rows it moved (positive means down). Ids that did not move are left out.
  - `play(el: Element | null, frames: Keyframe[], opts: KeyframeAnimationOptions, on: boolean): Promise<void>`: when `on` is false or `el` is null, it resolves at once and does not call `animate`.
  - In `lib/effects.ts`: `EFFECTS_EVENT = "ff15-effects"`. `saveEffects` also fires `window.dispatchEvent(new Event(EFFECTS_EVENT))` when `window` exists.
  - `useEffectsOn(): [on: boolean, set: (on: boolean) => void]`. The initial value is `readEffects(localStorage, prefers-reduced-motion)`. It listens to `EFFECTS_EVENT` and `storage`.
  - `<EffectsToggle />`: a `text-link` button reading "Reduzir efeitos" or "Ligar efeitos".

- [ ] **Step 1: Write the failing tests in `tests/lib/motion.test.mjs`**

```js
test("cada carta entra 90 ms depois da anterior", () => {
  assert.deepEqual([0, 1, 4].map(dealDelay), [0, 90, 360]);
});
test("a contagem sai de 0, chega ao valor em 600 ms e não passa dele", () => {
  assert.equal(countUp(87, 0), 0);
  assert.equal(countUp(87, 600), 87);
  assert.equal(countUp(87, 900), 87);
  const mid = countUp(87, 300);
  assert.ok(mid > 43 && mid < 87); // ease-out: mais da metade na metade do tempo
});
test("a reordenação diz quantas linhas cada time andou", () => {
  assert.deepEqual(shifts(["a", "b", "c"], ["b", "a", "c"]), { a: 1, b: -1 });
});
test("sem efeitos, play termina na hora e não anima", async () => {
  let called = false;
  await play({ animate: () => { called = true; } }, [], {}, false);
  assert.equal(called, false);
});
```

  Also add to `tests/lib/effects.test.mjs` a test named "salvar avisa as outras telas", which stubs `globalThis.window` with `dispatchEvent` and asserts the event type is `"ff15-effects"`.

- [ ] **Step 2: Run them to see them fail**

  Run `npm test` from `frontend/`. Expected: FAIL, because `lib/motion.ts` does not exist and no event fires.

- [ ] **Step 3: Implement `lib/motion.ts` and the event in `lib/effects.ts`**

  Use an ease-out cubic curve in `countUp`. In `play`, call `el.animate(frames, { fill: "both", ...opts }).finished`, and swallow the rejection a cancelled animation throws.

- [ ] **Step 4: Create `useEffectsOn`, `EffectsToggle`, and switch `LiveMatch` to them**

  `LiveMatch` keeps reading `effects` as it does today, but from `useEffectsOn()`. Its "Reduzir efeitos" button becomes `<EffectsToggle />`. `tests/components/live.test.mjs` checks for `readEffects(` and `saveEffects(` in `LiveMatch.tsx`; point that check at `components/useEffectsOn.ts`.

- [ ] **Step 5: Run `npm test`, `npx tsc --noEmit` and `npm run lint`**

  Expected: everything passes.

- [ ] **Step 6: Commit** `feat(motion): shared effects switch and motion helpers`

### Task 2: Draft — the hand arrives, aim, swap

**Files:**
- Modify: `frontend/components/manager/DraftScreen.tsx`, `DraftScreen.module.css`, `PlayerCard.tsx`, `PlayerCard.module.css`, `RiftBoard.module.css`
- Test: `frontend/tests/components/draft.test.mjs` (new)

**Interfaces:**
- Consumes: `dealDelay`, `useEffectsOn`, `EffectsToggle` from Task 1.
- Produces: a `PlayerCard` prop `dealt?: number`. With a number, the card starts face down, showing the border `/img/frames/${getRankedTier(null).frame}.webp` (the blind one) and nothing else. It flips face up after `dealt` ms. Without the prop, it behaves as today.

- [ ] **Step 1: Write the failing test** `tests/components/draft.test.mjs`. It reads the source, in the same style as `live.test.mjs`:

```js
test("o draft segue a chave de efeitos e oferece desligar", () => {
  assert.match(draft, /useEffectsOn\(\)/);
  assert.match(draft, /<EffectsToggle/);
});
test("o verso da carta não carrega nota, nome nem foto", () => {
  const back = card.match(/data-back[\s\S]*?<\/(div|span)>/)[0];
  assert.doesNotMatch(back, /overall|handle|PlayerPhoto|displayRating/);
});
test("nenhum movimento se repete sozinho", () => {
  for (const css of [draftCss, cardCss, boardCss]) assert.doesNotMatch(css, /infinite/);
});
```

- [ ] **Step 2: Run it to see it fail**

  Run `npm test`. Expected: FAIL.

- [ ] **Step 3: Deal the hand**

  Each card in the hand gets `dealt={on ? dealDelay(i) : undefined}`. The flip is a CSS animation on `rotateY`, 420 ms long, with `animation-delay` set from `dealt`. The back is an `aria-hidden` `<div data-back>`. The button's `aria-label` stays the same while the card is face down.

- [ ] **Step 4: Aim**

  An aimed card rises 6 px (`translate`, 150 ms). In `DraftScreen.module.css` and `RiftBoard.module.css`, `#0ac8b9` becomes `#3fc1e0`.

- [ ] **Step 5: Swap the cards**

  When "Trocar cartas" is clicked, the cards in the hand go down 24 px and fade out in 200 ms, using `play` on the `ul`. Call `onReroll()` before the animation starts, not after it. The `ul` key changes when the new hand arrives, and that restarts the deal from Step 3.

- [ ] **Step 6: Run `npm test`, tsc and lint.** Expected: everything passes. Commit `feat(draft): the hand deals in, cards rise when aimed`.

### Task 3: Draft — escolher e time completo

**Files:**
- Modify: `frontend/components/manager/DraftScreen.tsx`, `RiftBoard.tsx`, `RiftBoard.module.css`, `DraftScreen.module.css`
- Test: `frontend/tests/components/draft.test.mjs`

**Interfaces:**
- Consumes: `play`, `countUp`, `useEffectsOn`.
- Produces: `RiftBoard` ganha `data-spot={role}` em cada posição, para a carta achar o destino.

- [ ] **Step 1: Testes que falham** (em `draft.test.mjs`):

```js
test("a escolha vai à API antes da carta voar", () => {
  // onPick é chamado no mesmo clique; a animação não fica no caminho
  assert.match(draft, /onPick\(card\.player_season_id\);[\s\S]{0,200}fly\(/);
});
test("o time completo conta a nota só quando ela existe", () => {
  assert.match(draft, /countUp\(/);
  assert.match(draft, /displayRating\(/); // às cegas continua "?"
});
```

- [ ] **Step 2: Rodar e ver falhar.**

- [ ] **Step 3: Carta voando.** `fly(from: HTMLElement, role: Role)`: clona a carta (`cloneNode`, `aria-hidden`, `position: fixed` no retângulo de partida), mede o destino (`[data-spot=role]` no mapa; se o mapa estiver abaixo da dobra — `getBoundingClientRect().top > innerHeight` — o destino é a linha da posição em "Seu time"), e anima o clone até lá encolhendo para o tamanho da foto redonda (450 ms), removendo-o no fim. As outras cartas da mão caem 24 px e somem (200 ms). Se a API falhar (`busy` volta a `null` com a mesma `run.round`), o clone some e as animações das cartas da mão são canceladas (`li.getAnimations().forEach((a) => a.cancel())`), então a mão volta inteira e clicável; a carta original nunca sai do DOM pelo `fly`.
- [ ] **Step 4: Posição preenchida.** A posição nova no mapa entra com `scale` de 0,6 a 1 (300 ms) e a linha em "Seu time" ganha um fundo azul `#3fc1e033` que some em 600 ms.
- [ ] **Step 5: Time completo.** Quando `complete` vira `true` nesta montagem (não ao abrir um draft já completo), as cinco posições acendem em azul uma após a outra (borda `#3fc1e0`, `dealDelay(i)` de intervalo, 300 ms cada, voltando ao dourado), e "Nota do time" e "Entrosamento" contam com `countUp` por `requestAnimationFrame` até 600 ms. Com `overall === null`, mostra `displayRating(null)` sem contar.
- [ ] **Step 6: `npm test`, tsc, lint.** Commit `feat(draft): picked card flies to the map, full team lights up`.

### Task 4: Mundial e Ligas — tabela e chave

**Files:**
- Modify: `frontend/components/GroupTable.tsx`, `frontend/components/Bracket.tsx`, `Bracket.module.css`, `frontend/components/manager/TournamentScreen.tsx`
- Test: `frontend/tests/components/world.test.mjs` (novo)

**Interfaces:**
- Consumes: `shifts`, `play`, `useEffectsOn`, `EffectsToggle`.
- Produces: `GroupTable` ganha `animate?: boolean`; `Bracket` ganha `animate?: boolean`. Ligas não passa `animate` (fica parado, como o spec pede), o Mundial passa `animate={on}`.

- [ ] **Step 1: Testes que falham** (`world.test.mjs`, lendo os fontes):

```js
test("seu time é azul na tabela e na chave", () => {
  assert.match(table, /#3fc1e0/);
  assert.match(bracketCss, /\.user[^}]*#3fc1e0/);
});
test("as ligas não animam e o Mundial anima", () => {
  assert.doesNotMatch(leagues, /animate=/);
  assert.match(world, /animate=\{on\}/);
  assert.match(world, /<EffectsToggle/);
});
```

- [ ] **Step 2: Rodar e ver falhar.**
- [ ] **Step 3: Tabela.** Com `animate`, guarde a ordem anterior das linhas (`useRef<string[]>` pelo nome do time); ao mudar, para cada linha em `shifts(antes, depois)` rode `play(linha, [{ translate: \`0 ${-n * altura}px\` }, { translate: "0 0" }], { duration: 400 })`. O placar que mudou ganha cor `#f0e6d2` → atual em 600 ms. A marca lateral do usuário passa de `#c8aa6e` para `#3fc1e0` (`shadow-[inset_2px_0_#3fc1e0]`, permitido pelo teste de textos).
- [ ] **Step 4: Chave.** `.user` usa `#3fc1e0`. Com `animate`, um confronto cujo `won` acabou de aparecer (comparar com a montagem anterior por `tie.id`) desenha a linha até a rodada seguinte (`::after` com `scale` de 0 a 1 a partir da esquerda, 300 ms) e o nome na vaga seguinte sobe 8 px e aparece (300 ms, 300 ms de atraso). Na tela estreita, onde as linhas não existem, só o nome entra.
- [ ] **Step 5: `TournamentScreen`.** Passa `animate={on}` às duas e coloca `<EffectsToggle />` junto dos links da tela. A animação só roda depois que a partida ao vivo termina e a tela volta (a rodada nova já só aparece nesse momento).
- [ ] **Step 6: `npm test`, tsc, lint.** Commit `feat(world): standings slide, bracket draws the winner forward`.

### Task 5: Campeão

**Files:**
- Modify: `frontend/components/manager/TournamentScreen.tsx`, `TournamentScreen.module.css`
- Test: `frontend/tests/components/world.test.mjs`

**Interfaces:**
- Consumes: `RiftBoard` (`slots`), `useEffectsOn`.

- [ ] **Step 1: Teste que falha:**

```js
test("a cena de campeão sai com clique ou Esc e não passa de 2,5 s", () => {
  assert.match(world, /Campeão do Mundial/);
  assert.match(world, /"Escape"/);
  assert.match(world, /2500/);
});
```

- [ ] **Step 2: Rodar e ver falhar.**
- [ ] **Step 3: Cena.** Quando a fase vira `COMPLETED` com o campeão sendo o time do usuário, nesta montagem e com efeitos ligados: sobre a área do Mundial, um painel com `RiftBoard slots={run.slots}` em azul (as cinco posições com borda `#3fc1e0`, entrando com `dealDelay`) e o título "Campeão do Mundial" (Cinzel, entra subindo 12 px em 400 ms). Some sozinha em 2500 ms, ou antes por clique ou Esc, e deixa a tela como hoje (com "Você é campeão mundial"). Sem efeitos, ou ao abrir um Mundial já terminado, a cena não aparece. O painel tem `role="status"` com o texto do título, para o leitor de tela ouvir uma vez.
- [ ] **Step 4: `npm test`, tsc, lint.** Commit `feat(world): champion moment`.

### Task 6: Início e conferência final

**Files:**
- Modify: `frontend/app/page.tsx`, `frontend/app/globals.css` (só se o fundo precisar de classe global)
- Modify: `CLAUDE.md` (uma linha sobre `lib/motion.ts` e a chave valendo para o site inteiro)

**Interfaces:**
- Consumes: `PlayerCard` `dealt`, `dealDelay`, `useEffectsOn`.

- [ ] **Step 1: Teste que falha** (em `draft.test.mjs`, que já lê o `PlayerCard`): `app/page.tsx` contém `dealt=`.
- [ ] **Step 2: Rodar e ver falhar.**
- [ ] **Step 3: Início.** As três cartas recebem `dealt={on ? dealDelay(i) : undefined}` (vira cliente só o trecho das cartas, se a página for servidor). O topo ganha fundo `linear-gradient(90deg, #3fc1e01f, transparent 35%, transparent 65%, #e8574f1f), linear-gradient(#010a13cc, #010a13cc), url(/img/rift.webp) center / cover`.
- [ ] **Step 4: `npm test`, tsc, lint.** Commit `feat(home): cards deal in over the map`.
- [ ] **Step 5: Conferência no navegador** num build isolado (copiar `app components lib tests public` para a pasta de rascunho e `NEXT_PUBLIC_API_URL=http://localhost:8001 npx next build` lá; API de teste na 8001 sobre um banco `ff15_test*`). Em 360 e 1280 px, com efeitos ligados e desligados: draft inteiro, inclusive os cinco itens do Review Focus; uma rodada do Mundial; um Mundial até a final; início; uma liga. Esperado: nada piscando, nenhum clique perdido, nenhuma cena com efeitos desligados.
- [ ] **Step 6: Commit** da linha do `CLAUDE.md`.
