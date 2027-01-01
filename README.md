<a href="https://github.com/endeavor-games"><img src="docs/assets/endeavor-logo.svg" width="28" alt="" align="absmiddle"> <strong>Endeavor Games</strong></a>

# FF15

**English** · [Português](#português)

A League of Legends esports simulator. Draft cards of real pro players, then
play a Worlds-style tournament (group stage in Bo1, playoffs in Bo3 and Bo5)
against real elite teams. Every game is simulated phase by phase (laning,
objectives, teamfights) and comes with a play-by-play of how it was won, not
just the final score.

- **Real data:** pro play stats from Oracle's Elixir and Leaguepedia, solo queue
  from the Riot API.
- **Backend:** Python, FastAPI and PostgreSQL, organized by DDD bounded contexts
  (roster, performance, rating, simulation, competition, manager).
- **Frontend:** Next.js, TypeScript and Tailwind, in English and Portuguese.

A non-commercial fan project, not endorsed by Riot Games.

### Run it

```bash
docker compose -f docker-compose.app.yml up --build --wait    # http://localhost:8080
```

The database starts migrated but empty. The Portuguese section below shows how
to seed it and run the backend on its own.

### License

The code is licensed under the [GNU AGPL-3.0](LICENSE). Player photos, team
logos and game data are not covered by it: they keep their own licenses and
owners, listed under "Fontes de dados e atribuição" below. League of Legends
and Riot Games are trademarks of Riot Games, Inc.

## Português

Simulador de elencos e temporadas de League of Legends. Monta times por
região/temporada a partir de dados reais (pro play + solo queue) e simula
partidas fase a fase (laning → objetivos → teamfight) — gerando não só o
placar, mas um narrative log de como a partida se desenrolou.

Projeto de portfólio individual, parte de um conjunto maior de simuladores
esportivos (junto de "13 a 0", equivalente para CS/Valorant, mantido como
projeto separado).

## Arquitetura

Backend em Python organizado por **bounded context (DDD)**, não por camada
técnica:

- **`roster`** — estrutura competitiva: jogadores, times, ligas, temporadas
- **`performance`** — estatísticas brutas/agregadas (perfil pro + solo queue) e ETL
- **`competition`** — séries (matches Bo1/Bo3/Bo5), jogos, stats por jogo, timeline e objetivos, e a **liga**: `LeagueOrchestrator` simula uma season inteira (grupos snake + playoff cruzado) e serve `POST /leagues/{season_id}/simulate`, `GET /leagues/{season_id}/standings` e `GET /leagues/{season_id}/bracket`
- **`rating`** — cálculo de overall (z-score → CDF, com shrinkage para cohorts pequenos) — `RatingService` liga a fórmula aos dados persistidos e serve `GET /rating/team-seasons/{id}` com cache read-through (`team_season_overall`).
- **`simulation`** — motor de partida: score por fase, carry-over de estado, entrosamento (chemistry) — `MatchSimulator` orquestra a partida completa (série BoN, chemistry, narrative log) e serve `POST /simulation/matches`, persistindo em `matches`/`games`.
- **`manager`** — Modo Manager: draft de cartas de pro-players por rodadas no Summoner's Rift e disputa do **Mundial dos Campeões** (Fase de Grupos MD1 + Playoffs MD3/MD5) contra 7 equipes de elite reais com cálculo de química e força adaptada.

Cada contexto segue `domain/` → `application/` → `infrastructure/`. O
domínio não conhece FastAPI. Os models SQLAlchemy 2.0 *são* as entidades de
domínio (`domain/entities.py`) — decisão pragmática para um projeto de
portfólio, ver `docs/superpowers/specs/2026-09-02-persistencia-seed-sintetico-design.md`.
Os repositórios são `Protocol` em `application/ports.py`, implementados em
`infrastructure/sqlalchemy/`. A matemática de rating/simulação (`domain/services.py`)
opera sobre dicts e permanece desacoplada do ORM.

```
backend/
├── src/{roster,performance,rating,simulation,competition,shared_kernel}/
├── interfaces/api/       # routers FastAPI, um por bounded context
└── tests/                # testes de regressão da validação de design

docs/
├── reference/            # referências (schema SQL histórico)
└── superpowers/          # specs e planos

frontend/                 # Next.js + TypeScript + Tailwind
```

## Rodando o backend

```bash
docker compose up -d db            # PostgreSQL 16
cd backend
pip install -e ".[dev]"
alembic upgrade head               # cria schema (22 tabelas, 7 enums)
python -m scripts.seed --version 2             # popula dataset sintético (~600 player_seasons)
python -m scripts.recompute_card_overalls --version 2  # popula o overall por carta (player_season_overall)
python -m scripts.recompute_ratings --version 2        # popula o cache de overall dos times (depois das cartas: usa o overall delas)
pytest                             # suíte completa (precisa do Postgres pros testes @pytest.mark.db)
pytest -m "not db"                 # só os testes que não tocam banco
# `pytest` esvazia o banco via o fixture de sessão — re-rode `scripts.seed` +
# `scripts.recompute_card_overalls` + `scripts.recompute_ratings` antes de usar a API localmente.
python -m uvicorn interfaces.api.main:app --reload
```

## Rodando tudo em containers

Site, API e banco juntos, no mesmo endereço (`/` é o site, `/api` é a API):

```bash
docker compose -f docker-compose.app.yml up --build --wait    # http://localhost:8080
docker compose -f docker-compose.app.yml down -v              # para e apaga o banco daqui
```

O banco é separado do de desenvolvimento e nasce migrado, mas vazio. Para o
painel `/admin`, defina `FF15_ADMIN_TOKEN` antes de subir.

## Fontes de dados e atribuição

Este projeto consome (ou pretende consumir, conforme o ETL for implementado)
dados das seguintes fontes:

- **[Leaguepedia](https://lol.fandom.com)** (via Cargo API) — licenciado sob
  **CC BY-SA 3.0**. Atribuição obrigatória por artigo/tabela consumida.
- **[Riot Games API](https://developer.riotgames.com)** — uso sujeito à
  política **["Legal Jibber Jabber"](https://www.riotgames.com/en/legal)** da
  Riot Games. Este projeto **não é endossado nem patrocinado pela Riot
  Games**. Uso não-comercial, respeita rate limits oficiais.
- **[Oracle's Elixir](https://oracleselixir.com)** — dados fornecidos
  gratuitamente por Tim Sevenhuysen para uso de analistas, comentaristas e
  fãs. Crédito obrigatório a OraclesElixir.com.

League of Legends e Riot Games são marcas registradas da Riot Games, Inc.

## Status

MVP do motor de simulação foi fechado: dataset → overall → simulação → resultado + narrative log. A fórmula de overall, a agregação por fase, o carry-over de estado e o sistema de entrosamento foram validados com dados sintéticos (ver `backend/tests/`). Os ETLs de ingestão da Oracle's Elixir (`python -m scripts.etl_oracles_elixir`, CSVs anuais em `backend/data/oracles_elixir/`) e da Riot API para solo queue (`python -m scripts.etl_riot_soloq`, rank/LP + pool de campeões) estão implementados; o ETL de Leaguepedia/Cargo tem a bio de jogador implementada (E3a — `python -m scripts.etl_leaguepedia_bio`, país/região de origem/idade/nome real) e os prêmios individuais e colocações de playoff reais implementados (E3b — `python -m scripts.etl_leaguepedia_awards`, MVP/All-Pro e final_standing).

## Licença

O código está sob a [GNU AGPL-3.0](LICENSE). Fotos de jogadores, logos de
times e dados de partidas não entram nela: continuam com as licenças e os
donos listados em "Fontes de dados e atribuição".
