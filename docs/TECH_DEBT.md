# FF15 — Débito Técnico

Registro central e vivo dos débitos técnicos conhecidos. Consolidado dos
reviews finais de cada sub-projeto (os ledgers de execução são efêmeros).

**Como usar:** ao fechar um item, mova-o pra "Resolvidos" com o commit/sub-projeto
que resolveu. Ao abrir um sub-projeto novo, varra este arquivo pelos itens
`Destrava em: <sub-projeto>`.

Última atualização: 2026-09-04 (após conclusão do Torneio Mundial dos Campeões do Modo Manager — M3).

---

## 🔴 Load-bearing — resolver antes de consumir dado real (destrava no ETL)

### TD-2 — `ChemistryCalculator` trata `country=None` como mesma nacionalidade
- **Onde:** `simulation/domain/services.py::ChemistryCalculator._pair_score` — `if p1["country"] == p2["country"]` com `None == None` → `True` → concede `points_same_nationality`.
- **Impacto:** `Player.country` é nullable. Um roster com países desconhecidos ganha bônus de mesma-nacionalidade espúrio no modificador de entrosamento. Benigno no seed (country setado por região).
- **Fix:** o domínio trata `None` como "sem match" (`p1["country"] is not None and p1["country"] == p2["country"]`), ou o adapter usa um sentinela. Toca o `ChemistryCalculator` (matemática validada) — mudança consciente + re-validação.
- **Destrava em:** ETL (E) ou sub-projeto D-b (torneio internacional, muitos imports).
- **Origem:** sub-projeto B, review final.

---

## 🟡 Corretude / robustez — não bloqueia, mas custa dívida composta

### TD-3 — Estratégia de staleness do cache de rating tem 3 buracos
- **Onde:** `rating/application/rating_service.py::get` — `cached.source_watermark >= MAX(player_seasons.created_at)` da season.
- **Buracos:** (a) edição in-place de `player_seasons` não é pega (não há `updated_at`); (b) `DELETE` baixa o `MAX` vivo → `cached >= watermark` continua e serve número de linhas que não existem mais; (c) `created_at` usa `now()` do Postgres = início da transação → ingest longo grava linhas com timestamp anterior a um watermark já cacheado.
- **Fix:** adicionar `player_seasons.updated_at` (server_default + onupdate) e trocar a fonte do watermark; ou versionar o cohort. Já há um comentário no código listando os 3.
- **Destrava em:** ETL (E) — quando o update incremental de dados existir.
- **Origem:** sub-projeto C, review final.

### TD-4 — `POST /simulation/matches` e `GET /rating/team-seasons/{id}` commitam cache silenciosamente
- **Onde:** ambos chamam `RatingService.get` (read-through) → `_cache.upsert` em entrada stale/ausente → as escritas pendentes de `team_season_overall` são commitadas junto.
- **Impacto:** desejável (aquece o cache), mas um `POST /simulation/matches` não é obviamente uma escrita numa tabela de rating. Não documentado.
- **Fix:** 1 frase no docstring do endpoint / CLAUDE.md, ou tornar o read-through explícito (`get(..., write_back=False)` pros callers que não querem).
- **Origem:** sub-projetos C e B, reviews finais.

### TD-5 — `_db_baseline` (conftest) TRUNCA o seed em qualquer `pytest` que colete um teste `db`
- **Onde:** `backend/tests/conftest.py::_db_baseline` — `TRUNCATE ... CASCADE` + COMMIT 1×/sessão.
- **Impacto:** a ordem documentada (`python -m scripts.seed` → `pytest`) deixa o banco vazio. Quem quiser usar a API local depois precisa re-semear.
- **Mitigação:** já documentado no bloco de comandos do `CLAUDE.md` (re-rodar `scripts.seed` + `scripts.recompute_ratings`).
- **Fix opcional:** um DB de teste separado (`ff15_test`) por env var, isolado do DB de dev.
- **Concorrência (Ruling M2-A):** rodar duas suítes `db`-marcadas de `pytest` contra o MESMO Postgres em paralelo quebra os testes de estado committado — `test_main_ingests_and_commits` (`tests/scripts/test_etl_oracles_elixir.py`) faz um `TRUNCATE ... RESTART IDENTITY CASCADE` committado, fora de qualquer transação, que corre com o `_db_baseline` de uma suíte paralela. Não é ordenação aleatória; é contenção de banco. Rodar as suítes `db` em série contra um Postgres.
- **Origem:** sub-projeto A (fix wave) / C (review final) / M2 (review final).

### TD-6 — `interfaces/api/deps.py::get_session` não faz `rollback()` no erro
- **Onde:** `get_session` yield + `close()` no `finally`, sem `except: rollback()`.
- **Impacto:** `close()` descarta trabalho não-commitado, então não há corrupção. Mas um erro no meio de um handler que já fez `session.add(...)` sem `flush` deixa a sessão suja pro `close`.
- **Fix:** `try: yield / except: session.rollback(); raise / finally: session.close()`.
- **Origem:** pré-existente, notado nos reviews de C e B.

### TD-20 — `wipe_league` deleta `games` sem apagar os filhos de `games.id`
- **Onde:** `competition/infrastructure/sqlalchemy/league_repository.py::wipe_league` — `delete(Game).where(Game.match_id.in_(match_ids))` sem antes apagar `game_player_stats` / `game_player_timeline_snapshots` / `game_objectives` (todos FK `games.id`).
- **Impacto:** inofensivo hoje — o writer de simulação nunca popula essas tabelas pra games simulados. Vira violação de FK dura no instante em que algo popular.
- **Fix:** apagar os filhos por `game_id IN (...)` antes do `delete(Game)`, ou `ON DELETE CASCADE` nas FKs.
- **Origem:** sub-projeto D, review final.

### TD-21 — `GET /standings` reconstrói grupos assumindo round-robin completo
- **Onde:** `interfaces/api/routers/competition.py::get_standings` → `split_groups_from_pairs` (componentes conexos do grafo de partidas da fase de grupos).
- **Impacto:** correto pro formato atual (todo par intra-grupo joga). Quebra silenciosamente se o formato de grupo virar parcial (nem todo par se enfrenta) — grupos se fundem ou racham no grafo.
- **Fix:** persistir a associação grupo→time explicitamente (coluna em `matches` ou tabela de bracket), em vez de derivar do grafo de jogos.
- **Origem:** sub-projeto D, review final.

### TD-24 — Dados OE não têm bio de jogador: `home_region_id` = região de competição, `country` = NULL
- **Onde:** `performance/infrastructure/etl/oracles_elixir/loader.py::_get_player_id` — `Player` criado com `country=None`, `home_region_id=<região da liga>`, `birth_year`/`debut_year` = NULL.
- **Impacto:** `ChemistryCalculator` (contexto `simulation`) trata todo jogador como nativo — some o bônus/penalidade de import, e o de mesma-nacionalidade fica indefinido (`None == None`; ver TD-2). Import detection do roster fica cega.
- **Fix:** fatia E3 (Leaguepedia/Cargo) traz país, região de origem e idade; o loader de E3 faz `UPDATE` nos `players` já criados por E1, casando por `external_identity` (Leaguepedia adiciona a sua própria linha; precisa de um join playername ou uma etapa de reconciliação).
- **Destrava em:** E3.
- **Origem:** sub-projeto E1.

### TD-25 — `team_seasons.final_standing` = NULL pra dados OE
- **Onde:** `loader.py::_get_team_season_id` — sempre `final_standing=None`.
- **Impacto:** nenhum consumidor em `rating`/`simulation` lê standings reais (só liga simulada escreve/lê). Um futuro "histórico de títulos" ou features de manager precisariam.
- **Fix:** derivar de resultados de playoff no próprio CSV OE, ou do W-L de regular season (a OE tem `playoffs` e `result` por game).
- **Origem:** sub-projeto E1.

### TD-26 — `champions.primary_class` = `DEFAULT_CLASS` fora do mapa curado
- **Onde:** `performance/infrastructure/etl/oracles_elixir/champion_class.py` — `CHAMPION_CLASS` cobre ~70 campeões; o resto cai em `FIGHTER`.
- **Impacto:** nulo hoje — **nada lê `champions.primary_class`**. Vira relevante se a simulação passar a usar classe de campeão (draft, counters).
- **Fix:** completar o mapa à mão, ou (quando E permitir HTTP) puxar de Data Dragon `championFull.json`.
- **Origem:** sub-projeto E1.

### TD-27 — `teams.short_code` derivado por slug do `teamname`
- **Onde:** `loader.py::_slug` — iniciais das palavras, fallback 4 chars; colisão resolve com sufixo numérico.
- **Impacto:** `short_code` pode não bater com o acrônimo oficial do time (ex: "Dplus KIA" → "DK" ok, mas "Bilibili Gaming" → "BG" e não "BLG"). Só cosmético — nada faz lookup por `short_code`.
- **Correlato:** `loader.py::_get_team_id` nunca faz `UPDATE` em `teams.name` quando o time renomeia (diferente de `players.handle`, que é atualizado). Um org renomeado ("DWG KIA" → "Dplus KIA") mantém o `teams.name` antigo pra sempre. Spec §6.4 só exigiu o update do handle, então é conforme — mas a assimetria fica registrada aqui.
- **Fix:** mapa curado `oe:team:... -> acrônimo` ou coluna `official_acronym` nullable; e/ou espelhar o update de nome que o player já faz.
- **Origem:** sub-projeto E1.

### TD-28 — `external_identity.entity_id` sem FK (polimórfico)
- **Onde:** `shared_kernel/identity.py` — `entity_id` aponta pra `players.id` / `teams.id` / `champions.id` conforme `entity_type`, sem `ForeignKeyConstraint`.
- **Impacto:** deletar um `Player`/`Team`/`Champion` deixa uma linha órfã em `external_identity`; o resolver então devolveria um id que não existe mais.
- **Fix:** trigger de validação por `entity_type`, ou trocar por tabelas de mapeamento por tipo (`player_external_id` etc.) com FK real e `ON DELETE CASCADE`.
- **Origem:** sub-projeto E1.

### TD-29 — `GLOBAL_BASELINE` real: destravou mas exige ≥3 regiões
- **Onde:** `rating/domain/services.py` — `GLOBAL_BASELINE` é placeholder `TODO(etl)`.
- **Impacto:** com dado OE de uma liga só, um recompute enviesaria a baseline pra aquela região. Enquanto E1 não expandir, o placeholder é mais seguro.
- **Fix:** `scripts/recompute_baseline` (mean/std de cada métrica sobre `player_seasons` com `source != MANUAL`) → tabela `metric_baseline` (uma linha por métrica), lida pelo `OverallCalculator` com o dict atual como fallback. Rodar só depois de ingerir ≥3 regiões.
- **Destrava em:** E1 expandido (≥3 ligas ingeridas).
- **Origem:** sub-projeto E1.

### TD-30 — `LEAGUE_ALIASES` funde ligas pré-fusão distintas numa só season
- **Onde:** `performance/infrastructure/etl/oracles_elixir/league_map.py` — `LEAGUE_ALIASES` colapsa `CBLOL` + `LLA` → `"LTA S"` e `PCS` + `LJL` → `"LCP"`.
- **Impacto:** correto pra anos pós-fusão e pro escopo default (LCK). Em dado 2024 as ligas de origem coexistem como competições distintas — ingerir as duas gera uma única linha `(LTA S, 2024, Spring)` fundindo os times de dois campeonatos numa season só.
- **Fix:** mapear alias → canônico condicionado ao ano, ou manter as ligas pré-fusão como canônicas próprias até o ano da fusão.
- **Origem:** sub-projeto E1, review final.

## 🟢 Performance — ok em escala de portfólio, revisitar sob carga

### TD-7 — `RatingService` re-instanciado por chamada; cohort re-computado por time
- **Onde:** `simulation/infrastructure/.../team_strength_source.py` monta `RatingService` + 3 repos a cada `role_overalls` (2×/simulação). `RatingService.recompute` roda a query de cohort por time (~40× redundante pra 120 team_seasons — 15 cohorts distintos existem). `directory.resolve` chamado 2× (get/recompute + compute internamente).
- **Impacto:** nenhum na escala atual. O cache read-through absorve repetição entre simulações da mesma season.
- **Fix:** memoizar o cohort por `(role, season_id, region_id)` durante um `recompute`; `RatingService` como singleton por request.
- **Ação recomendada:** o sub-projeto D deve rodar `python -m scripts.recompute_ratings` antes de simular uma rodada inteira, pra não pagar o custo por match.
- **Parcial (M1):** `CardRatingService.recompute` já memoiza o cohort por `(role, season_id, region_id)` (1 `list_for_cohort` por cohort distinto). O caminho de `simulation` (`team_strength_source`) segue como descrito.
- **Origem:** sub-projetos C e B, reviews finais.

### TD-8 — N+1 no `SqlAlchemyChemistryRosterSource.roster()`
- **Onde:** `session.get(Player, ...)` + query de `player_season_ids` uma vez por titular → ~11 queries por `roster()`.
- **Fix:** um `select(Player).where(Player.id.in_(ids))` + uma query agrupada de seasons.
- **Origem:** sub-projeto B, review final.

---

## ⚪ Cosmético / higiene

- **TD-M2-1** — `DraftMachine.draft_pack` (`src/manager/domain/draft.py`) sorteia uniforme sobre o pool do role. Melhorar pra faixas de raridade por overall (comum <75 / raro 75-85 / lendário >85, com pesos) — dá progressão de "abrir pacote". **Origem:** sub-projeto M2, brainstorm.
- **TD-9** — Sem linter/formatter no projeto. `E741` (var `l` em `narrative.py`), imports só-annotation, imports não-usados passam batido. Adicionar `ruff`.
- **TD-10** — `simulation.py` (router): `raise HTTPException(...)` dentro de `except X:` sem `from None` → tracebacks "During handling of the above exception" nos logs (×4).
- **TD-11** — `SimulatedMatch` / `GameResult` são dataclasses não-frozen; `PhaseResult` é `frozen=True`. Inconsistência; nada muta pós-construção.
- **TD-12** — `idx_soloq_snapshots_player_date`: a migration `0002` emite a forma column + `postgresql_ops={"snapshot_date":"DESC"}`, o model usa expression index (`text("snapshot_date DESC")`) — mesmo DDL, mas `alembic check` só fica limpo porque ignora expression index. Esse índice sai da cobertura de diff do Alembic (alembic 1.19.1 não compara `postgresql_ops` DESC).
- **TD-13** — `naming_convention` (`shared_kernel/database.py`) `uq` usa só `column_0_name` — sub-descreve uniques compostos (`uq_seasons_league_id` é 3 colunas). Trocar por `column_0_N_name` antes de muitas tabelas novas. M2 adicionou `manager_run_slots` com PK composta `(run_id, role)` — coberta pela convenção `pk_`, sem `uq_` composto; TD-13 segue aberto pro primeiro `uq_` composto.
- **TD-14** — Testes estruturais dos models (contexts roster/performance/competition) não guardam toda `UniqueConstraint` nem o wiring de todos os enums.
- **TD-15** — `describe_game` (`narrative.py`) exagera dominância no limite: vencedor à frente nas 3 fases com teamfight 51% ainda diz "controlou do início ao fim (teamfight 51%)". Enriquecer os templates.
- **TD-16** — `_patch_for` (`simulated_match_writer.py`) `patch or ""` inseriria patch string-vazia se `Season.patch_start` fosse NULL (inalcançável hoje, coluna é NOT NULL upstream).
- **TD-17** — `pyproject.toml` usa specifiers `>=` frouxos; `pip install -e` puxou pytest 7→9, pandas 2→3. Sem venv no setup do README. `pandas` está nas deps mas não é usado. Adicionar upper bounds + venv + remover pandas.
- **TD-18** — `_SPLIT_RANK` (`chemistry_roster_source.py`) assume calendário Winter→Spring→Summer; sem teste pro fallback. `SqlAlchemyChemistryRosterSource` sem teste pra propagação de `IncompleteRoster`.
- **TD-23** — `POST /leagues/{id}/simulate`: a resposta relabela `groups` por menor `team_season_id` (pra bater com `GET /standings`), mas os nomes de `slot` em `playoff` ("QF1"=A2vB3 etc.) ainda refletem os grupos A/B internos (snake por rating). `slot` é string opaca e os endpoints GET não são afetados, mas a letra em `groups` e a implícita em `slot` podem divergir na mesma resposta. **Fix:** derivar `slot` do label relabelado, ou documentar `slot` como opaco. **Origem:** sub-projeto D, re-review do fix wave.
- **TD-22** — `scripts.seed.generate()` levanta (`rng.choice([])`) pra um `SeedConfig` de região única no `import_rate=0.15` default — não consegue sortear região de origem distinta pro import. Duas fixtures de teste do sub-projeto D contornam com `import_rate=0.0`. **Onde:** `scripts/seed/generate.py::_make_player`. **Impacto:** limitação pré-existente do gerador, agora load-bearing pros testes. **Fix:** `_make_player` cair pra `home = region_id` quando não há outra região, em vez de sortear sobre lista vazia. **Origem:** sub-projeto D, review final.
- **TD-M3-1** — Exibição dos overalls médios dos times adversários na interface do Mundial:
  - **Onde:** `frontend/components/manager/tournament/` (`GroupStageView.tsx`, `TournamentBracketView.tsx`, `MatchResultModal.tsx`).
  - **Contexto:** Os times adversários já possuem `overall` e `chemistry` persistidos em `TournamentTeam` no estado do torneio, mas a interface ainda não exibe esses atributos nos cards de confronto ou tabelas de grupos.
  - **Impacto:** O jogador não consegue antecipar visualmente o nível de desafio ou a força do adversário antes de simular a partida.
  - **Fix:** Exibir badge com Overall médio (ex: `OVR 79.4`) nos cards de partida, tabela de grupos e comparativo pré-jogo do modal.
  - **Origem:** Marco M3, playtest.
- **TD-M3-2** — Alinhamento das linhas SVG conectoras da árvore de playoffs:
  - **Onde:** `frontend/components/manager/tournament/TournamentBracketView.tsx`.
  - **Contexto:** Os conectores SVG utilizam alturas estimadas (`h-[230px]` e `h-[480px]`) que podem sofrer ligeiro desalinhamento em relação ao ponto médio exato da borda dos cards de série em determinadas resoluções de tela.
  - **Impacto:** O traçado da chave pode não bater pixel a pixel perfeitamente no centro dos cards de Quartas, Semifinais e Final.
  - **Fix:** Refatorar o encadeamento dos conectores para usar ramificações CSS relativas (`before`/`after` com `top: 50%`) ou cálculo dinâmico via `ResizeObserver` / refs.
  - **Origem:** Marco M3, playtest.


---

## Resolvidos

### TD-1 — Semântica de "região" divergente entre `resolve` e `list_for_cohort` — RESOLVIDO em M1 (commit 0aad4d0)
`SqlAlchemyTeamSeasonDirectory.resolve` deriva `region_id` de `Team.region_id`, a mesma coluna que `list_for_cohort` filtra; `SqlAlchemyCardDirectory` idem. Testes de EmptyCohort re-alvejados p/ stub de `list_for_cohort` em 7e48126 (o cohort-vazio-por-divergência-de-região deixou de existir — que era o ponto).

### TD-19 — warnings de `pytest_asyncio` DeprecationWarning — RESOLVIDO em M1
`filterwarnings = ["ignore::DeprecationWarning:pytest_asyncio.*"]` em `backend/pyproject.toml` (10218 → 0).

### TD-M3-FE — Frontend, Mecânica de Draft por Rodadas e UI Runeterra — RESOLVIDO
- **Onde:** `frontend/` (Next.js 15 App Router, React 19, Tailwind CSS) e `backend/src/manager/` + `interfaces/api/`.
- **Implementado:** Mecânica de 5 rodadas com 5 cartas por rodada e re-roll global determinístico (`draft_round_hand`), orquestrado por `RunService` e exposto em `POST /runs/{id}/pick` e `POST /runs/{id}/reroll`. Frontend completo com Summoner's Rift tático (`RiftBoard`), cards (`PlayerCard`), gaveta de rodada (`DraftHand`), fechamento de elenco com química (`RosterLockedView`), hub de simulação (`MatchViewer`) e explorador de ligas (`Standings` e `Bracket`).
- **Eliminação de Seeds no Frontend:** Removida qualquer exibição ou solicitação de seeds na interface (em `MatchViewer`, `simulation/page.tsx` e `manager/page.tsx`). O usuário agora experiencia aleatoriedade total automática, sem atrito de configuração técnica.

---

## Roadmap dos Marcos do Modo Manager (M1 → M4)

1. **M1 — Overall por Carta (Ratings Individuais de Pro-Players):** Concluído ✅
   - Tabela `player_season_overall`, `CardRatingService`, script `recompute_card_overalls`. Permite avaliar o poder relativo de cada pro-player por role e split.
2. **M2 — Run & Draft Backend (Mecânica e Persistência do Draft):** Concluído ✅
   - Tabelas `manager_runs`, `manager_run_slots`, algoritmo determinístico puro `draft_round_hand`, `RunService`, endpoints `/runs`, `/pick` e `/reroll` global.
   - *Adiantamento Frontend:* Tabuleiro de Summoner's Rift (`RiftBoard`), cards (`PlayerCard`), gaveta de draft (`DraftHand`) e fechamento de elenco (`RosterLockedView`). Remoção completa de seeds no front.
3. **M3 — Torneio / Liga da Run (Fase de Grupos + Playoffs até a Grande Final):** Concluído ✅
   - **Objetivo:** O time draftado (`ROSTER_LOCKED`) disputa o Mundial dos Campeões contra 7 times de elite reais.
   - **Formato:** Fase de Grupos (MD1, 3 rodadas com simulação rodada a rodada) $\rightarrow$ Seeding cruzado $\rightarrow$ Playoffs com Quartas (MD3), Semifinais (MD3) e Grande Final (MD5).
   - **Backend:** Tabela `manager_run_tournaments`, adapters de força/química para o time do manager (`TournamentSimulator`, `ManagerTeamStrengthAdapter`, `ManagerChemistryAdapter`), serviço de torneio (`TournamentService`), endpoints `POST /runs/{id}/tournament/start`, `POST /runs/{id}/tournament/play-round`, `GET /runs/{id}/tournament`.
   - **Frontend:** Painel do Torneio (`TournamentDashboard`), tabelas dos Grupos A e B (`GroupStageView`), chave visual de mata-mata (`TournamentBracketView`) e modal de partida narrativo (`MatchResultModal`). Integração com `RosterLockedView` e fluxo do `manager/page.tsx`.
4. **M4 — Sala de Troféus, Histórico de Carreira e Polimentos:** Planejado ⏳
   - Histórico de temporadas e títulos acumulados da carreira do usuário.
   - Efeitos sonoros / animações de glória de vitória no torneio.
   - Ajustes de UX e refinamentos pós-torneio.

