# Partida ao vivo: plano de construção

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A pessoa assiste à própria partida, jogo a jogo, no Mundial e na Partida rápida, com lances criados pelo servidor.

**Architecture:** O servidor sorteia o vencedor como hoje e, com outro sorteio, cria a lista de lances de cada jogo; placar e textos saem dessa lista. No frontend, `lib/live.ts` transforma lances em placar por instante e `lib/scene.ts` move os jogadores, os dois sem React nem DOM. Um componente em tela cheia desenha e é usado pelas duas rotas.

**Tech Stack:** FastAPI, numpy, Next.js 15, React 19, Canvas 2D, `node --test`.

**Spec:** `docs/superpowers/specs/2026-12-21-partida-ao-vivo-design.md`. Leia os dois. O protótipo `docs/mockups/partida-ao-vivo/index.html` decide dúvidas de ritmo, movimento e aparência.

## Global Constraints

- Branch `feat/redesign-visual`, só commits locais. Push, PR e merge só com pedido do usuário.
- Nenhuma dependência nova e nenhuma migração de banco.
- Todas as regras visuais e de texto do plano `2026-12-21-redesign-visual.md` (Global Constraints) valem aqui: cores, fontes, vocabulário, botão só com texto, sem selo, seta, emoji ou "OVR", 360 a 1440 px sem rolagem lateral, contraste 4,5:1.
- Azul do seu lado `#3fc1e0`, vermelho do adversário `#e8574f`. Vitória e derrota sempre em palavra.
- O vencedor de cada jogo não muda para a mesma semente.
- Nenhum clarão pisca mais de três vezes por segundo no mesmo ponto.
- Um jogo dura de 25 a 40 segundos na velocidade normal.
- Módulos testados de `frontend/lib/` usam import relativo com extensão; `import type` pode usar `@/`.
- `pytest` só com `DATABASE_URL=postgresql://ff15:ff15@localhost:5432/ff15_test` (ou `_test2`), nunca no banco `ff15`. A suíte completa roda em duas metades ao mesmo tempo: `--ignore=tests/manager` em `ff15_test` e `tests/manager` em `ff15_test2`.
- O build do frontend roda em cópia isolada, nunca no `.next` do servidor do usuário.
- Commits terminam com `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus

1. **Mundial em andamento criado antes desta mudança:** partidas sem lances abrem no resumo, sem "Assistir de novo" e sem erro. (Tarefas 2 e 3)
2. **Seu time como lado B no servidor:** ele continua azul, embaixo à esquerda, com os abates dele. (Tarefa 3)
3. **Spoiler:** nem a tela, nem o leitor de tela, nem o chaveamento mostram o resultado antes do fim. (Tarefa 7)
4. **Aba escondida e aparelho lento:** o jogo não pula lances nem termina sozinho com a aba escondida. (Tarefas 4 e 5)
5. **Pular no meio de uma luta:** placar final igual ao de quem assistiu, sem jogador preso como morto. (Tarefas 3 e 5)

## Arquivos

| Caminho | Papel |
|---|---|
| `backend/src/simulation/domain/timeline.py` (novo) | Cria os lances de um jogo |
| `backend/src/simulation/domain/entities.py` | `Kill`, `TimelineEvent`; `timeline` em `GameResult` e `GameNarrative` |
| `backend/src/simulation/domain/narrative.py` | Placar, duração e textos a partir dos lances |
| `backend/src/simulation/application/match_simulator.py` | Chama `build_timeline` com sorteio próprio |
| `backend/src/simulation/infrastructure/sqlalchemy/chemistry_roster_source.py` | Titulares com posição, nome, time e ano |
| `backend/src/manager/...` e `interfaces/api/routers/{manager,simulation}.py` | `rosters` guardado e devolvido |
| `frontend/lib/live.ts` (novo) | Lances em placar por instante |
| `frontend/lib/arena.ts` (novo) | Imagem do mapa e todas as posições, em um lugar só |
| `frontend/lib/scene.ts` (novo) | Movimento, câmera e efeitos, sem DOM |
| `frontend/lib/effects.ts` (novo) | Preferência de efeitos |
| `frontend/components/live/LiveMatch.tsx`, `LiveMatch.module.css`, `draw.ts` (novos) | A tela e o desenho |
| `frontend/lib/match.ts`, `components/MatchResult.tsx`, `app/simulation/page.tsx`, `app/manager/page.tsx`, `components/manager/TournamentScreen.tsx` | Ligação |

---

## Etapa 1: servidor

### Task 1: Lances de cada jogo

**Files:**
- Create: `backend/src/simulation/domain/timeline.py`, `backend/tests/simulation/domain/test_timeline.py`
- Modify: `backend/src/simulation/domain/entities.py`, `backend/src/simulation/domain/narrative.py`, `backend/src/simulation/application/match_simulator.py`, `backend/src/manager/application/tournament_simulator.py`
- Test: `backend/tests/simulation/domain/test_narrative.py`, `backend/tests/simulation/application/test_match_simulator.py`

**Interfaces:**
- Produces, em `entities.py` (dataclasses congeladas):
  - `Kill(side: str, killer: str, victim: str, assists: list[str])`: `side` é `"a"` ou `"b"`, de quem abate; as posições são `Role.value`.
  - `TimelineEvent(minute: float, kind: str, side: str, place: str, kills: list[Kill] = [], stolen: bool = False, gold: int = 0)`
  - `GameResult.timeline: list[TimelineEvent] = []` e `GameNarrative.timeline: list[TimelineEvent] = []`
- Produces, em `timeline.py`: `build_timeline(probs: list[float], winner_is_a: bool, overalls_a: dict[Role, float], overalls_b: dict[Role, float], rng: np.random.Generator) -> list[TimelineEvent]`; `probs` é o `win_probability_a` das três fases.
- Mantém: `build_games_narrative(games, label_a, label_b)` e `build_narrative_log(games, wins_a, wins_b, label_a, label_b)`.
- Remove: `describe_game`, `_close`, `_minute_mark`, `MINUTE_MARK_BASE`, `MINUTE_MARK_SLOPE` e `build_manager_narrative_log`. Os textos deles contradiriam os lances.

- [ ] **Step 1: Travar os vencedores de hoje**, antes de mexer no simulador, em `test_match_simulator.py`:

```python
def test_winners_for_known_seeds_never_change():
    sim = _sim(_flat_overalls(72), _flat_overalls(70),
               _roster(1, splits=0, country="KR"), _roster(2, splits=0, country="KR"))
    got = ["".join("A" if g.winner_is_a else "B"
                   for g in sim.simulate(1, 2, MatchFormat.BO5, seed=s).games)
           for s in range(12)]
    assert got == ["AAA", "ABABA", "AABA", "AABA", "BABAA", "BBAAA",
                   "AAA", "ABBAA", "ABABB", "BAABB", "BABAA", "AAA"]
```

Run: `pytest tests/simulation/application/test_match_simulator.py -q`
Expected: PASS. É uma trava: passa agora e tem de continuar passando.

- [ ] **Step 2: Escrever `test_timeline.py`**. `_games()` gera 300 sementes para cada par de notas `(70,70) (95,60) (60,95) (80,78) (99,40)`, com `probs = [1/(1+10**(-x/12)) for x in (d, d*1.5, d*1.8)]`, `d = A - B`, e vencedor `np.random.default_rng(seed).random() < probs[2]`. Um teste por regra da spec:

```python
def test_events_are_in_order_and_end_with_the_winner_at_the_nexus():
    for win, events in _games():
        minutes = [e.minute for e in events]
        assert minutes == sorted(set(minutes))
        assert (events[-1].kind, events[-1].side, events[-1].place) == ("nexus", win, "base")

def test_size_kills_and_duration_stay_in_range():
    for _, events in _games():
        assert 10 <= len(events) <= 16
        assert 8 <= sum(len(e.kills) for e in events) <= 26
        assert 24 <= events[-1].minute <= 40

def test_nobody_acts_while_dead():
    for _, events in _games():
        back = {}
        for e in events:
            for k in e.kills:
                other = "b" if k.side == "a" else "a"
                acting = [(k.side, k.killer), (other, k.victim), *((k.side, r) for r in k.assists)]
                assert all(back.get(p, 0) <= e.minute for p in acting)
                assert k.killer not in k.assists
                back[(other, k.victim)] = e.minute + 0.2 + 0.02 * e.minute

def test_towers_fall_up_to_three_per_lane_and_one_lane_is_open():
    for win, events in _games():
        fallen = Counter((e.side, e.place) for e in events if e.kind == "tower")
        assert max(fallen.values()) == 3
        assert any(side == win and n == 3 for (side, _), n in fallen.items())

def test_objectives_respect_their_minutes():
    for _, events in _games():
        assert all(e.minute >= 5 for e in events if e.kind == "dragon")
        assert all(e.minute >= 20 for e in events if e.kind == "baron")

def test_winner_finishes_ahead_in_gold():
    for win, events in _games():
        assert events[-1].gold * (1 if win == "a" else -1) > 0

def test_same_seed_repeats_and_other_seed_differs():
    assert _one(seed=5) == _one(seed=5)
    assert _one(seed=5) != _one(seed=6)

def test_there_are_comebacks():
    behind = sum(min(e.gold * (1 if win == "a" else -1) for e in events) < -1500
                 for win, events in _games())
    assert behind > 0.1 * len(_games())
```

- [ ] **Step 3: Rodar e ver falhar**

Run: `pytest tests/simulation/domain/test_timeline.py -q`
Expected: FAIL, `ModuleNotFoundError: src.simulation.domain.timeline`

- [ ] **Step 4: Implementar.** O algoritmo do Anexo A foi testado em 15.000 jogos com estas regras. Passe-o para `timeline.py` com os dataclasses vindos de `entities.py`, `Role` no lugar das strings e nomes por extenso, sem mudar números nem ordem dos sorteios. Em `MatchSimulator.simulate`, depois de sortear o vencedor, preencha `timeline` com `np.random.default_rng([seed, n, 1])`; o `rng` do vencedor não é usado para mais nada.

- [ ] **Step 5: Conferir**

Run: `pytest tests/simulation/domain/test_timeline.py tests/simulation/application/test_match_simulator.py -q`
Expected: PASS, inclusive a trava do Step 1

- [ ] **Step 6: Testes dos textos** em `test_narrative.py`, no lugar dos de `describe_game` e `_minute_mark`. Use um jogo com lances escritos à mão: A abate 1 aos 4 min; B faz o dragão aos 9; B abate 2 aos 16; B faz o Barão aos 22 sem abates; A vence a luta de 28 por 4 a 1; A derruba o Nexus aos 30,4. Ouro: 300, 0, -700, -2500, 200, 1000.

```python
def test_score_and_length_come_from_the_events():
    [g] = build_games_narrative([game], "T1", "GEN")
    assert (g.kills_winner, g.kills_loser, g.duration_min) == (5, 3, 30)
    assert g.timeline == game.timeline

def test_acts_tell_only_what_happened():
    [g] = build_games_narrative([game], "T1", "GEN")
    assert [a.description for a in g.acts] == [
        "Rotas equilibradas, com 1 abate para T1 e 0 para GEN.",
        "T1 ficou sem dragões e GEN fez 1. GEN fez o Barão aos 22 min.",
        "T1 estava atrás no ouro e virou: venceu a última luta por 4 a 1 e derrubou o Nexus aos 30 min.",
    ]

def test_log_has_one_line_per_game_plus_the_series():
    assert build_narrative_log([game], 1, 0, "T1", "GEN") == [
        "Jogo 1: T1 venceu em 30 min, com 5 abates a 3.", "Série: T1 1-0 GEN."]
```

Regras dos textos: Rotas usa os lances até 13,5 min e, com 500 de ouro ou mais de vantagem, diz "{time} saiu na frente nas rotas, com {n} abates a {m}.". Objetivos usa todos os dragões e o Barão ("roubou o Barão" quando `stolen`). Luta final diz "estava atrás no ouro e virou" se o vencedor esteve 1.500 ou mais atrás; senão, "{time} venceu a última luta por…". Singular e plural corretos. Minuto arredondado com `round`.

- [ ] **Step 7: Ver falhar, implementar e apagar o que sobrou.** `TournamentSimulator.simulate_match` passa a usar `sim.narrative_log` e `sim.games_narrative`. Em `test_tournament_simulator.py`, nada deve esperar os textos antigos.

Run: `pytest tests/simulation tests/manager/application -q && ruff check .`
Expected: PASS e `All checks passed!`; `grep -rn "MINUTE_MARK\|describe_game\|build_manager_narrative_log" src tests` sem resultado

- [ ] **Step 8: Commit** `feat(simulation): build each game from a list of events`

### Task 2: Times na resposta e no registro do Mundial

**Files:**
- Modify: `backend/src/simulation/infrastructure/sqlalchemy/chemistry_roster_source.py`, `backend/src/simulation/application/ports.py`, `backend/src/manager/application/tournament_service.py`, `backend/src/manager/application/tournament_simulator.py`, `backend/src/manager/domain/tournament.py`, `backend/interfaces/api/routers/simulation.py`, `backend/interfaces/api/routers/manager.py`
- Test: `backend/tests/simulation/infrastructure/test_chemistry_roster_source.py`, `backend/tests/manager/application/test_tournament_simulator.py`, `backend/tests/manager/application/test_tournament_service.py`, `backend/tests/manager/domain/test_tournament.py`, `backend/tests/interfaces/test_simulation_api.py`

**Interfaces:**
- Consumes: `GameNarrative.timeline` (Tarefa 1).
- Produces:
  - Cada dict de `ChemistryRosterSource.roster()` ganha `role: str`, `handle: str`, `team: str` (nome do time) e `year: int`.
  - `lineup(roster: list[dict]) -> list[dict]` em `ports.py`: só essas quatro chaves, na ordem de `ROLES`.
  - `TournamentMatch.rosters: dict | None = None` e `SimulateOut.rosters: dict`, no formato `{"a": [...], "b": [...]}`.

- [ ] **Step 1: Testes que falham**

```python
# test_chemistry_roster_source.py, no teste que já confere os cinco titulares
assert [p["role"] for p in roster] == ["TOP", "JUNGLE", "MID", "ADC", "SUPPORT"]
assert all(p["handle"] and p["team"] and p["year"] == 2024 for p in roster)

# test_tournament_simulator.py; as duas listas do topo ganham as quatro chaves e
# _play(team_a_id, team_b_id) monta o simulador como nos testes vizinhos, joga uma MD3 com seed=42 e devolve a partida
def test_user_match_keeps_events_and_rosters():
    match = _play(team_a_id=101, team_b_id=0)
    assert all(g["timeline"][-1]["kind"] == "nexus" for g in match.games_narrative)
    assert [p["handle"] for p in match.rosters["b"]] == [p["handle"] for p in user_roster]
    json.dumps(asdict(match))

def test_other_matches_do_not_store_events():
    match = _play(team_a_id=101, team_b_id=102)
    assert match.rosters is None
    assert all(g["timeline"] == [] for g in match.games_narrative)

# test_tournament_service.py: o elenco do usuário vem das cartas escolhidas
def test_user_roster_carries_card_names():  # captured: kwargs que a factory recebeu; card: primeira carta escolhida
    first = captured["user_roster"][0]
    assert (first["role"], first["handle"], first["team"], first["year"]) == (
        card.role.value, card.handle, card.team_name, card.season_year)

# test_tournament.py
def test_old_state_without_rosters_still_loads():
    data = to_dict(state); [m.pop("rosters") for m in data["matches"]]
    assert all(m.rosters is None for m in from_dict(data).matches)

# test_simulation_api.py, no teste que já confere games_narrative
assert len(body["rosters"]["a"]) == len(body["rosters"]["b"]) == 5
assert body["games_narrative"][0]["timeline"][-1]["kind"] == "nexus"
```

- [ ] **Step 2: Rodar e ver falhar**

Run: `pytest tests/simulation/infrastructure tests/manager tests/interfaces/test_simulation_api.py -q`
Expected: FAIL com `KeyError: 'role'` e atributo `rosters` ausente

- [ ] **Step 3: Implementar.** No serviço, junte a cada item de `get_player_roster_data(picked_ids)` os dados de `cards_map[pid]`; as duas listas seguem a ordem de `picked_ids`. `simulate_match` guarda `rosters` só quando 0 está na partida e zera `timeline` nas outras. Leve `rosters` por `from_dict`, `TournamentMatchOut` e `_match_out`.

- [ ] **Step 4: Suíte completa nas duas metades, `ruff check .` e `alembic check`**

Expected: tudo PASS, sem migração pendente

- [ ] **Step 5: Commit** `feat(api): return lineups and game events`

---

## Etapa 2: Partida rápida ao vivo

### Task 3: Placar por instante

**Files:**
- Create: `frontend/lib/live.ts`, `frontend/tests/lib/live.test.mjs`
- Modify: `frontend/lib/types.ts`, `frontend/lib/match.ts`, `frontend/tests/lib/match.test.mjs`

**Interfaces:**
- Consumes: `timeline` e `rosters` da API.
- Produces, em `types.ts`: `TimelineKill`, `TimelineEvent`, `LineupPlayer {role, handle, team, year}`; campos opcionais `timeline` em `GameNarrative` e `rosters` em `TournamentMatch` e `SimulatedMatch`.
- Produces, em `live.ts`:
  - `type SideId = "a" | "b"`. Em todo o frontend, `a` é o lado azul.
  - `LiveView { names: Record<SideId, string>; lineups: Record<SideId, LineupPlayer[]>; games: LiveGame[]; userIsA: boolean }`
  - `LiveGame { number: number; winner: SideId; events: TimelineEvent[] }`
  - `liveView(names, rosters, games, swap: boolean, userIsA: boolean): LiveView | null`: `null` se faltar elenco de cinco ou lances em qualquer jogo. `swap` troca lados dos lances, abates e sinal do ouro.
  - `Beat { event: TimelineEvent; travel: number; start: number; end: number; killTimes: number[] }`
  - `Script { beats: Beat[]; duration: number }` e `buildScript(game: LiveGame): Script`, em segundos.
  - `scoreAt(script, t): Score`, com `Score { minute; gold; kills; towers; dragons; players: Record<SideId, Record<Role, {k, d, a}>>; log: LogLine[] }`; `kills`, `towers` e `dragons` são `Record<SideId, number>`.
  - `eventLines(beat, live): LogLine[]`, com `LogLine { time: number; minute: number; side: SideId; text: string }`.
- Produces, em `match.ts`: `MatchView.live: LiveView | null`, preenchido por `worldMatch` e `quickMatch`.

Tempos, medidos no protótipo: começo 2 s; viagem 0,85 s, ou 1,5 s para dragão e Barão; luta `0,55 + 0,42 × abates`, mais 0,5 s com equipe eliminada; Barão mais 0,5 s; dragão 1,1 s; torre 0,7 s; Nexus 2 s; intervalo de 0,95 s. Torres seguidas do mesmo lado e da mesma rota, a menos de 0,3 min uma da outra, usam intervalo de 0,2 s. Se a soma sair de 25 a 40 s, todos os tempos são multiplicados pelo mesmo fator para caber.

- [ ] **Step 1: Testes que falham**, com um jogo fixo de 12 lances em `tests/lib/live-game.mjs`:

```js
test("cada jogo cabe entre 25 e 40 segundos e os tempos só avançam", ...)      // jogo curto, normal e com 16 lances e 24 abates
test("no fim, o placar é a soma dos lances", ...)                              // kills, towers, dragons, k/d/a e gold do último lance
test("antes do primeiro lance tudo está zerado", ...)
test("o relógio nunca anda para trás e termina no minuto do Nexus", ...)       // amostra a cada 0,1 s
test("com seu time no lado B, os lados e o ouro são trocados", ...)            // liveView(..., swap = true)
test("sem elenco ou sem lances não há partida para assistir", ...)            // null nos três casos: rosters ausente, 4 jogadores, timeline []
test("os lances viram frases", () => assert.deepEqual(texts, [
  "Razork eliminou Canyon", "Seu time abateu o dragão", "Gen.G roubou o Barão",
  "Gen.G derrubou uma torre", "Gen.G destruiu o Nexus"]))
```

Em `match.test.mjs`: `worldMatch(asB…)` com lances devolve `live.names.a === "Seu time"` e `live.userIsA === true`; os testes atuais, sem lances, recebem `live: null`; `quickMatch` devolve `userIsA: false`.

- [ ] **Step 2: Ver falhar.** Run: `npm test`. Expected: FAIL, `Cannot find module …/lib/live.ts`
- [ ] **Step 3: Implementar.** `scoreAt` é calculado do zero a partir de `t`, sem estado guardado. É isso que garante que pular e assistir dão o mesmo placar.
- [ ] **Step 4: Conferir.** Run: `npm test && npx tsc --noEmit`. Expected: PASS
- [ ] **Step 5: Commit** `feat(live): turn game events into a timed script`

### Task 4: Movimento

**Files:**
- Create: `frontend/lib/arena.ts`, `frontend/lib/scene.ts`, `frontend/lib/effects.ts`, `frontend/tests/lib/scene.test.mjs`, `frontend/tests/lib/effects.test.mjs`

**Interfaces:**
- Consumes: `Script`, `Beat`, `SideId` (Tarefa 3).
- Produces:
  - `arena.ts`: `MAP_SRC = "/img/rift.webp"`, `BASE`, `NEXUS`, `TOWERS`, `LANE_PATHS`, `RIVER`, `BARON`, `DRAGON`, `HOME`, `JUNGLE_ROUTE`, `PLACES`, em % do mapa, com os valores do protótipo.
  - `scene.ts`: `createScene(script: Script, effects: boolean): Scene`; `stepScene(scene, t: number, dt: number): void`; `Scene { players: ScenePlayer[]; camera: {x, y, zoom}; fallen: Set<string>; pit: "dragon" | "baron" | null; bolts; rings; sparks; announcement: {title, detail, side} | null; flash: number }`; `ScenePlayer { side, role, x, y, dead: boolean, fighting: boolean, hitAt: number }`.
  - `effects.ts`: `readEffects(storage, prefersReduced: boolean): boolean` e `saveEffects(storage, on: boolean): void`, chave `ff15_effects`, valores `on` e `off`.

- [ ] **Step 1: Testes que falham**

```js
test("ninguém sai do mapa nem fica sem posição", ...)                 // jogo inteiro a dt 1/60 e a dt 0,25: x e y finitos, entre 0 e 100
test("os dois times chegam ao dragão antes de ele cair", ...)         // no fim do beat, 2 ou mais vivos de cada lado a até 16 do DRAGON
test("quem vai ao objetivo passa pelo rio", ...)                      // durante a viagem, o meio fica a até 9 de algum ponto de RIVER
test("quem perdeu o dragão recua", ...)                               // 0,5 s depois, a distância média do perdedor ao poço aumentou
test("quem morre volta antes do próximo lance em que age", ...)       // em todo beat, matador, vítima e assistentes estão vivos no start
test("sem efeitos não há câmera, partículas nem clarão", ...)         // zoom 1 e listas vazias durante todo o jogo
test("ninguém pisca mais de três vezes por segundo", ...)             // hitAt muda no máximo 3 vezes em qualquer janela de 1 s
test("só lances grandes viram anúncio", ...)                          // primeiro abate, primeiro dragão de cada lado, Barão, cinco abates de um lado, Nexus
test("a escolha salva vale mais que a do sistema", ...)               // e storage que lança erro cai na preferência do sistema
```

- [ ] **Step 2: Ver falhar.** Run: `npm test`. Expected: FAIL, módulos ausentes
- [ ] **Step 3: Implementar** com base nas funções `juntar`, `passo`, `explode`, `onda` e `noCaminho` do protótipo. Diferenças: os abates vêm do roteiro; `t` manda, e um `dt` acima de 0,05 é dividido em passos de até 0,05; a morte dura até o próximo lance em que a pessoa age ou 2,6 s, o que vier antes; no Nexus o perdedor não volta. Fagulhas podem usar `Math.random`; posições não.
- [ ] **Step 4: Conferir.** Run: `npm test && npx tsc --noEmit`. Expected: PASS
- [ ] **Step 5: Commit** `feat(live): move players, camera and river fights`

### Task 5: A tela da partida

**Files:**
- Create: `frontend/components/live/LiveMatch.tsx`, `frontend/components/live/LiveMatch.module.css`, `frontend/components/live/draw.ts`
- Test: `frontend/tests/components/live.test.mjs`

**Interfaces:**
- Consumes: Tarefas 3 e 4; `PlayerPhoto` com `shape="round"`; `Button`.
- Produces: `<LiveMatch live={LiveView} onFinish={() => void} />`. `draw.ts` exporta `drawMap(ctx, size, scene, t, script, gold)` e `drawGold(ctx, width, height, script, t)`.

Comportamento:
- `<dialog>` aberto com `showModal()`, ocupando a tela toda, com nome acessível "Partida ao vivo, {a} contra {b}". Esc faz o mesmo que "Ver resultado".
- Um `requestAnimationFrame` por tela. O tempo do jogo fica em ref. Posições vão direto ao `style.transform`; o React só redesenha quando o placar ou o anúncio muda.
- `visibilitychange` pausa ao esconder. Ao voltar, continua só se a pessoa não tinha pausado.
- Controles: "Pausar"/"Continuar", "Acelerar"/"Velocidade normal" (2,5×), "Pular para o fim", "Ver resultado", "Reduzir efeitos"/"Ligar efeitos". A velocidade continua no jogo seguinte.
- Fim do jogo: "Vitória" ou "Derrota" se `userIsA`, senão "{time} venceu"; placar da série; botão "Próximo jogo" ou, no último, "Ver resultado", com foco nele.
- Situação da série no placar: "Jogo 2, 1 x 0", só com jogos já assistidos. A quantidade de jogos da série nunca aparece antes.
- Lista de lances em `<ol aria-live="polite">`; mapa e gráfico com `aria-hidden`.
- Imagem do jogador que falha troca para o anônimo (`onError` em `PlayerPhoto`, que passa a ser componente de cliente).
- Medidas, cores e pontos de quebra (1000 e 560 px) iguais aos do protótipo.

- [ ] **Step 1: Teste de código que falha**, no estilo de `card.test.mjs`: `LiveMatch.tsx` usa `showModal`, `visibilitychange`, `cancelAnimationFrame`, `aria-live="polite"` e `readEffects`; não contém `games.length` em texto visível nem `Math.random`.
- [ ] **Step 2: Ver falhar.** Run: `npm test`. Expected: FAIL, arquivo ausente
- [ ] **Step 3: Implementar**
- [ ] **Step 4: Conferir.** Run: `npm test && npx tsc --noEmit && npm run lint`. Expected: PASS
- [ ] **Step 5: Commit** `feat(live): add the live match screen`

### Task 6: Ligar à Partida rápida

**Files:**
- Modify: `frontend/app/simulation/page.tsx`, `frontend/components/MatchResult.tsx`

**Interfaces:**
- Consumes: `MatchView.live`, `<LiveMatch>`.
- Produces: `MatchResult` ganha `onReplay?: () => void`, que mostra o link "Assistir de novo" abaixo do placar.

- [ ] **Step 1: Implementar.** Depois da resposta, com `view.live`, abre `<LiveMatch key={match_id}>` e o resumo só é montado em `onFinish`. Sem `live`, o resumo abre direto. "Assistir de novo" reabre a mesma partida do jogo 1. "Jogar de novo" abre a partida nova.
- [ ] **Step 2: Verificação padrão.** Run: `npm test && npx tsc --noEmit && npm run lint` e o build isolado. Expected: sem erro
- [ ] **Step 3: Ver na tela**, com API de teste na porta 8001 e o site do usuário intocado, em 1280, 820 e 360 px:
  - MD1 e MD3 inteiras: placar do último instante igual ao do resumo em cada jogo;
  - pausar, acelerar, pular no meio de uma luta, ver resultado, Esc e assistir de novo;
  - só teclado: foco preso na partida e devolvido à página;
  - efeitos ligados e reduzidos, e a escolha mantida ao recarregar;
  - cerca de 60 quadros por segundo no computador, sem erro no console e sem rolagem lateral;
  - clique duplo em "Jogar partida" envia um pedido só.
- [ ] **Step 4: Commit** `feat(simulation): watch the quick match live`

**Parada para o usuário ver no site.**

---

## Etapa 3: Mundial ao vivo

### Task 7: Mundial sem revelar o resultado

**Files:**
- Modify: `frontend/app/manager/page.tsx`, `frontend/components/manager/TournamentScreen.tsx`, `CLAUDE.md`, `docs/BACKLOG.md`, `frontend/app/como-jogar/page.tsx`
- Test: `frontend/tests/components/live.test.mjs`

**Interfaces:**
- Consumes: `<LiveMatch>`, `MatchResult.onReplay`, `worldMatch().live`.
- Produces: `TournamentScreen` troca `onPlay` por `onPlay: () => Promise<RoundPlayResult | null>` e ganha `onUpdate: (t: Tournament) => void`.

- [ ] **Step 1: Teste de código que falha:** em `app/manager/page.tsx`, `playRound` não chama `setTournament`; em `TournamentScreen.tsx`, `onUpdate(` aparece no caminho de `onFinish` e no caminho sem `live`.
- [ ] **Step 2: Ver falhar.** Run: `npm test`. Expected: FAIL
- [ ] **Step 3: Implementar.** `play()` guarda a resposta e abre a partida; `onFinish` chama `onUpdate`, depois abre o resumo. Sem partida da pessoa na rodada, ou sem `live`, atualiza na hora, como hoje. "Ver partida" abre o resumo, com `onReplay` só quando há `live`. O nome dos adversários vem do estado anterior, que já tem os times.
- [ ] **Step 4: Documentos.** `CLAUDE.md`: `components/live/`, os três módulos de `lib/` e `timeline.py`; `games_narrative` e `rosters` na descrição do Mundial. `BACKLOG.md`: a partida progressiva passa a concluída e entram draft animado, Mundial com ambiente, inglês e cartão de compartilhar, som e fotos dos demais jogadores. Como jogar: uma frase dizendo que a partida pode ser assistida ou pulada.
- [ ] **Step 5: Verificação padrão e build isolado.** Expected: sem erro
- [ ] **Step 6: Ver na tela** um Mundial completo, do primeiro grupo à final MD5:
  - antes do fim da partida, nem a tela nem a árvore de acessibilidade contêm o resultado ou a tabela nova;
  - recarregar no meio: Mundial atualizado, "Ver partida" com "Assistir de novo" e nenhuma rodada jogada a mais;
  - seu time como lado B: azul, embaixo à esquerda;
  - Mundial antigo, sem lances: resumo direto;
  - 1280, 820 e 360 px, teclado e efeitos reduzidos.
- [ ] **Step 7: Suíte do backend nas duas metades e commit** `feat(manager): watch world championship matches live`

**Depois:** a revisão final da branch inteira, que ainda falta para o redesign, cobre as duas entregas de uma vez.

---

## Anexo A: algoritmo dos lances

Testado em 15.000 jogos com cinco pares de notas: nenhuma regra quebrada, de 13 a 16 lances, de 8 a 24 abates (média 15), de 26 a 39,5 minutos e 20% de viradas.

```python
ROLES = ("TOP", "JUNGLE", "MID", "ADC", "SUPPORT")
LANES = ("top", "mid", "bot")
MIN_GAP = 1.2
KILL_WEIGHT = {"TOP": 1.0, "JUNGLE": 1.0, "MID": 1.3, "ADC": 1.4, "SUPPORT": 0.4}
PRESENT = {"top": ("TOP", "JUNGLE"), "mid": ("MID", "JUNGLE"), "bot": ("ADC", "SUPPORT", "JUNGLE")}
GOLD = {"kill": 300, "tower": 650, "dragon": 300, "baron": 1800}
FAVOR = 0.75

@dataclass(frozen=True)
class Kill:
    side: str; killer: str; victim: str; assists: list[str]
@dataclass(frozen=True)
class TimelineEvent:
    minute: float; kind: str; side: str; place: str
    kills: list[Kill] = field(default_factory=list); stolen: bool = False; gold: int = 0

def _other(s): return "b" if s == "a" else "a"

def _kills(rng, side, won, lost, place, late, power):
    group = ROLES if late else PRESENT.get(place, ROLES)
    alive = {"a": list(group), "b": list(group)}
    order = [side] * won
    for _ in range(lost):
        order.insert(int(rng.integers(0, len(order))), _other(side))
    out = []
    for s in order:
        mine, theirs = alive[s], alive[_other(s)]
        w = np.array([KILL_WEIGHT[r] * power[s][r] ** 2 for r in mine])
        killer = mine[int(rng.choice(len(mine), p=w / w.sum()))]
        victim = theirs.pop(int(rng.integers(0, len(theirs))))
        rest = [r for r in mine if r != killer]
        n = int(rng.integers(0, min(len(rest), 3) + 1))
        assists = [str(r) for r in rng.choice(rest, size=n, replace=False)] if n else []
        if "SUPPORT" in rest and "SUPPORT" not in assists and rng.random() < 0.6:
            assists.append("SUPPORT")
        out.append(Kill(s, killer, victim, assists))
    return out

def build_timeline(probs, winner_is_a, overalls_a, overalls_b, rng):
    win = "a" if winner_is_a else "b"
    power = {"a": overalls_a, "b": overalls_b}
    lead = ["a" if rng.random() < p else "b" for p in probs[:2]] + [win]
    end = float(np.clip(38 - 12 * min(abs(2 * probs[2] - 1), 1) + rng.uniform(-2, 2), 26, 39.5))
    favored = lambda s: s if rng.random() < FAVOR else _other(s)
    # (fase, tipo, lado); a ordem é a do jogo e os minutos vêm depois
    early = [("fight", favored(lead[0])), ("dragon", favored(lead[0])), ("fight", lead[0]), ("tower", lead[0])]
    extra = int(rng.integers(0, 3))
    if extra == 0: early.insert(1, ("fight", favored(lead[0])))
    mid = [("fight", lead[1]), ("dragon", favored(lead[1])), ("tower", lead[1])]
    if extra == 1: mid.append(("fight", favored(lead[1])))
    if extra == 2: mid.append(("tower", favored(lead[1])))
    baron = favored(win)
    late = [("baron", baron), ("tower", baron), ("fight", win), ("tower", win), ("nexus", win)]
    if end > 33: late.insert(2, ("fight", favored(win)))
    fallen = {"a": dict.fromkeys(LANES, 0), "b": dict.fromkeys(LANES, 0)}
    # rota que o vencedor leva até o fim
    path = LANES[int(rng.integers(0, 3))]
    minutes = _minutes(rng, len(early), 2.5, 12.5, first_dragon=[k for k, _ in early].index("dragon"))
    minutes += _minutes(rng, len(mid), 14, 19.5)
    minutes += _minutes(rng, len(late), 21, end)
    minutes[-1] = end
    gold = 0; events = []
    plan = early + mid + late
    for i, ((kind, side), minute) in enumerate(zip(plan, minutes, strict=True)):
        phase = 0 if i < len(early) else 1 if i < len(early) + len(mid) else 2
        kills, stolen, place = [], False, "river"
        if kind in ("fight", "baron"):
            last = kind == "fight" and i == len(plan) - 3
            place = "river" if kind == "baron" else "mid" if last else ("top", "mid", "bot", "river")[int(rng.integers(0, 4))] if phase else LANES[int(rng.integers(0, 3))]
            won, lost = ((1, 0), (2, int(rng.integers(0, 3))), (int(rng.integers(2, 4)), int(rng.integers(0, 2))))[phase]
            if phase == 0 and rng.random() < 0.3: won = 2
            if last: won, lost = int(rng.integers(4, 6)), int(rng.integers(0, 3))
            if kind == "baron":
                won, lost = int(rng.integers(0, 3)), int(rng.integers(0, 2)); lost = min(lost, won)
                stolen = (gold > 1500) != (side == "a") and abs(gold) > 1500 and rng.random() < 0.5
            kills = _kills(rng, side, won, lost, place, phase > 0, power)
        elif kind in ("tower", "nexus"):
            down = fallen[_other(side)]
            if kind == "tower":
                options = [l for l in LANES if down[l] < 3]
                place = path if side == win and phase and down[path] < 3 else options[int(rng.integers(0, len(options)))]
                down[place] += 1
            else: place = "base"
        sign = 1 if side == "a" else -1
        for k in kills:
            s = 1 if k.side == "a" else -1
            behind = max(0, -s * gold)
            gold += s * int(GOLD["kill"] + behind * 0.12)
        gold += sign * GOLD.get(kind, 0)
        if kind == "nexus": gold = sign * max(sign * gold, 1000)
        events.append(TimelineEvent(round(minute, 2), kind, side, place, kills, stolen, gold))
        # antes do Nexus, as torres que faltam na rota do vencedor caem no mesmo avanço
        if kind == "tower" and i == len(plan) - 2:
            m = minute
            while down[path] < 3:
                down[path] += 1; gold += sign * GOLD["tower"]; m += 0.25
                events.append(TimelineEvent(round(m, 2), "tower", side, path, [], False, gold))
    return events

def _minutes(rng, n, start, stop, first_dragon=None):
    slack = (stop - start) - MIN_GAP * (n - 1)
    cuts = np.sort(rng.random(n)) * slack
    out = [start + c + MIN_GAP * i for i, c in enumerate(cuts)]
    if first_dragon is not None and out[first_dragon] < 5:
        shift = 5 - out[first_dragon]
        for j in range(first_dragon, n): out[j] += shift
    return [float(x) for x in out]
```

Em 6% dos jogos a última investida do vencedor ajusta o ouro para 1.000 de vantagem, porque ele vence a luta final ainda atrás.
