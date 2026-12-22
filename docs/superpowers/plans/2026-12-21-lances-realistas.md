# Lances realistas: plano de construção

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Os lances de cada jogo seguem a ordem das estruturas e o horário dos objetivos do LoL, com duração, quantidades e ritmo copiados de um jogo real parecido.

**Architecture:**
- Um script lê os CSVs da Oracle's Elixir e grava uma tabela de jogos reais (`game_shapes.json`) dentro do domínio `simulation`.
- `build_timeline` escolhe uma linha dessa tabela pela faixa de desequilíbrio e por quem estava na frente aos 15 minutos. Depois monta os lances em cima de um mapa de estruturas com regras de ordem e de horário.
- O frontend ganha inibidores e torres do Nexus no mapa, três tipos novos de lance e um ritmo de tela que cabe em 25 a 40 segundos.

**Tech Stack:** Python 3.12, numpy, pandas (só no script), Next.js 15, Canvas 2D, `node --test`, pytest.

**Spec:** `docs/superpowers/specs/2026-12-21-lances-realistas-design.md`, que continua `docs/superpowers/specs/2026-12-21-partida-ao-vivo-design.md`. Leia os dois.

## Global Constraints

- Branch `feat/redesign-visual`, que já tem o PR #11 aberto. Commits locais; push só com pedido do usuário.
- Nenhuma dependência nova e nenhuma migração de banco. O pandas já está no ambiente e fica só no script, nunca no domínio.
- O vencedor de cada jogo não muda para a mesma semente: os lances seguem com o sorteio próprio `np.random.default_rng([seed, n, 1])`.
- Nenhuma estrutura fora de ordem, nenhum objetivo antes do horário em que nasce e nenhuma torre externa antes dos 11:00.
- Horários fixos:
  - dragão a partir dos 5:00, renasce 5 min depois de abatido;
  - alma no 4º dragão de um time; Ancião 6 min depois da alma, renasce 6 min depois;
  - Arauto a partir dos 14:00, no ninho do Barão, e só antes dos 20:00;
  - Barão a partir dos 20:00, renasce 6 min depois;
  - inibidor volta 5 min depois de derrubado.
- Ouro novo: inibidor 50, Arauto 300, Ancião 500. Os valores atuais de `GOLD` e `KILL_GOLD` ficam como estão.
- Linhas de lance:
  - "{time} derrubou o inibidor do topo" / "do meio" / "de baixo";
  - "{time} derrubou uma torre do Nexus";
  - "{time} abateu o Arauto";
  - "{time} abateu o Dragão Ancião".
- O placar continua "Torres N, dragões M". Torre do Nexus conta como torre; Ancião não conta como dragão.
- Um jogo dura de 25 a 40 segundos na velocidade normal, e nenhum lance fica mais curto que hoje.
- Valem todas as regras visuais e de texto dos planos `2026-12-21-redesign-visual.md` e `2026-12-21-partida-ao-vivo.md`.
- Testes:
  - módulos testados de `frontend/lib/` usam import relativo com extensão;
  - `pytest` só com `DATABASE_URL=postgresql://ff15:ff15@localhost:5432/ff15_test` (ou `_test2`), nunca no banco `ff15`;
  - a suíte completa roda em duas metades ao mesmo tempo, `--ignore=tests/manager` em `ff15_test` e `tests/manager` em `ff15_test2`.
- O build do frontend roda em cópia isolada, nunca no `.next` do servidor do usuário.
- Commits terminam com `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus

1. **Partida salva antes desta mudança:** sem `inhibitor`, `herald` nem `elder`, abre, desenha e pontua como antes, com as torres de rota no índice de hoje. (Tarefa 3)
2. **Jogo copiado de uma rendição:** o vencedor tem 4 torres e nenhum inibidor; mesmo assim chega ao Nexus pela ordem. (Tarefa 2)
3. **Inibidor que volta:** se o inibidor caiu mais de 5 min antes do avanço final, ele é derrubado de novo antes das torres do Nexus. Na tela, ele reaparece. (Tarefas 2 e 3)
4. **Jogo de mais de 40 minutos com muitos lances:** cabe em 40 segundos sem que nenhum lance encurte. (Tarefa 3)
5. **Seu time como lado B:** inibidores e torres do Nexus caem do lado certo depois da troca de lados. (Tarefa 3)

## Arquivos

| Caminho | Papel |
|---|---|
| `backend/scripts/oe_game_shapes/__main__.py` (novo) | CSVs em tabela de jogos reais |
| `backend/src/simulation/domain/game_shapes.json` (novo, gerado) | A tabela, com crédito à Oracle's Elixir |
| `backend/src/simulation/domain/game_shapes.py` (novo) | Carrega a tabela e escolhe uma linha |
| `backend/src/simulation/domain/timeline.py` | Reescrita: mapa de estruturas e montagem dos lances |
| `backend/src/simulation/domain/entities.py` | Comentário de `kind` com os tipos novos |
| `backend/src/simulation/domain/narrative.py` | Arauto e Ancião em "Objetivos" |
| `backend/scripts/etl_oracles_elixir/download.py` | Google Drive no lugar do endereço morto |
| `frontend/lib/arena.ts` | Inibidores e torres do Nexus |
| `frontend/lib/live.ts` | Tipos novos, linhas e ritmo |
| `frontend/lib/scene.ts`, `frontend/components/live/draw.ts` | Ir até a estrutura certa, desenhar caída e de volta |
| `frontend/tests/lib/live-games.mjs` | Fixtures geradas de novo do `timeline.py` novo |

---

## Etapa 1: servidor

### Task 1: Tabela de jogos reais e download

**Files:**
- Create: `backend/scripts/oe_game_shapes/__init__.py`, `backend/scripts/oe_game_shapes/__main__.py`, `backend/src/simulation/domain/game_shapes.py`, `backend/src/simulation/domain/game_shapes.json`
- Modify: `backend/scripts/etl_oracles_elixir/download.py`
- Test: `backend/tests/scripts/test_oe_game_shapes.py`, `backend/tests/simulation/domain/test_game_shapes.py`, `backend/tests/scripts/test_etl_oracles_elixir.py` (se testar o download)

**Interfaces:**
- Produces:
  - `build_shapes(frame: pandas.DataFrame) -> list[dict]` no script. Recebe as linhas `position == "team"` e devolve uma linha por jogo, do ponto de vista do vencedor, com as chaves:
    - `minutes`;
    - `kills_w`, `kills_l`: lista dos acumulados aos 10, 15, 20, 25 e no total;
    - `towers_w`, `towers_l`, `inhibitors_w`, `inhibitors_l`, `dragons_w`, `dragons_l`, `elders_w`, `elders_l`, `heralds_w`, `heralds_l`, `barons_w`, `barons_l`;
    - `first`: dict de `"blood" | "dragon" | "tower" | "baron"` para `"w" | "l" | None`;
    - `gd15`: diferença de ouro do vencedor aos 15.
  - `GameShape` (dataclass congelada com os mesmos campos), `SHAPES: tuple[GameShape, ...]`, `BANDS: tuple[float, ...] = (1000, 3000, 6000)` e `pick_shape(rng: np.random.Generator, band: int, winner_ahead_at_15: bool) -> GameShape` em `game_shapes.py`.
  - `get_download_url(year: int) -> str`, que devolve `https://drive.usercontent.google.com/download?id=<id>&export=download&confirm=t` para 2023, 2024 e 2025, com os ids no próprio script. Para outro ano, levanta `ValueError` com a frase "baixe à mão de https://oracleselixir.com/tools/downloads e coloque em backend/data/oracles_elixir/".

Ids dos arquivos no Drive:
- 2023: `1XXk2LO0CsNADBB1LRGOV5rUpyZdEZ8s2`
- 2024: `1IjIEhLc9n8eLKeY-yh_YigKVWbhgGBsN`
- 2025: `1v6LRphp2kYciU4SXp0PCjEMuev1bDejc`

- [ ] **Step 1: Testes que falham.**
  - `test_build_shapes_keeps_complete_major_games_from_the_winner_view`: um `DataFrame` de quatro linhas de time, dois jogos, um da LCK completo e um de liga fora da lista. Sai uma linha, com `towers_w` do vencedor, `kills_l` do perdedor e `first["tower"] == "l"` quando o perdedor fez a primeira torre.
  - `test_surrender_is_raised_to_what_reaches_the_nexus`: vencedor com 4 torres e 0 inibidores sai com `towers_w == 5` e `inhibitors_w == 1`.
  - `test_pick_shape_matches_band_and_who_led`: para cada faixa de 0 a 3 e cada valor de `winner_ahead_at_15`, `abs(gd15)` cai na faixa e o sinal bate. Com uma tabela sem nenhuma linha que bata, vale só a faixa.
  - `test_download_url_uses_drive_ids_and_explains_unknown_years`.
- [ ] **Step 2: Ver falhar.** Run: `.venv/Scripts/python.exe -m pytest tests/scripts/test_oe_game_shapes.py tests/simulation/domain/test_game_shapes.py -q`. Expected: FAIL, módulo inexistente.
- [ ] **Step 3: Implementar.**
  - O script lê `data/oracles_elixir/{2023,2024,2025}_LoL_esports_match_data_from_OraclesElixir.csv` só com as colunas usadas (`usecols`). Filtra `datacompleteness == "complete"` e as ligas `LCK, LPL, LEC, LCS, CBLOL, PCS, VCS, LJL, LTA, LTA N, LTA S, FST, WLDs, MSI`.
  - Grava o JSON como `{"source": "Oracle's Elixir (oracleselixir.com), 2023-2025", "shapes": [...]}`, com inteiros e minutos em uma casa.
  - `game_shapes.py` lê o JSON uma vez, com `importlib.resources` ou `Path(__file__)`.
- [ ] **Step 4: Gerar a tabela.** Run: `.venv/Scripts/python.exe -m scripts.oe_game_shapes`. Expected: cerca de 6.800 linhas e um arquivo entre 0,5 e 2 MB. Se passar de 2 MB, guarde os campos em listas por posição em vez de dicts e anote como `Ruling`.
- [ ] **Step 5: Ver passar.** Run: o mesmo do Step 2. Expected: PASS.
- [ ] **Step 6: Commit** `feat(simulation): table of real game shapes from Oracle's Elixir`.

### Task 2: Lances em cima de um mapa de estruturas

**Files:**
- Modify: `backend/src/simulation/domain/timeline.py`, `backend/src/simulation/domain/entities.py`, `backend/src/simulation/domain/narrative.py`
- Test: `backend/tests/simulation/domain/test_timeline.py`, `backend/tests/simulation/domain/test_narrative.py`, `backend/tests/simulation/application/` (o arquivo que já testa o `MatchSimulator`)

**Interfaces:**
- Consumes: `pick_shape`, `BANDS`, `GameShape` (Task 1).
- Produces: `build_timeline(probs, winner_is_a, overalls_a, overalls_b, rng) -> list[TimelineEvent]`, com a mesma assinatura de hoje. `kind` passa a aceitar `"inhibitor" | "herald" | "elder"`. Torre do Nexus tem `kind="tower", place="base"`; inibidor tem `place` igual à rota.

- [ ] **Step 1: Guardar os vencedores de hoje.** Antes de mexer, rode o `MatchSimulator` com as sementes 0 a 49, em MD5, para dois pares de times do teste atual. Grave a sequência de vencedores como constante no teste `test_winners_do_not_change_with_the_new_events`.
- [ ] **Step 2: Testes que falham** em `test_timeline.py`, sobre `_games()` com 2.000 jogos (os pares de `_TEAMS`, 400 sementes cada):
  - `test_structures_fall_in_order`: por lado e rota, torre 1 → 2 → 3 → inibidor. A torre do Nexus só cai com um inibidor do mesmo lado caído há menos de 5 min. O Nexus só cai depois de duas torres do Nexus, e é o último lance.
  - `test_objectives_wait_for_their_spawn`: 1º dragão ≥ 5:00; cada dragão ≥ anterior + 5; Ancião só depois de um time ter 4 dragões, ≥ quarto dragão + 6, e o próximo ≥ anterior + 6; Arauto entre 14:00 e 20:00; Barão ≥ 20:00, e o próximo ≥ anterior + 6.
  - `test_no_outer_tower_before_eleven`.
  - `test_inhibitor_that_came_back_falls_again`: inibidor caído há 5 min ou mais é derrubado de novo antes de qualquer torre do Nexus que dependa dele.
  - `test_counts_follow_real_games`: médias da duração, das torres e dos abates de vencedor e perdedor a até 10% dos números da tabela da spec:
    - duração 31,9;
    - torres 9,2 e 2,7;
    - abates 19,2 e 9,0.
  - `test_unbalanced_games_are_shorter`: a duração média do par `(99, 40)` é menor que a de `(70, 70)`.
  - `test_kill_pace_follows_the_copied_game`: em cada jogo, os abates até os 10, 15, 20 e 25 minutos batem com os acumulados da linha copiada. Exponha a linha escolhida por um parâmetro `shape=` só para teste, ou por uma função interna testável; anote o que escolher como `Ruling`.
  - Os testes atuais que continuam valendo:
    - `test_events_are_in_order_and_end_with_the_winner_at_the_nexus`;
    - `test_nobody_acts_while_dead`;
    - `test_winner_finishes_ahead_in_gold`;
    - `test_same_seed_repeats_and_other_seed_differs`;
    - `test_there_are_comebacks`.
  - `test_towers_fall_up_to_three_per_lane_and_one_lane_is_open` passa a contar torre de rota ≤ 3 por rota.
  - `test_size_kills_and_duration_stay_in_range` ganha os limites novos:
    - duração de 20 a 50;
    - até 60 lances.
  - Em `test_narrative.py`: `test_objectives_mention_herald_and_elder`.
- [ ] **Step 3: Ver falhar.** Run: `.venv/Scripts/python.exe -m pytest tests/simulation -q`. Expected: FAIL nos testes novos.
- [ ] **Step 4: Implementar** pelo Anexo A.
- [ ] **Step 5: Ver passar.** Run: o mesmo. Expected: PASS, incluindo `test_winners_do_not_change_with_the_new_events`.
- [ ] **Step 6: Regerar as fixtures do frontend.** `frontend/tests/lib/live-games.mjs` guarda um jogo comum, o menor e o maior (em número de lances) de 400 sementes, como hoje, gerados pelo `timeline.py` novo. A primeira linha diz como regerar. Deixe o comando num script de uma linha, `backend/scripts/live_fixtures.py`, para não depender de memória.
- [ ] **Step 7: Suíte do backend nas duas metades, `ruff check .` e commit** `feat(simulation): game events follow structures and real games`.

---

## Etapa 2: tela

### Task 3: Inibidores, torres do Nexus e ritmo

**Files:**
- Modify: `frontend/lib/arena.ts`, `frontend/lib/live.ts`, `frontend/lib/scene.ts`, `frontend/components/live/draw.ts`, `frontend/lib/types.ts` (só o comentário ou a união de `kind`), `CLAUDE.md`
- Test: `frontend/tests/lib/live.test.mjs`, `frontend/tests/lib/scene.test.mjs`

**Interfaces:**
- Consumes: os tipos novos de `TimelineEvent` (Task 2).
- Produces:
  - `INHIBITORS: Record<SideId, Record<Lane, Point>>` e `NEXUS_TOWERS: Record<SideId, [Point, Point]>` em `arena.ts`;
  - `eventLines` com as quatro linhas novas;
  - `Score.towers`, que soma as torres de rota e as do Nexus.

- [ ] **Step 1: Testes que falham.**
  - `live.test.mjs`: "cada jogo cabe entre 25 e 40 segundos e os tempos só avançam" passa a rodar também sobre `largest` novo.
  - `live.test.mjs`: "nenhum lance fica mais curto que hoje": `end - start` de cada beat, depois da escala, é ≥ 0,9 × o tamanho natural de hoje do mesmo tipo, com 2 kills como referência das lutas.
  - `live.test.mjs`: "os lances viram frases" ganha as quatro linhas novas.
  - `live.test.mjs`: "a torre do Nexus conta no placar e o Ancião não conta como dragão".
  - `live.test.mjs`: "partida antiga, só com os tipos de antes, dá o mesmo roteiro de antes": um jogo antigo fixo, guardado no próprio teste, com `duration` igual ao valor de hoje.
  - `scene.test.mjs`:
    - "quem derruba um inibidor ou uma torre do Nexus vai até ela";
    - "o inibidor aparece caído e volta depois de 5 minutos de jogo";
    - com lado B trocado, "inibidor caído fica do lado do perdedor".
- [ ] **Step 2: Ver falhar.** Run: `npm test`. Expected: FAIL nos novos.
- [ ] **Step 3: Implementar.**
  - **Posições.** Inibidores e torres do Nexus na imagem `public/img/rift.webp`: meça-as como as torres de hoje, em % do mapa.
  - **Ritmo.** Torres e inibidor do mesmo lado e da mesma rota, com menos de 1,5 min de jogo entre eles, viram uma corrente (`chained`), como as torres de hoje. As torres do Nexus encadeiam com o inibidor que as abriu. Se ainda não couber em 40 s, a folga `gap` diminui até 0,35 s antes de qualquer escala. Só então entra a escala de hoje.
  - **Desenho.** O inibidor caído é desenhado até o minuto da queda + 5 de jogo. Arauto e Ancião não são anúncios novos.
  - **Documentação.** `CLAUDE.md`: `game_shapes`, `python -m scripts.oe_game_shapes` (depois do download dos CSVs) e o download pelo Google Drive.
- [ ] **Step 4: Ver passar.** Run: `npm test`, `npx tsc --noEmit`, `npm run lint`. Expected: tudo limpo.
- [ ] **Step 5: Build isolado e ver na tela,** com a API de teste reiniciada no código novo:
  - um jogo curto e um longo, com o placar final igual ao resumo;
  - inibidores e torres do Nexus caindo em ordem;
  - um inibidor voltando;
  - seu time como lado B;
  - uma partida salva antes da mudança abrindo;
  - 360 e 1280 px.
- [ ] **Step 6: Suíte do backend nas duas metades e commit** `feat(live): inhibitors, nexus towers and pacing on screen`.

**Depois:** uma revisão da branch desde `5d9b328`, com contexto novo e os Review Focus acima.

---

## Anexo A: montagem dos lances

O teste decide o que precisa valer. Este anexo só fixa a ordem das decisões, que o teste não determina.

1. **Escolher o jogo real.**
   - `laning` e `objectives` são sorteados como hoje. `winner_ahead_at_15` é verdadeiro quando o vencedor levou `objectives`.
   - A faixa é a posição de `abs(2 * probs[2] - 1)` entre os limites `(0.18, 0.4, 0.62)`. São valores iniciais: ajuste-os até `test_counts_follow_real_games` passar e anote os finais como `Ruling`.
   - Chame `pick_shape(rng, band, winner_ahead_at_15)`.
   - A duração é `shape.minutes`, com um ruído de ±0,5 min.
2. **Horários dos objetivos.**
   - **Dragões:** a partir de 5:00, cada um em `nascimento + U(0.3, 3)` min, até a soma de dragões da linha ou o fim. Quem leva cada um: o primeiro segue `first["dragon"]`; os outros são sorteados com peso nas contagens restantes de cada lado.
   - **Ancião:** depois da alma, se a linha tiver.
   - **Arauto:** entre 14 e 19,5, se a linha tiver.
   - **Barões:** a partir de 20, o primeiro segue `first["baron"]`.
   - **Corte:** objetivo que não couber antes do avanço final sai.
3. **Abates.**
   - Para cada intervalo (0–10, 10–15, 15–20, 20–25, 25–fim), os abates do vencedor e do perdedor no intervalo saem da diferença dos acumulados da linha.
   - Eles são distribuídos em lutas: tamanho sorteado de 1 a 5, com os dois lados podendo abater na mesma luta.
   - Uma luta pode ser posta junto de um objetivo próximo, virando os abates daquele dragão ou Barão.
   - Até os 14:00, as lutas são de rota, com os jogadores de `NEARBY`. Depois, qualquer lugar.
   - O primeiro abate do jogo segue `first["blood"]`.
4. **Estruturas.**
   - **Torres de rota do perdedor:** a contagem da linha é distribuída começando pela rota de menor resistência. Torre externa só a partir de 11:00, e a primeira torre segue `first["tower"]`. Depois de um Arauto, uma torre do mesmo time cai em até 2 min.
   - **Torres de rota do vencedor:** `towers_w - 2` (as duas do Nexus saem do total), distribuídas em ondas depois de dragões, Barões e lutas ganhas. O vencedor escolhe uma ou duas rotas para abrir até o inibidor.
   - **Inibidores do vencedor:** `inhibitors_w`, com pelo menos um caído há menos de 5 min no avanço final; se não houver, um é derrubado de novo.
5. **Fim.**
   - A última luta grande, de 3 a 5 abates, só do vencedor ou quase.
   - Depois, o avanço final: o que faltar da rota aberta, as duas torres do Nexus e o Nexus, a cada 0,3–0,7 min.
6. **Ordem e mortos.**
   - Ordene tudo pelo minuto, com um intervalo mínimo de 0,4 min entre lances que envolvem os mesmos jogadores.
   - Garanta que ninguém age morto: o tempo de volta continua ≤ 1 min, como hoje.
   - Calcule o `gold` lance a lance como hoje, com os valores novos.
