-- NOTA: este arquivo é REFERÊNCIA HISTÓRICA. A fonte de verdade do schema
-- agora são os models SQLAlchemy em backend/src/**/domain/entities.py,
-- materializados via backend/alembic/versions/.
-- =============================================================================
-- FF15 — Schema PostgreSQL v1
-- Simulador de elencos e temporadas de League of Legends
-- =============================================================================
-- Decisões de design (ver contexto completo na página do projeto no Notion):
--
-- 1. `seasons` é entidade forte (não campo solto em outras tabelas), com
--    patch_start/patch_end — permite modelar "eras de meta" na simulação.
-- 2. Roster via `team_seasons`: jogador não pertence a um time "para sempre",
--    pertence a um time NUMA season. Resolve transferências naturalmente.
-- 3. Perfil pro (`player_seasons`) e perfil soloq (`player_soloq_snapshots`)
--    são tabelas separadas — granularidades temporais diferentes (split vs
--    contínuo).
-- 4. Champion pool é tabela própria (não JSON) — permite calcular profundidade
--    de pool, especialização vs generalismo via query.
-- 5. `games` separado de `matches` — patch pode mudar dentro de um torneio,
--    cada jogo individual carrega seu próprio patch/duração/lado.
-- 6. Nenhum "overall" bruto é fonte de verdade — é calculado a partir dos
--    insumos (percentil dentro da season/região). Cache opcional só por
--    performance, sempre recalculável.
-- =============================================================================

-- -----------------------------------------------------------------------------
-- ENUMS
-- -----------------------------------------------------------------------------

CREATE TYPE role_type AS ENUM ('TOP', 'JUNGLE', 'MID', 'ADC', 'SUPPORT');

CREATE TYPE match_format AS ENUM ('BO1', 'BO3', 'BO5');

CREATE TYPE side_type AS ENUM ('BLUE', 'RED');

CREATE TYPE data_source AS ENUM ('LEAGUEPEDIA', 'ORACLES_ELIXIR', 'RIOT_API', 'MANUAL');

CREATE TYPE champion_class AS ENUM ('TANK', 'FIGHTER', 'ASSASSIN', 'MAGE', 'MARKSMAN', 'SUPPORT');

-- -----------------------------------------------------------------------------
-- GEOGRAFIA / ESTRUTURA COMPETITIVA
-- -----------------------------------------------------------------------------

CREATE TABLE regions (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(64) NOT NULL,          -- 'Korea', 'Europe', 'North America', 'China'
    code        VARCHAR(8) NOT NULL UNIQUE,     -- 'KR', 'EU', 'NA', 'CN'
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE leagues (
    id          SERIAL PRIMARY KEY,
    region_id   INTEGER NOT NULL REFERENCES regions(id),
    name        VARCHAR(64) NOT NULL,           -- 'LCK', 'LEC', 'LTA North', 'LPL'
    tier        SMALLINT NOT NULL DEFAULT 1,    -- 1 = top tier, 2 = second divisão, etc.
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (region_id, name)
);

CREATE TABLE seasons (
    id           SERIAL PRIMARY KEY,
    league_id    INTEGER NOT NULL REFERENCES leagues(id),
    year         SMALLINT NOT NULL,
    split_name   VARCHAR(32) NOT NULL,          -- 'Spring', 'Summer', 'Winter'
    patch_start  VARCHAR(16) NOT NULL,           -- '14.1'
    patch_end    VARCHAR(16) NOT NULL,           -- '14.8'
    start_date   DATE NOT NULL,
    end_date     DATE,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (league_id, year, split_name)
);

-- -----------------------------------------------------------------------------
-- TIMES
-- -----------------------------------------------------------------------------

CREATE TABLE teams (
    id            SERIAL PRIMARY KEY,
    name          VARCHAR(128) NOT NULL,
    short_code    VARCHAR(16) NOT NULL,          -- 'T1', 'G2', 'GEN'
    region_id     INTEGER NOT NULL REFERENCES regions(id),
    founded_year  SMALLINT,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (short_code, region_id)
);

-- Participação de um time numa season específica — é a "âncora" do roster.
CREATE TABLE team_seasons (
    id               SERIAL PRIMARY KEY,
    team_id          INTEGER NOT NULL REFERENCES teams(id),
    season_id        INTEGER NOT NULL REFERENCES seasons(id),
    final_standing   SMALLINT,                   -- NULL até a season terminar
    overall_cache    NUMERIC(6,2),                -- derivado, recalculável — não é fonte de verdade
    overall_cache_updated_at TIMESTAMPTZ,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (team_id, season_id)
);

-- -----------------------------------------------------------------------------
-- JOGADORES
-- -----------------------------------------------------------------------------

CREATE TABLE players (
    id              SERIAL PRIMARY KEY,
    handle          VARCHAR(64) NOT NULL,          -- nick competitivo, ex: 'Faker'
    real_name       VARCHAR(128),
    country         VARCHAR(64),
    home_region_id  INTEGER REFERENCES regions(id), -- região de origem/treino (distinta de onde compete via team_seasons)
                                                       -- essencial pro cálculo de entrosamento: identifica imports
    birth_year      SMALLINT,
    primary_role    role_type,
    debut_year      SMALLINT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (handle)
);

-- Perfil PRO: uma linha por jogador por passagem em um time numa season.
CREATE TABLE player_seasons (
    id                        SERIAL PRIMARY KEY,
    player_id                 INTEGER NOT NULL REFERENCES players(id),
    team_season_id             INTEGER NOT NULL REFERENCES team_seasons(id),
    role                       role_type NOT NULL,
    games_played               SMALLINT NOT NULL DEFAULT 0,
    kda                        NUMERIC(5,2),
    cs_per_min                 NUMERIC(4,2),
    gold_share                 NUMERIC(5,4),        -- 0.0000 a 1.0000
    kill_participation         NUMERIC(5,4),
    damage_share                NUMERIC(5,4),
    vision_score_per_min       NUMERIC(4,2),
    consistency_score          NUMERIC(5,2),         -- derivado: variância de performance entre jogos
    source                     data_source NOT NULL DEFAULT 'LEAGUEPEDIA',
    created_at                 TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (player_id, team_season_id)
);

-- Perfil SOLO QUEUE: snapshot datado, independente da granularidade de season.
-- season_id é opcional — só para alinhamento temporal aproximado com o split.
CREATE TABLE player_soloq_snapshots (
    id             SERIAL PRIMARY KEY,
    player_id      INTEGER NOT NULL REFERENCES players(id),
    season_id      INTEGER REFERENCES seasons(id),
    snapshot_date  DATE NOT NULL,
    server_region  VARCHAR(8) NOT NULL,             -- servidor de soloq, ex: 'KR', 'EUW'
    rank_tier      VARCHAR(32),                       -- 'CHALLENGER', 'GRANDMASTER', etc.
    lp             INTEGER,
    source         data_source NOT NULL DEFAULT 'RIOT_API',
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- -----------------------------------------------------------------------------
-- CAMPEÕES E CHAMPION POOL
-- -----------------------------------------------------------------------------

CREATE TABLE champions (
    id              SERIAL PRIMARY KEY,
    name            VARCHAR(64) NOT NULL UNIQUE,
    primary_class   champion_class NOT NULL,
    release_year    SMALLINT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Pool em contexto PRO — ligado ao player_season (torneio/split específico).
CREATE TABLE player_champion_pool_pro (
    id                SERIAL PRIMARY KEY,
    player_season_id  INTEGER NOT NULL REFERENCES player_seasons(id),
    champion_id       INTEGER NOT NULL REFERENCES champions(id),
    games             SMALLINT NOT NULL DEFAULT 0,
    wins              SMALLINT NOT NULL DEFAULT 0,
    patch_range        VARCHAR(32),                   -- ex: '14.1-14.4', caso o pool mude no meio do split
    UNIQUE (player_season_id, champion_id)
);

-- Pool em contexto SOLO QUEUE — ligado ao snapshot (mais amplo, mais volátil).
CREATE TABLE player_champion_pool_soloq (
    id                          SERIAL PRIMARY KEY,
    player_soloq_snapshot_id    INTEGER NOT NULL REFERENCES player_soloq_snapshots(id),
    champion_id                 INTEGER NOT NULL REFERENCES champions(id),
    games                       SMALLINT NOT NULL DEFAULT 0,
    wins                        SMALLINT NOT NULL DEFAULT 0,
    mastery_points               INTEGER,
    UNIQUE (player_soloq_snapshot_id, champion_id)
);

-- -----------------------------------------------------------------------------
-- PARTIDAS
-- -----------------------------------------------------------------------------

-- Um `match` é a série (Bo1/Bo3/Bo5) entre dois team_seasons.
CREATE TABLE matches (
    id                       SERIAL PRIMARY KEY,
    season_id                INTEGER NOT NULL REFERENCES seasons(id),
    team_season_home_id       INTEGER NOT NULL REFERENCES team_seasons(id),
    team_season_away_id       INTEGER NOT NULL REFERENCES team_seasons(id),
    match_date                DATE NOT NULL,
    format                    match_format NOT NULL DEFAULT 'BO3',
    winner_team_season_id     INTEGER REFERENCES team_seasons(id),
    is_simulated               BOOLEAN NOT NULL DEFAULT false,  -- distingue partida real vs gerada pelo motor
    created_at                 TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (team_season_home_id <> team_season_away_id)
);

-- Cada `game` dentro do match tem seu próprio patch/duração/lado — importante
-- porque o patch pode mudar durante um torneio.
CREATE TABLE games (
    id                        SERIAL PRIMARY KEY,
    match_id                  INTEGER NOT NULL REFERENCES matches(id),
    game_number                SMALLINT NOT NULL,             -- 1, 2, 3...
    patch                       VARCHAR(16) NOT NULL,
    duration_seconds            INTEGER,
    blue_side_team_season_id    INTEGER NOT NULL REFERENCES team_seasons(id),
    winner_team_season_id       INTEGER REFERENCES team_seasons(id),
    created_at                  TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (match_id, game_number)
);

-- Linha de stat por jogador por game — insumo bruto para validar/recalcular
-- os agregados de player_seasons, e para comparar simulação vs realidade.
CREATE TABLE game_player_stats (
    id             SERIAL PRIMARY KEY,
    game_id        INTEGER NOT NULL REFERENCES games(id),
    player_id      INTEGER NOT NULL REFERENCES players(id),
    champion_id    INTEGER NOT NULL REFERENCES champions(id),
    role           role_type NOT NULL,
    side           side_type NOT NULL,
    kills          SMALLINT NOT NULL DEFAULT 0,
    deaths         SMALLINT NOT NULL DEFAULT 0,
    assists        SMALLINT NOT NULL DEFAULT 0,
    cs             SMALLINT NOT NULL DEFAULT 0,
    gold           INTEGER NOT NULL DEFAULT 0,
    damage_dealt   INTEGER NOT NULL DEFAULT 0,
    vision_score   SMALLINT NOT NULL DEFAULT 0,
    UNIQUE (game_id, player_id)
);

-- -----------------------------------------------------------------------------
-- FATORES V2 — timeline de gold e eventos de objetivo
-- Suportam o carry-over de estado entre fases (curva, não só total final) e a
-- "assinatura estratégica" de objetivo por time (ex: time bot-side priorizando
-- dragões vs top-side priorizando arautos/vastilarvas).
-- -----------------------------------------------------------------------------

-- Snapshot periódico de gold/xp/cs por jogador dentro de um game — permite
-- reconstruir a curva (não só o valor final), essencial pro carry-over real.
CREATE TABLE game_player_timeline_snapshots (
    id            SERIAL PRIMARY KEY,
    game_id       INTEGER NOT NULL REFERENCES games(id),
    player_id     INTEGER NOT NULL REFERENCES players(id),
    minute_mark   SMALLINT NOT NULL,              -- 5, 10, 15, 20...
    gold          INTEGER NOT NULL,
    xp            INTEGER NOT NULL,
    cs            SMALLINT NOT NULL,
    UNIQUE (game_id, player_id, minute_mark)
);

CREATE TYPE objective_type AS ENUM ('DRAGON', 'HERALD', 'VOID_GRUB', 'BARON', 'TOWER');

-- Evento de objetivo — permite calcular a "assinatura estratégica" de um time
-- (ex: dragon_priority_index vs herald_priority_index) condicionada ao lado
-- que o time jogou naquela partida.
CREATE TABLE game_objectives (
    id                SERIAL PRIMARY KEY,
    game_id           INTEGER NOT NULL REFERENCES games(id),
    objective_type    objective_type NOT NULL,
    team_season_id    INTEGER NOT NULL REFERENCES team_seasons(id),  -- quem tomou o objetivo
    game_time_seconds INTEGER NOT NULL,
    side_at_time      side_type NOT NULL              -- lado que o time jogava nesse game
);

-- -----------------------------------------------------------------------------
-- ÍNDICES DE APOIO (consultas mais comuns: roster por season, histórico de jogador,
-- partidas por season, agregações por time)
-- -----------------------------------------------------------------------------

CREATE INDEX idx_team_seasons_season         ON team_seasons(season_id);
CREATE INDEX idx_player_seasons_team_season  ON player_seasons(team_season_id);
CREATE INDEX idx_player_seasons_player       ON player_seasons(player_id);
CREATE INDEX idx_soloq_snapshots_player_date ON player_soloq_snapshots(player_id, snapshot_date DESC);
CREATE INDEX idx_matches_season              ON matches(season_id);
CREATE INDEX idx_games_match                 ON games(match_id);
CREATE INDEX idx_game_player_stats_player    ON game_player_stats(player_id);
CREATE INDEX idx_champion_pool_pro_player_season ON player_champion_pool_pro(player_season_id);
CREATE INDEX idx_timeline_snapshots_game_player   ON game_player_timeline_snapshots(game_id, player_id);
CREATE INDEX idx_game_objectives_team_season       ON game_objectives(team_season_id);
CREATE INDEX idx_players_home_region              ON players(home_region_id);
