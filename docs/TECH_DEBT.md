# FF15 — Débito Técnico

Registro central e vivo dos débitos técnicos conhecidos. Consolidado dos
reviews finais de cada sub-projeto (os ledgers de execução são efêmeros).

**Como usar:** ao fechar um item, mova-o pra "Resolvidos" com o commit/sub-projeto
que resolveu. Ao abrir um sub-projeto novo, varra este arquivo pelos itens
`Destrava em: <sub-projeto>`.

Última atualização: 2026-12-21 (auditoria geral). Anterior: 2026-09-05 (Passo 3 — Polimento do Mundial e Mapa do Summoner's Rift concluídos; TD-M3-1, TD-M3-2 e TD-33 resolvidos).

---

## 🔴 Load-bearing / Bloqueante — resolver com prioridade alta

### TD-38 — Sem limite de uso nas escritas públicas
- **Onde:** `POST /simulation/matches`, `POST /runs` e a primeira `POST /leagues/{id}/simulate` gravam no banco sem limite por visitante.
- **Impacto:** um visitante pode disparar simulações em sequência e encher o banco (o plano grátis do Neon para em 1 GB). Aceitável para teste com amigos; resolver antes de divulgar.
- **Fix:** limite por IP na frente da API e limpeza periódica de partidas avulsas antigas.
- **Origem:** preparação do deploy, 2026-12-21.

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

### TD-E2-1 — solo queue não ingere games/wins reais (só mastery como proxy de pool)
- **Onde:** `performance/infrastructure/etl/riot/` — o ETL puxa League-v4 (rank/LP) + Champion-Mastery-v4 (pool por mastery points); nenhum dado de partida.
- **Impacto:** o "pool de campeões" é ordenado por pontos de maestria acumulada, não por jogos/vitórias recentes. Sem sinal de forma atual ou win rate por campeão em solo queue.
- **Fix:** Match-v5 (`/lol/match/v5/matches/by-puuid/{puuid}/ids` + detalhe por match) pra derivar games/wins por campeão numa janela recente. Custo alto de rate limit — fica pra fatia futura.
- **Origem:** sub-projeto E2.

### TD-E2-2 — rebrand de Riot ID não é detectado (PUUID cacheado fica stale)
- **Onde:** `performance/infrastructure/etl/riot/puuid_cache.py` — cache lê/escreve `external_identity` (source `RIOT_API`) por `player_id`, chaveado só pelo nosso id.
- **Impacto:** se a fonte de identidade trocar o `riot_id` de um `player_id` (jogador mudou de gamer tag), o PUUID antigo continua sendo servido até a linha em `external_identity` ser apagada à mão.
- **Fix:** guardar o `riot_id` que gerou o PUUID e invalidar quando a identidade resolver um valor diferente; ou revalidar o PUUID via Account-v1 `by-puuid` periodicamente.
- **Origem:** sub-projeto E2.

### TD-E2-3 — LPL/China fora de alcance
- **Onde:** `performance/infrastructure/etl/riot/client.py` — roteamento platform/regional cobre só servidores com API pública.
- **Impacto:** a Riot não expõe endpoint público de solo queue pro servidor chinês; jogadores da LPL não sincronizam. `SoloQSnapshot` fica vazio pra todo o cohort chinês.
- **Fix:** sem fix limpo enquanto a Riot não abrir o servidor CN; alternativa é uma fonte terceira (ex: scraping de sites de tracker chineses) fora do escopo do ETL oficial.
- **Origem:** sub-projeto E2.

### TD-E2-4 — identidade 1:1 (smurfs / contas por região não modelados)
- **Onde:** `performance/infrastructure/etl/riot/fixture_identity.py` — `FixtureIdentityRepo` mapeia um `player_id` pra um único `(riot_id, platform)`.
- **Impacto:** um pro com conta principal em KR e smurf em EUW só tem uma delas ingerida; contas secundárias e a atividade nelas ficam invisíveis.
- **Fix:** a porta `PlayerRiotIdentityRepo.resolve` retornar `list[RiotIdentity]`; o service itera e o loader agrega (ou grava um snapshot por conta). Toca a assinatura da porta.
- **Origem:** sub-projeto E2.

### TD-E2-5 — pool de campeões é ilimitado + N+1 SELECT no loader
- **Onde:** `client.get_champion_mastery` devolve todo campeão em que o jogador tem maestria (100-170 pra um pro); `loader._get_or_create_champion_id` faz um SELECT por entrada.
- **Impacto:** ~170 round-trips ao banco + ~170 linhas `player_champion_pool_soloq` por jogador por dia, a maioria ruído de 1 jogo. A semântica de "pool" (o que o jogador realmente joga) se perde no volume.
- **Fix:** usar Mastery-v4 `/top?count=N` ou capar em top 10-20; pré-carregar o mapa nome→id uma vez por rodada em vez de um SELECT por campeão.
- **Origem:** sub-projeto E2, review final.

### TD-E2-6 — `loader.py` acopla E2 ao layout de E1 pra um lookup compartilhado
- **Onde:** `performance/infrastructure/etl/riot/loader.py` importa `get_class` de `performance/infrastructure/etl/oracles_elixir/champion_class.py` (pacote irmão do ETL de E1).
- **Impacto:** E2 depende da estrutura interna de E1 pra uma tabela de classe de campeão que deveria ser compartilhada. Mover/renomear o módulo de E1 quebra E2.
- **Fix:** promover `champion_class.py` pra `etl/champion_class.py` (comum aos dois ETLs). Deferido — a mudança toca as linhas de import de E1, fora do escopo de E2.
- **Origem:** sub-projeto E2, review final.

### TD-E3a-1 — `overrides.json` / `COUNTRY_TO_REGION` mantidos à mão
- **Onde:** `performance/infrastructure/etl/leaguepedia/overrides.json` (match player→página) e `region_map.py::COUNTRY_TO_REGION` (país→código de região).
- **Impacto:** todo país que a Leaguepedia reporta e não está no mapa cai como `home_region_id=NULL` (reportado em `no_region`); toda colisão de nome que o `PlayerRedirects` não resolve cai como `unmatched`. Nenhum é erro (exit 0), mas exige uma passada humana lendo o relatório da CLI e completando os dois arquivos.
- **Fix:** derivar `COUNTRY_TO_REGION` de uma fonte canônica (ISO 3166 → continente/região competitiva) em vez do dict curado; para o match, uma etapa de reconciliação fuzzy que proponha candidatos.
- **Origem:** sub-projeto E3a.

### TD-E3a-2 — match player→página depende do `PlayerRedirects`
- **Onde:** `performance/infrastructure/etl/leaguepedia/redirects.py::fetch_redirect_map` — resolve `handle → OverviewPage` pela tabela Cargo `PlayerRedirects`; aliases ambíguos (mesmo texto, 2 jogadores) são omitidos de propósito.
- **Impacto:** um player cujo `handle` no nosso banco não aparece em nenhuma linha de `PlayerRedirects` (grafia diferente, jogador obscuro, alias ambíguo omitido) não casa e vai pra `unmatched` — só resolve com override manual em `overrides.json`.
- **Fix:** fallback de busca direta na tabela `Players` por `Name`/`ID` quando o redirect falha; ou casar por `external_identity` já gravada por outro ETL.
- **Origem:** sub-projeto E3a.

### TD-E3a-3 — `home_region_id` fica NULL pra país fora do `COUNTRY_TO_REGION`
- **Onde:** `service.py::sync` — quando `derive_region(country)` devolve `None` (ou a região derivada não existe em `regions`), o `BioUpdate` grava `home_region_id=NULL` e o par entra em `no_region`.
- **Impacto:** `country` e `birth_year`/`real_name` são backfillados mesmo assim, mas o `ChemistryCalculator` continua sem sinal de import pra esse jogador até o mapa ser completado e o ETL re-rodado (idempotente).
- **Fix:** completar `COUNTRY_TO_REGION` a partir do relatório `no_region`; ou o fix estrutural do TD-E3a-1.
- **Origem:** sub-projeto E3a.

### TD-E3a-4 — `Residency` do Leaguepedia é ignorado (por design)
- **Onde:** `service.py` puxa `Players.Residency` no `_PLAYERS_FIELDS` mas só usa `Country` para derivar região; `Residency` (a região onde o jogador tem cota de residente) não é persistido.
- **Impacto:** `home_region_id` reflete a nacionalidade/origem, não a residência competitiva — que é a intenção (TD-24 era exatamente "região de competição ≠ origem"). Mas um jogador com residência naturalizada (ex: coreano com anos de LEC contando como residente EU) não tem esse fato registrado em lugar nenhum.
- **Fix:** se algum consumidor precisar de "conta como import nesta liga?", adicionar uma coluna `residency_region_id` nullable e populá-la aqui — hoje nada lê isso.
- **Origem:** sub-projeto E3a.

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

### TD-31 — `manager/domain/tournament.py` reimplementa standings/tiebreak/bracket que já existem em `competition/domain/league.py`
- **Onde:** `src/manager/domain/tournament.py` (`calculate_group_standings`, `create_playoff_bracket`, `advance_playoffs`) vs `src/competition/domain/league.py` (`StandingsCalculator`, `PlayoffBracket`, `GroupStage`).
- **Impacto:** duas implementações independentes da mesma matemática (wins → H2H → game-diff, bracket cruzado) — divergência de comportamento entre "liga real simulada" (D) e "Mundial do Manager" (M3) não é intencional, é acidente de não ter reusado. Custo de manutenção dobrado se a fórmula de desempate mudar.
- **Fix:** avaliar se `competition/domain/league.py` dá pra generalizar (o Mundial é MD1/rodada-a-rodada em vez de BO3 tudo-de-uma-vez, e playoff de 4 times top-2 em vez de 6 times top-3 — os formatos hoje divergem o bastante pra não ser um reuse trivial). Se não compensar unificar agora, ao menos documentar a divergência de propósito nos dois arquivos.
- **Origem:** M3, review de código pós-implementação.

### TD-32 — `tournament_simulator.py` reimplementa o gerador de narrative log de `simulation/domain/narrative.py`
- **Onde:** `src/manager/application/tournament_simulator.py::build_manager_narrative_log` vs `src/simulation/domain/narrative.py::build_narrative_log`.
- **Impacto:** mesmo problema do TD-31 em menor escala — dois templates de narrativa pra manter em sincronia.
- **Fix:** extrair o núcleo comum (frases por fase/dominância) e parametrizar os rótulos de time, ou aceitar a duplicação como intencional (o Mundial pode querer um tom mais "arcade" que a liga real) e só documentar.
- **Origem:** M3, review de código pós-implementação.

---

## Resolvidos

### TD-36 — Modo Manager era single-user — RESOLVIDO
`manager_runs.player_id` (migration 0019) guarda o id anônimo do navegador, enviado em `X-Player-Id`; a run de outro jogador responde 404. Runs anteriores ficam com `player_id` NULL e não aparecem para ninguém.

### TD-37 — Escritas caras sem proteção na API pública — RESOLVIDO
`POST /rating/recompute` removido, `?force=true` exige `ADMIN_TOKEN`, e as origens de CORS vêm de `CORS_ORIGINS`. O limite de uso ficou no TD-38.

### TD-34 — Códigos de região divergiam entre o seed e os ETLs — RESOLVIDO (PR #7)
Vocabulário único `KR/CN/EU/NA/SA` no seed, nos ETLs e no rating v2; migration `0017` converte bancos existentes. Banco com dados de ETL precisa rodar `recompute_card_overalls` e depois `recompute_ratings`.

### TD-35 — Simular uma liga apagava a colocação real do time — RESOLVIDO (PR #8)
A colocação simulada vive em `league_runs.final_standings` (migration `0018`). A migration zera `final_standing` nas seasons já simuladas: rode `etl_leaguepedia_awards --all` para restaurar a real.

### TD-M3-8 — Torneio sorteava dois times da mesma organização — RESOLVIDO
`sample_opponent_team_seasons` deduplica por `team_id`, nome e `short_code` antes do sorteio.

### Auditoria de 2026-12-21 — correções — RESOLVIDO
- `tournament.py::from_dict` descartava `games_narrative`: a narrativa detalhada das partidas anteriores sumia a cada rodada.
- `pick`/`reroll`/torneio travam a run (`SELECT ... FOR UPDATE`): 8 re-rolls simultâneos passavam todos com orçamento de 3.
- Os routers de `rating` e `competition` gravavam `team_season_overall` sem as honrarias das cartas; a força do time dependia de quem recomputou por último. Ordem documentada corrigida: cartas antes dos times.
- `POST /simulation/matches` com seed negativo respondia 500; agora 422.
- Jogadores sem país/região conhecidos contavam como compatriotas no entrosamento do time do usuário.

### TD-1 — Semântica de "região" divergente entre `resolve` e `list_for_cohort` — RESOLVIDO em M1 (commit 0aad4d0)
`SqlAlchemyTeamSeasonDirectory.resolve` deriva `region_id` de `Team.region_id`, a mesma coluna que `list_for_cohort` filtra; `SqlAlchemyCardDirectory` idem. Testes de EmptyCohort re-alvejados p/ stub de `list_for_cohort` em 7e48126 (o cohort-vazio-por-divergência-de-região deixou de existir — que era o ponto).

### TD-19 — warnings de `pytest_asyncio` DeprecationWarning — RESOLVIDO em M1
`filterwarnings = ["ignore::DeprecationWarning:pytest_asyncio.*"]` em `backend/pyproject.toml` (10218 → 0).

### TD-M3-3 — Draft por rodadas: re-roll perdia o guard de slot-já-pickado, ignorava o `role`, e não deduplicava contra a mão recusada na mesma rodada — RESOLVIDO
- `RunService.reroll`: guard `SlotAlreadyPicked` restaurado quando um `role` já pickado é passado (endpoint legado `/slots/{role}/reroll`).
- `ManagerRun.round_start_reroll_count` (migration 0009) guarda o total de re-rolls gastos no início da rodada corrente; `draft_round_hand` agora regenera as mãos `0..N` em sequência acumulando quem já foi mostrado NESTA rodada — um re-roll nunca mais devolve a carta que acabou de ser recusada.
- `RunService.pick`: removida a dispatch por `isinstance()` que distinguia ordem de argumento (`(run_id, role, psid)` vs `(run_id, psid, role)`) — nenhum caller real usava a ordem invertida; a assinatura agora é só `(run_id, player_season_id, role=None)`.
- Re-pick de um slot já preenchido agora resolve o role pelo pool inteiro (não só a mão aberta) e responde `409 SlotAlreadyPicked`, não mais `422 CardNotInPack`.
- **Origem:** M3, review de código pós-implementação. **Commit:** ver fix pós-review de M3.

### TD-M3-4 — Torneio: todas as partidas de uma rodada rodavam com o MESMO seed — RESOLVIDO
`TournamentService.play_next_round` deriva um seed independente por partida (`_derive_match_seed`, mesmo padrão de `competition.application.league_orchestrator._derive`) a partir de uma raiz de rodada — confrontos com força parecida deixam de resolver sempre do mesmo jeito.

### TD-M3-5 — Torneio: menos de 7 adversários elegíveis no banco causava 500 cru — RESOLVIDO
`TournamentService.start_tournament` valida a contagem e levanta `NotEnoughOpponents`, mapeado pro router como `422` com mensagem acionável.

### TD-M3-6 — Migration 0008: `downgrade()` encolhia `manager_runs.status` de volta pra VARCHAR(16) e quebrava com os status novos — RESOLVIDO
`ALTER COLUMN` removido do `downgrade()` (ver 0008); a coluna maior é aditiva, não precisa ser desfeita pra "reverter" a 0008 de verdade — o que reverte é a tabela do torneio.

### TD-M3-7 — Frontend: 3 bugs de estado descobertos no review pós-M3 — RESOLVIDOS
- `MatchResultModal`: `userTeamId` nunca era passado por `TournamentDashboard` (default fixo `0`); resolvido internamente a partir de `teamsById` (`is_user`).
- `leagues/page.tsx`: trocar a season durante uma simulação em voo deixava o resultado antigo sobrescrever a tela da nova; guarda de season "stale" + `<select>` desabilitado durante `simulating`.
- `GroupStageView`: `selectedRound` não resincronizava quando o torneio avançava de rodada; `useEffect` adicionado.

### TD-M3-1 — Exibição dos overalls médios e sinergias dos times adversários no Mundial — RESOLVIDO
- **Onde:** `frontend/components/manager/tournament/` (`TournamentDashboard.tsx`, `GroupStageView.tsx`, `TournamentBracketView.tsx`, `MatchResultModal.tsx`).
- **Implementado:** Enriquecido `teamsById` com `overall` e `chemistry`. Badges estilizados com OVR (ex: `OVR 82`) integrados na tabela de grupos, nos cards de cada rodada, na chave de playoffs e no cabeçalho comparativo pré-jogo do modal (exibindo também a porcentagem de Sinergia).

### TD-M3-2 — Alinhamento pixel-perfect dos conectores da árvore de playoffs — RESOLVIDO
- **Onde:** `frontend/components/manager/tournament/TournamentBracketView.tsx`.
- **Implementado:** Substituídas as alturas fixas e SVGs desconectados por layout geométrico unificado: cards com altura padronizada (`h-[116px]`), pares em `h-[256px]` e coluna total em `h-[544px]`. Conectores SVG com `viewBox="0 0 40 256"` e `viewBox="0 0 40 544"` na escala 1:1, conectando perfeitamente às metades exatas dos cards (`y = 58`, `y = 198` nas Quartas; `y = 128`, `y = 416` nas Semifinais; e `y = 272` na Grande Final).

### TD-33 — Limpeza e robustez em run_service e tournament_simulator — RESOLVIDO
- `run_service.py::_view`: falsy check em `picked_player_season_id` substituído por checagem explícita `is not None`, prevenindo anomalias de tipagem ou IDs zerados.
- `tournament_simulator.py`: import de `GameResult` verificado contra o linter `ruff` como estritamente necessário para anotação de tipo de `build_manager_narrative_log`.


### TD-UI-2 — Redesign visual (dezembro de 2026) — RESOLVIDO
- Substitui as telas citadas em TD-M3-1, TD-M3-2, TD-M3-7, TD-UI-HEX e TD-M3-FE: `TournamentDashboard`, `GroupStageView`, `TournamentBracketView`, `MatchResultModal`, `DraftHand`, `RosterLockedView`, `MatchViewer` e `Standings` não existem mais. As rotas e os componentes atuais estão no `CLAUDE.md`.

### TD-UI-HEX — Reformulação Visual Hextech & Identidade LoL — RESOLVIDO
- **Onde:** `frontend/` (Next.js 15 App Router, React 19, Tailwind CSS) e `backend/src/manager/`.
- **Implementado:** 
  1. Sistema unificado dos 9 Elos oficiais do LoL por faixa de Overall 0–100 (`frontend/lib/tiers.ts`: Ferro, Bronze, Prata, Ouro, Platina, Esmeralda, Mestre, Grão-Mestre, Desafiante) com cores, bordas, medalhões e glows.
  2. Módulo de bandeiras de países (`frontend/lib/flags.ts`) mapeando códigos e nomes para emojis em cards e tabelas.
  3. Enriquecimento de cards de jogadores no backend com nacionalidade (`country`) a partir de `Player.country`.
  4. Redesign do `PlayerCard` no estilo híbrido (moldura Loading Screen do LoL + medalhão de Overall chanfrado 3D de TCG + emblema central de lane com aura).
  5. Remodelação da `NavBar` no estilo do cliente oficial do LoL com abas diretas para Modo Manager, Simulador Rápido e Ligas Oficiais, com remoção do indicador técnico de API para total imersão.
  6. Badges dos 9 elos integrados na Fase de Grupos, Chave de Playoffs e Modal de Partidas do Mundial.

### TD-M3-FE — Frontend, Mecânica de Draft por Rodadas e UI Runeterra — RESOLVIDO
- **Onde:** `frontend/` (Next.js 15 App Router, React 19, Tailwind CSS) e `backend/src/manager/` + `interfaces/api/`.
- **Implementado:** Mecânica de 5 rodadas com 5 cartas por rodada e re-roll global determinístico (`draft_round_hand`), orquestrado por `RunService` e exposto em `POST /runs/{id}/pick` e `POST /runs/{id}/reroll`. Frontend completo com Summoner's Rift tático (`RiftBoard`), cards (`PlayerCard`), gaveta de rodada (`DraftHand`), fechamento de elenco com química (`RosterLockedView`), hub de simulação (`MatchViewer`) e explorador de ligas (`Standings` e `Bracket`).
- **Eliminação de Seeds no Frontend:** Removida qualquer exibição ou solicitação de seeds na interface (em `MatchViewer`, `simulation/page.tsx` e `manager/page.tsx`). O usuário agora experiencia aleatoriedade total automática, sem atrito de configuração técnica.

### E2 — ETL Riot API (solo queue) — RESOLVIDO

Popula `player_soloq_snapshots` / `player_champion_pool_soloq` (o sinal "solo
queue" que ficava vazio pra todo jogador ingerido via E1): identidade por porta
(`PlayerRiotIdentityRepo`) com fixture curada à mão (`fixture_identity.py`),
cache de PUUID reusando `external_identity` (source `RIOT_API`), ingestão
mastery-only (rank/LP + pool de campeões por mastery points), upsert idempotente
por dia (`UniqueConstraint(player_id, snapshot_date)`), e CLI
`python -m scripts.etl_riot_soloq --all` que abre a própria Session e commita.
`RIOT_API_KEY` via `Settings`/`get_settings` (dev key expira em 24h). Data Dragon
(sem rate limit) faz o bootstrap do mapa `championId -> nome`. Débitos abertos:
TD-E2-1..6 (seção 🟡).

### TD-24 — Dados OE não têm bio: `home_region_id` = competição, `country` = NULL — RESOLVIDO no E3a

`python -m scripts.etl_leaguepedia_bio` faz `UPDATE` nos `players` do E1 com `country`, `birth_year`, `real_name` e `home_region_id` derivado da nacionalidade (Cargo `Players` do Leaguepedia) — `home_region_id` agora é região de ORIGEM, não de competição. Débitos residuais: TD-E3a-1..4 (seção 🟡).

### TD-2 — `ChemistryCalculator` trata `country=None` como mesma nacionalidade — RESOLVIDO no E3a

Fix do `ChemistryCalculator` (`is not None` guard antes de comparar nacionalidade) feito no E3a (fix do ChemistryCalculator na Task 9); e o dado real de `country` agora vem do Leaguepedia via `etl_leaguepedia_bio`, então o caminho `None == None` deixa de ser o caso comum.

### TD-25 — `team_seasons.final_standing` = NULL pra dados OE — RESOLVIDO no E3b

`python -m scripts.etl_leaguepedia_awards` puxa `TournamentResults.Place_Number` da Leaguepedia Cargo API e atualiza a coluna `final_standing` de `team_seasons` para os playoffs de cada season.

### TD-6 — `interfaces/api/deps.py::get_session` não faz `rollback()` no erro — RESOLVIDO no E3b

Adicionado bloco `except Exception: session.rollback(); raise` em `deps.py::get_session()` garantindo que a sessão seja limpa antes do fechamento em caso de erro não tratado.

---

## Backlog geral (pós-M3)

Ordem combinada em 2026-09-05 — **M4 rebaixado pro fim da fila** a pedido do
usuário (não é bloqueio técnico, é priorização de produto).

- **E3a — bio de jogador (Leaguepedia/Cargo):** ✅ (resolvido) — trouxe país, região de origem, idade e nome real; `UPDATE` nos `players` do E1. Destravou **TD-2** e **TD-24**. Débitos residuais: TD-E3a-1..4.
- **E3b — prêmios individuais + colocação de playoff real:** ✅ (resolvido) — tabela de catálogo `awards` e `player_awards` para MVP/All-Pro/Rookie e `final_standing` real de Leaguepedia/Cargo. Destravou **TD-25** e **TD-6**.
1. **Polimentos do Torneio Manager (M3) + Novo Mapa do Summoner's Rift:** Em andamento ⏳ (TD-M3-1, TD-M3-2 e atualização visual do `RiftBoard`).
2. **Rating v2 — ponderação por liga + critérios novos + bônus de premiação:** Mapeado em 2026-09-05, ainda sem spec. Ver detalhe abaixo.
3. **M4 — Sala de Troféus, Histórico de Carreira e Polimentos:** Planejado ⏳ — **último da fila**.
   - Histórico de temporadas e títulos acumulados da carreira do usuário.
   - Efeitos sonoros / animações de glória de vitória no torneio.
   - Ajustes de UX e refinamentos pós-torneio.

### Rating v2 — mapeamento (feedback do usuário, 2026-09-05)

**Sintoma relatado:** jogadores de ligas minor (CBLOL, LCS) aparecem com overall
alto demais; nomes grandes de ligas principais (LCK/LPL/LEC) aparecem com nota
mais baixa do que o esperado pra reputação deles.

**Mecanismo confirmado no código** (`rating/domain/services.py`):
`OverallCalculator._shrunk_cohort_stats` faz z-score do jogador contra o cohort
LOCAL (role + season + região) e encolhe (`weight_local = n/(n+15)`) na direção
de `GLOBAL_BASELINE` — mas **o encolhimento é só por TAMANHO do cohort, nunca
por FORÇA da liga**. Um jogador dominante numa liga minor tem z-score alto
contra um pool localmente mais fraco, e nada no cálculo hoje sabe que "CBLOL é
mais fácil que LCK" — os dois cohorts encolhem na mesma proporção se tiverem o
mesmo tamanho. Efeito colateral: **TD-29** (o `GLOBAL_BASELINE` real,
calculado sobre todo o dataset ingerido) já ia atenuar parte disso — um cohort
minor pull mais forte pra uma média global "dura" — mas não resolve a causa
raiz, que é a ausência de um coeficiente de força-de-liga explícito.

**Os 3 pedidos do usuário:**
1. **Ponderar por liga** — algum fator de força de liga (calibrado por
   resultado competitivo real: performance em Worlds/MSI, cross-region play)
   aplicado além do shrinkage estatístico atual.
2. **Mais critérios** — a Oracle's Elixir tem colunas não-ingeridas hoje
   (first blood %, controle de dragão/arauto, gold em 10/15 min, etc.) que
   dariam sinal adicional além dos 7 `METRICS` atuais.
3. **Flexibilizar pesos** — `ROLE_WEIGHTS` são fixos no código; considerar
   recalibração ou tornar configurável.
4. **Bônus de premiação** — MVP, título, top-2 (finalista) deveriam somar ao
   overall. **Não existe hoje nenhum dado de prêmio/colocação no schema** —
   `team_seasons.final_standing` só é escrito por liga simulada (TD-25 cobre a
   lacuna do lado OE). Prêmios individuais (MVP, All-Pro) e colocação de playoff
   real vêm de Leaguepedia/Cargo — **isso amarra o item 4 à fatia E3**.

**Fora de escopo até virar spec:** nenhuma mudança de código feita agora — é
mapeamento. Quando entrar em brainstorm, decidir: (a) se o fator de liga é uma
tabela nova (`league_strength`) calibrada manualmente ou derivada de resultado
internacional real; (b) quais colunas da OE valem a pena virar `METRICS` novos
(cada um exige recomputar `player_season_overall` de todo o histórico); (c) se
o bônus de premiação é aditivo no overall final ou um modificador tipo o
`ChemistryCalculator` (±%).

**Dependências:** TD-29 (`GLOBAL_BASELINE` real, precisa ≥3 regiões — E1
expandido) e E3 (dados de prêmio/colocação real). Não bloqueia E2.

### Modo Manager — histórico de marcos (M1 → M3, todos concluídos)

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

