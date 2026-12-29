# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Comandos

Backend (rodar de dentro de `backend/`):

```bash
docker compose up -d db                              # PostgreSQL (necessário pros testes @pytest.mark.db)
cd backend
pip install -e ".[dev]"
alembic upgrade head                                 # aplica migrations
python -m scripts.seed                               # popula dataset sintético (só para os testes; não é o banco do site)
python -m scripts.build_real_db                      # monta o banco do site (vazio e já migrado) com dados do Leaguepedia: estatísticas, bio, prêmios e overalls
python -m scripts.recompute_card_overalls            # (re)computa o overall congelado de cada carta (player_season_overall — Modo Manager)
python -m scripts.recompute_ratings                  # recomputa/cacheia overall dos times (team_season_overall) — DEPOIS das cartas: usa o overall delas
python -m scripts.etl_oracles_elixir --league LCK --years 2024,2025   # ingere CSV real da Oracle's Elixir (baixa de 2023 a 2025 pelo Google Drive da Oracle's Elixir para backend/data/oracles_elixir/)
python -m scripts.oe_game_shapes                     # refaz src/simulation/domain/game_shapes.json (jogos reais que os lances copiam) a partir dos CSVs de 2023 a 2025
python -m scripts.live_fixtures                      # refaz frontend/tests/lib/live-games.mjs, as partidas de exemplo dos testes da tela
python -m scripts.etl_leaguepedia_stats --all         # estatísticas reais das cinco ligas (2023 a 2025) via Leaguepedia Cargo, cache em backend/data/leaguepedia_cache/
python -m scripts.etl_riot_soloq --all               # sincroniza solo queue via Riot API (RIOT_API_KEY no .env)
python -m scripts.etl_leaguepedia_bio --all           # backfill de bio (país/região/idade) via Leaguepedia Cargo
python -m scripts.etl_leaguepedia_awards --all        # prêmios individuais e colocações de playoff via Leaguepedia Cargo
python -m scripts.etl_leaguepedia_images --all        # fotos de jogador e logos de time do Leaguepedia → frontend/public + lib/*.data.ts
pytest                                               # suíte completa
pytest -m "not db"                                   # pula testes que precisam de Postgres
pytest tests/scripts/test_generate.py -v             # um arquivo
pytest tests/rating/test_overall_calculator.py::test_shrinkage_pulls_small_cohort_toward_global_baseline
ruff check .                                         # lint (mesmo gate do CI)
python -m uvicorn interfaces.api.main:app --reload
```

Simular uma partida: `POST /simulation/matches` com `{team_season_a_id, team_season_b_id, match_format: "BO1"|"BO3"|"BO5", seed?}` → série + narrative log; persiste em `matches`/`games`.

Simular uma liga inteira: `POST /leagues/{season_id}/simulate` com `{seed?}` (query `force=true` re-simula) → fase de grupos BO3 (2 grupos snake por rating) + playoff cruzado (QF/SF BO3, Final BO5); persiste em `matches` (`stage` GROUP/PLAYOFF, `round`), grava uma linha em `league_runs` (com a colocação simulada em `final_standings` JSONB — `team_seasons.final_standing` é a colocação REAL do ETL e a simulação nunca a toca). Leitura: `GET /leagues/{season_id}/standings` e `GET /leagues/{season_id}/bracket`.

Modo Manager (Draft no Rift por Rodadas & Mundial dos Campeões): `POST /runs` inicia uma run (`round=1`, `rerolls_remaining=3`, `hand` com 5 cartas); `POST /runs/{run_id}/pick` escolhe uma carta da mão (`{player_season_id}`) preenchendo o slot correspondente e avançando de rodada (fecha em `ROSTER_LOCKED` no 5º pick com `hand=None`); `POST /runs/{run_id}/reroll` queima 1 re-roll do orçamento global (3) e sorteia nova mão de 5 cartas para as posições vagas; `GET /runs` lista o histórico e `GET /runs/{run_id}` hidrata o estado e a mão determinística sob demanda. Torneio: `POST /runs/{run_id}/tournament/start` inicia o Mundial dos Campeões sorteando 7 adversários reais; `POST /runs/{run_id}/tournament/play-round` avança rodada a rodada na Fase de Grupos (MD1) e Playoffs (Quartas/Semis MD3, Final MD5) retornando `last_user_match` com placar, narrative log, `games_narrative` (um por game, com os lances em `timeline`) e `rosters` (os titulares dos dois lados); `GET /runs/{run_id}/tournament` consulta o estado do torneio. `GET /roster/team-seasons` lista os times para simulações rápidas.

Testes marcados `@pytest.mark.db` usam a fixture `db_session` (transação revertida no teardown) e são pulados se o Postgres não responder. `pytest` esvazia o banco para o qual aponta (`_db_baseline` faz `TRUNCATE ... CASCADE`), por isso só roda em um banco com "test" no nome (ex.: `DATABASE_URL=postgresql://ff15:ff15@localhost:5432/ff15_test2 pytest`). O banco do site é montado com `python -m scripts.build_real_db`; o seed é para os testes. Re-semear um banco de testes: `alembic downgrade base && alembic upgrade head && python -m scripts.seed && python -m scripts.recompute_card_overalls && python -m scripts.recompute_ratings`.

`pyproject.toml` fixa `pythonpath = ["."]` — imports são absolutos a partir de `src.` e `interfaces.` sempre rodando de `backend/`. Lint via `ruff` (`[tool.ruff]` no `pyproject.toml`, escopo enxuto: F/E4/E7/E9/I/UP); não há formatter configurado (`ruff format` não adotado).

CI em `.github/workflows/ci.yml` (dispara em push pra `main` e em todo PR): job **backend** (Postgres 16 de serviço → `pip install -e ".[dev]"` → `ruff check` → `alembic upgrade head` + `alembic check` → `pytest -q` com os `@pytest.mark.db`) job **frontend** (`npm ci` → `npm run lint` → `npm run build`) e job **containers** (sobe o `docker-compose.app.yml` e confere site, API, banco e token de admin pelo mesmo endereço). Com os três verdes, o job **images** publica `ghcr.io/endeavor-games/ff15-api` e `ff15-web`, marcadas com o commit, para o ambiente de QA (push na `main` e PR para `main` ou `development`; PR de fork não publica). Em seguida o job **deploy** (`.github/scripts/qa.sh`, secret `QA_DEPLOY_TOKEN`) pede ao servidor de QA para subir a versão: `ff15-pr-N.ranierdc.duckdns.org` por PR, com o link em um comentário, e `ff15-qa.ranierdc.duckdns.org` para a `main`. `qa-cleanup.yml` apaga o ambiente quando o PR fecha.

Containers: `backend/Dockerfile` e `frontend/Dockerfile`; `docker compose -f docker-compose.app.yml up --build --wait` sobe tudo em `http://localhost:8080`, com banco próprio. O site chama a API em `/api` (`NEXT_PUBLIC_API_URL`, gravado no build), e o proxy tira esse prefixo. A API também lê segredos de `/run/secrets/<campo>`; variável de ambiente tem prioridade.

Frontend (rodar de dentro de `frontend/`):

```bash
npm install
npm run dev        # Inicia o Next.js 15 na porta 3000 (http://localhost:3000)
npm run build      # Build de produção
npm run lint       # Linter Next.js/ESLint
```

Rotas do Frontend:
- `/` — Início: chamada para o draft com três cartas gravadas no código (não depende da API) e links para Partida rápida e Ligas.
- `/manager` — Modo Manager: entrada com os drafts do jogador (`RunLobby`), draft e time completo na mesma tela (`DraftScreen`, com o mapa em `RiftBoard` e a carta em `PlayerCard`) e o Mundial (`TournamentScreen`, com `GroupTable`, `Bracket` e `MatchResult`, que as outras telas também usam).
- `/simulation` — Partida rápida entre dois times de qualquer liga e ano (MD1/MD3/MD5, aceita `?teamA=` e `?teamB=` com ids de team_season): passa ao vivo em `LiveMatch` e depois mostra o resultado em `MatchResult`.
- `/leagues` — Ligas por temporada: classificação dos grupos com a colocação final (`GroupTable`) e mata-mata (`Bracket`). "Simular de novo" só aparece com a chave de admin salva no navegador.
- `/como-jogar`, `/sobre`, `/faq`, `/termos`, `/privacidade`, `/creditos` — páginas de texto, todas em `TextPage`, com o conteúdo em `content/pt` e `content/en`.
- `/admin` — painel de balanceamento (exige `ADMIN_TOKEN`); ainda no estilo antigo.

Idiomas (português e inglês, menos o admin): spec em `docs/superpowers/specs/2026-12-28-idiomas-design.md`.
- As páginas ficam em `app/[lang]/`. O português não tem prefixo (`/manager`); o inglês é `/en` + o mesmo nome (`/en/manager`). `middleware.ts` aplica a decisão de `lib/i18n/lang.ts`, e `/pt/...` é endereço interno. O link do rodapé (`LanguageLink`) salva a escolha no cookie `ff15_lang`.
- Toda frase nova entra nos dois idiomas: `lib/i18n/pt.ts` e `en.ts` (o `tsc` acusa a que faltar) ou `content/`. Telas usam `useT()`, páginas do servidor `dict(lang)`, e as funções de `lib/` recebem o dicionário como último parâmetro. Link interno é sempre `LocalLink`.
- As frases do resumo da partida ainda vêm do servidor, em português.

Visual do frontend: spec em `docs/superpowers/specs/2026-12-21-redesign-visual-design.md`. Sem selos, setas, brilho, emoji nem "OVR" fora do admin (`tests/components/copy.test.mjs` confere).
- Bordas das cartas (`public/img/frames/0.webp` a `9.webp`): geradas por `node docs/mockups/direcao-visual/bordas.cjs`.
- Partida ao vivo: `components/live/` (`LiveMatch`, desenho em `draw.ts`) sobre três módulos sem React nem DOM: `lib/live.ts` (lances em placar por instante), `lib/scene.ts` (movimento, câmera e efeitos) e `lib/arena.ts` (imagem do mapa e posições, num lugar só para poder trocar o mapa). `lib/effects.ts` guarda a escolha de efeitos (`ff15_effects` no navegador; segue "reduzir movimento" do sistema até a pessoa escolher). No Mundial, a rodada nova só aparece quando a partida termina.
- Movimento: os cálculos (entrada em sequência, contagem, reordenação) ficam em `lib/motion.ts`; a escolha `ff15_effects` vale para o site inteiro (draft, Mundial, Ligas, início e partida ao vivo) e `EffectsToggle` troca.
- Fotos de jogador e logos de time: vêm do Leaguepedia (a mesma base do LoLdle) por `python -m scripts.etl_leaguepedia_images --all`, que grava WebP em `public/fotos` e `public/logos` e gera uma linha por arquivo, com o crédito, em `lib/photos.data.ts` e `lib/logos.data.ts` (aparecem sozinhos em `/creditos`). Só entra foto cuja página de origem diz quem é a pessoa e de um time em que ela jogou na nossa base. Sem foto, a carta usa a do jogador anônimo; o logo (`TeamLogo`) aparece ao lado do nome do time, e o logo quase preto (`dark` no `logos.data.ts`) ganha uma placa clara atrás.

## Arquitetura

Monorepo: `backend/` (Python 3.12, FastAPI + SQLAlchemy 2.1 com psycopg 3 + numpy/scipy) e `frontend/` (Next.js 15 App Router, React 19, Tailwind CSS, TypeScript).

### Backend: organizado por bounded context, não por camada

Seis contextos em `src/`, cada um com `domain/` → `application/` → `infrastructure/`. Regra dura: **o domínio não importa FastAPI**; os models SQLAlchemy 2.0 são as próprias entidades (`domain/entities.py`), a matemática de `domain/services.py` opera sobre dicts e fica desacoplada do ORM. Repositórios são `Protocol` em `application/ports.py`, implementadas em `infrastructure/sqlalchemy/`. Routers FastAPI ficam fora de `src/`, em `interfaces/api/` (um por contexto — `roster`, `competition`, `rating`, `simulation` e `manager` estão registrados em `main.py`, além de `/health`).

- **`roster`** — estrutura competitiva. Chave de modelagem: o jogador se liga a um `TeamSeason` (participação de um time numa season), nunca direto ao `Team` — resolve transferências. `regions.code` tem um vocabulário só, o do ETL (`KR/CN/EU/NA/SA/AP/VN`, em `league_map.py`): seed e Rating V2 usam os mesmos códigos, e código desconhecido cai no fator/teto default. `Player.home_region_id` (região de origem) é distinto de onde compete e alimenta o cálculo de entrosamento (identifica imports).
- **`performance`** — perfil PRO (`PlayerSeasonProfile`, granularidade por split) e perfil SOLO QUEUE (`SoloQSnapshot`, snapshot datado) são sinais **separados e distintos** do mesmo jogador, não fundíveis. `PlayerSeasonProfile.as_metrics_dict()` produz o formato que o `OverallCalculator` consome. `infrastructure/etl/` ingere dados reais: `oracles_elixir/` (CSV → `player_seasons` via `domain/etl.py` puro + `OracleElixirLoader`; `python -m scripts.etl_oracles_elixir`) e `riot/` (Riot API → `player_soloq_snapshots` / `player_champion_pool_soloq`, rank/LP + pool por mastery points; `python -m scripts.etl_riot_soloq --all`) e `leaguepedia/` (Cargo API → `UPDATE` de bio nos `players` do E1: `country`, `home_region_id` como região de ORIGEM, `birth_year`, `real_name`; `python -m scripts.etl_leaguepedia_bio --all`; e prêmios individuais + colocação real de playoff — tabelas `awards`/`player_awards`, `UPDATE` de `team_seasons.final_standing`; `python -m scripts.etl_leaguepedia_awards --all`). Nome de time vindo da wiki passa por `team_name` (`stats.py`), que tira o código de homônimo ("(European Team)", ".NA") e junta o time que trocou de nome no meio do ano (`_RENAMED`). Solo queue (E2), bio de jogador (E3a) e prêmios/colocação (E3b) implementados; falta Leaguepedia de time.
- **`rating`** — `OverallCalculator.compute()` (`domain/services.py`): z-score da métrica dentro do cohort (role + season + região) → shrinkage para a `ROLE_BASELINE` (média e desvio reais da posição) quando o cohort é pequeno (`weight_local = n / (n + shrinkage_k)`, `shrinkage_k=15`) → soma ponderada por `ROLE_WEIGHTS[role]` → `norm.cdf` → escala 0-100. `RatingService` (`application/`) monta o cohort do banco via `PlayerSeasonRepository`, pega os titulares (`select_starters`: maior `games_played` por role), computa os 5 overalls + o geral (`TeamOverall`), e cacheia em `team_season_overall` com read-through (stale se `source_watermark < MAX(player_seasons.created_at)` da season). `POST /admin/recompute/ratings` (exige `ADMIN_TOKEN`) / `python -m scripts.recompute_ratings` forçam o recompute. Há também `player_season_overall` — cache do overall por `player_season` (a "carta" do Modo Manager), computado por `CardRatingService` / `python -m scripts.recompute_card_overalls` (roda o mesmo `OverallCalculator` por `player_season`, memoizando o cohort); `CardRatingService.get` e `GET /rating/cards/{player_season_id}` são read-only.
- **`simulation`** — motor de partida em 3 fases (`LANING` → `OBJECTIVES` → `TEAMFIGHT`):
  - `PhaseScorer.score()` agrega os 5 overalls de role num score de fase via `PHASE_WEIGHTS[phase]`.
  - `CarryOverEngine.simulate_phases()` encadeia as fases por um `state` acumulado (tipo Elo/bola de neve): `effective_diff = raw_margin + state`, prob logística com constante `k`, depois `state = decay*state + gain*raw_margin`. A vantagem construída em laning/objetivos pode inverter o favorito no teamfight.
  - `ChemistryCalculator.team_modifier()` — modificador ±5% inspirado no chemistry do FIFA (splits juntos, mesma nacionalidade, mesma região).
  - `MatchSimulator` (`application/`) orquestra a partida: pega os overalls por role via C (`TeamStrengthSource` → `RatingService.get`), aplica o chemistry escalando os overalls (`adj = overall * (1 + modifier)`), roda as 3 fases, decide o vencedor de cada game por Bernoulli no `win_probability_a` do teamfight, encadeia a série BoN, cria os lances de cada game com um sorteio próprio, que não muda o vencedor (`domain/timeline.py`, `build_timeline`: copia duração, abates, torres e objetivos de um jogo real parecido da tabela `domain/game_shapes.json`, escolhido pela diferença de força, e monta os lances com as estruturas em ordem e cada objetivo só depois de nascer: torres, inibidores, torres do Nexus, dragões, Ancião, Arauto e Barão), e gera o narrative log a partir deles (`domain/narrative.py`, uma linha por game + resumo; placar e duração saem dos lances). `SqlAlchemySimulatedMatchWriter` persiste em `matches` (`is_simulated=true`, `narrative_log` JSONB) + `games`. `matches.season_id` é nullable — partida cross-era (Time Machine) grava `NULL`. `splits_together` do chemistry vem de query real sobre `player_seasons` (sufixo contíguo no calendário do time, contando a season atual; cap 3).

- **`competition`** — séries, jogos, e a **liga**: `LeagueOrchestrator` (`application/`) simula uma season inteira — `GroupStage` (split snake por rating + round-robin BO3 de grupo), `StandingsCalculator` (wins → head-to-head → game diff → sorteio semeado), `PlayoffBracket` (cruzado, QF/SF BO3, Final BO5), `assign_final_standings`. Reusa `MatchSimulator` (contexto `simulation`) por partida e persiste via `SqlAlchemySimulatedMatchWriter` com `matches.stage`/`matches.round`. `league_runs` guarda o root seed e a colocação simulada por season (UNIQUE) pra reproduzir tie-breakers na leitura. `matches.stage IS NULL` = partida exhibition (`POST /simulation/matches`).

- **`manager`** — o Modo Manager. `ManagerRun` + `ManagerRunSlot` (5 slots por run, um por role) + `ManagerRunTournament` (tabela de torneio com `state_data` JSONB). `DraftMachine` (`domain/draft.py`, puro/seedado) gera os pacotes de 3 cartas deterministicamente de `(seed, role, reroll_count)` — nunca persistidos, `GET /runs/{id}` regenera. Cada run pertence a um `player_id` (UUID anônimo do navegador, header obrigatório `X-Player-Id`); `SqlAlchemyRunRepo(session, player_id)` só enxerga as desse jogador, e a dos outros responde 404. `RunService` orquestra start/pick/reroll. `TournamentService` (`application/tournament_service.py`) e `TournamentSimulator` adaptam a força e o entrosamento do time do jogador aos protocolos do `MatchSimulator`, orquestrando a Fase de Grupos (MD1) e Playoffs (Quartas/Semis MD3, Grande Final MD5) com chaveamento automático e tie-breakers. Carta = `player_season` com overall (M1). Endpoints em `/runs`. Precisa de `recompute_card_overalls` rodado antes (o pool são só cartas avaliadas).

- **`shared_kernel`** — enums `Role`, `Phase`, `DataSource`, espelhados nos ENUMs do schema; `ExternalIdentity` (tabela `external_identity`), mapa id-externo → id nosso usado pelo ETL de ingestão.

### Constantes de tuning e o que ainda é placeholder

`ROLE_WEIGHTS`, `ROLE_BASELINE` (`rating/domain/services.py`), `GAMES_K` e a amplitude 54 (`rating/domain/calculator_v2.py`) foram calibrados em dezembro de 2026 com as estatísticas reais das cinco ligas, 2023 a 2025: média igual em toda posição e umas 3 cartas em 99. `REGION_OFFSETS` (`calculator_v2.py`) é o ponto de partida de cada liga (LCK 70, LPL 67, LEC e LCS 64, CBLOL 58), medido em jogos internacionais, e `CarryOverEngine.k` (50) é o quanto a nota decide a partida: mudar um pede rever o outro e o `NORMAL_OPPONENT_BOOST` (`manager/application/tournament_simulator.py`), que segura a chance de título. Os pontos de partida foram medidos com `k` 30; com 50 os jogos internacionais ficam mais bem previstos no geral, mas LCK e LPL ainda vencem LEC e LCS menos do que na vida real. `ROLE_WEIGHTS` divide a nota dentro da posição; quanto cada posição pesa na partida é `PHASE_WEIGHTS`. Mudou qualquer um deles, recompute cartas e depois times. `PHASE_WEIGHTS`, `SHRINKAGE_K`, `decay`/`gain` do `CarryOverEngine` e os params do `ChemistryCalculator` ainda são valores de design calibrados só com dados sintéticos. Os ETLs da Oracle's Elixir (`performance/infrastructure/etl/oracles_elixir/`, `python -m scripts.etl_oracles_elixir`) e da Riot API solo queue (E2 — `performance/infrastructure/etl/riot/`, `python -m scripts.etl_riot_soloq`) e a bio de jogador + prêmios/colocação do Leaguepedia/Cargo (E3a e E3b — `performance/infrastructure/etl/leaguepedia/`, `python -m scripts.etl_leaguepedia_bio` e `python -m scripts.etl_leaguepedia_awards`) estão implementados.

### Testes

`backend/tests/` são testes de **regressão da validação de design** portados de protótipos — travam propriedades da fórmula (ordenação de arquétipos, one-stat-wonder ignorado quando peso 0, shrinkage puxando cohort pequeno, carry-over invertendo favorito). Ao mexer nas constantes ou fórmulas, esses testes devem continuar passando ou ser conscientemente atualizados.

### Schema

`docs/reference/ff15_schema_v1.sql` é referência histórica; a fonte de verdade agora são os models em `backend/src/` + migrations em `backend/alembic/versions/`. Decisões de design documentadas no topo do arquivo de schema: `seasons` como entidade forte com faixa de patch; `games` separado de `matches` (patch muda dentro de torneio); o overall do time é cache derivado (tabela `team_season_overall`, contexto `rating`), sempre recalculável, nunca fonte de verdade; `matches.season_id` é nullable (partidas simuladas cross-era não têm season única); `matches.narrative_log JSONB` guarda o log gerado por B; `matches.is_simulated` distingue partida real de gerada; timeline snapshots + `game_objectives` existem para reconstruir a curva (não só total final) que o carry-over real vai usar.

## Fontes de dados

Consumo (planejado) exige atribuição: Leaguepedia (CC BY-SA 3.0), Riot API (não-comercial, rate limits, projeto não endossado pela Riot), Oracle's Elixir (crédito a OraclesElixir.com). Ver README para detalhes.
