# Sub-projeto A — Persistência + seed sintético

**Data:** 2026-09-02
**Status:** aprovado para planejamento
**Contexto maior:** primeiro de sete sub-projetos do FF15 (ver decomposição no
brainstorm). Desbloqueia B (orquestração de partida), C (pipeline de rating) e
D (liga completa). Não depende do ETL real (bloqueado neste ambiente).

## Objetivo

Dar ao FF15 uma camada de persistência PostgreSQL e um dataset sintético
reprodutível, de modo que o motor de simulação (já validado como matemática
pura) possa rodar ponta a ponta contra dados fluindo por um schema real, sem
depender da ingestão de dados externos.

Não-objetivos deste sub-projeto: orquestração de partida, cálculo de overall
sobre dados persistidos, endpoints de simulação/rating, ETL, frontend.

## Decisões de design (tomadas no brainstorm)

1. **Models SQLAlchemy = entidades de domínio.** As classes SQLAlchemy 2.0
   *são* as entidades; não há camada de conversão ORM ↔ domínio separada. Isso
   revoga a regra anterior "o domínio não conhece SQLAlchemy" — `README.md` e
   `CLAUDE.md` são atualizados para refletir a escolha.
2. **Models são a fonte de verdade do schema.** A migration inicial do Alembic
   é autogerada a partir de `Base.metadata`. `backend/schema/ff15_schema_v1.sql`
   passa para `docs/reference/ff15_schema_v1.sql` como referência histórica (os
   comentários de design são valiosos), deixando de ser fonte.
3. **Postgres real para dev e teste**, via `docker-compose`. Testes que tocam
   banco rodam em transação revertida no teardown.
4. **Seed programático com RNG semeado** (`numpy.random.default_rng`), não
   fixtures estáticas. Gerador puro (sem banco) separado do loader.
5. **Repositórios: porta abstrata (`Protocol`) + implementação SQLAlchemy.**
   Portas em `<contexto>/application/ports.py`, implementações em
   `<contexto>/infrastructure/sqlalchemy/`.
6. **API em A:** apenas `get_session()` e um endpoint de smoke
   `GET /roster/seasons`. Routers dos demais contextos ficam para B/C/D.

## Arquitetura

### Novo bounded context: `competition`

As tabelas de partida (`matches`, `games`, `game_player_stats`,
`game_player_timeline_snapshots`, `game_objectives`) não pertencem a nenhum
contexto atual. Recebem um contexto novo `src/competition/` com a estrutura
padrão `domain/` → `application/` → `infrastructure/`. O enum `objective_type`
mora em `competition/domain`.

`champions`, `player_champion_pool_pro` e `player_champion_pool_soloq` ficam em
`performance` (champion pool é sinal de performance do jogador).

### Módulos

`docker-compose.yml` fica na **raiz do repo** (não em `backend/`).

```
backend/
├── alembic.ini
├── alembic/
│   ├── env.py                     # importa Base.metadata, lê DATABASE_URL do ambiente
│   └── versions/0001_initial.py   # autogerado: 16 tabelas + todos os enums
├── scripts/
│   ├── __init__.py
│   └── seed/
│       ├── __init__.py
│       ├── __main__.py            # python -m scripts.seed
│       ├── config.py              # SeedConfig + DEFAULT_CONFIG
│       ├── generate.py            # generate(seed, config) -> SeedData  (puro)
│       └── load.py                # load(session, data)  (bulk insert em ordem de FK)
├── src/
│   ├── shared_kernel/
│   │   ├── value_objects.py       # enums: + match_format, side_type, champion_class
│   │   ├── config.py              # Settings (pydantic-settings), lê DATABASE_URL
│   │   └── database.py            # Base declarativa, naming_convention, engine, SessionLocal
│   ├── roster/
│   │   ├── domain/entities.py     # Region, League, Season, Team, TeamSeason, Player -> models
│   │   ├── application/ports.py   # SeasonRepository, RosterRepository (Protocol)
│   │   └── infrastructure/sqlalchemy/
│   │       ├── season_repository.py
│   │       └── roster_repository.py
│   ├── performance/
│   │   ├── domain/entities.py     # PlayerSeasonProfile, SoloQSnapshot, Champion,
│   │   │                          #   PlayerChampionPoolPro, PlayerChampionPoolSoloq -> models
│   │   ├── application/ports.py   # PlayerSeasonRepository (Protocol)
│   │   └── infrastructure/sqlalchemy/player_season_repository.py
│   ├── competition/
│   │   └── domain/entities.py     # Match, Game, GamePlayerStats,
│   │                              #   GamePlayerTimelineSnapshot, GameObjective -> models
│   ├── rating/                    # inalterado
│   └── simulation/                # inalterado
└── interfaces/api/
    ├── main.py                    # + include_router(roster.router)
    ├── deps.py                    # get_session()
    └── routers/
        ├── __init__.py
        └── roster.py              # GET /roster/seasons
```

`docs/reference/ff15_schema_v1.sql` — schema movido (era `backend/schema/`).

### `shared_kernel/database.py`

```python
from sqlalchemy import MetaData, create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from src.shared_kernel.config import get_settings

NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)

engine = create_engine(get_settings().database_url, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
```

A `naming_convention` é obrigatória antes da primeira autogeração — sem ela o
Alembic emite nomes de constraint inconsistentes entre ambientes.

### `shared_kernel/config.py`

`pydantic-settings` `BaseSettings` com `database_url: str`, lendo de `.env` /
ambiente. `get_settings()` com `lru_cache`. Nova dependência em `pyproject.toml`:
`pydantic-settings>=2.4`.

### Conversão das entidades

Cada dataclass de entidade vira `class X(Base)` com `Mapped[...]` /
`mapped_column`. Regras:

- `__tablename__` exatamente como no schema (`regions`, `player_seasons`, …).
- `Player`, `Team`, etc. deixam de ser `frozen` (models são mutáveis).
- Enums via `mapped_column(SqlEnum(Role, name="role_type"))`, reaproveitando o
  `name` do ENUM PostgreSQL do schema original.
- `PlayerSeasonProfile.as_metrics_dict()` — método preservado sem mudança.
- Colunas `created_at` `TIMESTAMPTZ DEFAULT now()` presentes em quase todas as
  tabelas do schema: adicionadas como `mapped_column(DateTime(timezone=True),
  server_default=func.now())`.
- `NUMERIC(p,s)` do schema → `Numeric(p, s)`; o código de domínio continua
  recebendo `float` (o driver converte; para as métricas isso é aceitável).
- Relacionamentos (`relationship(...)`) definidos apenas onde os repositórios
  deste sub-projeto os percorrem (Season→League→Region, TeamSeason→Team,
  TeamSeason→player_seasons, PlayerSeason→Player). Demais FKs ficam como coluna
  escalar até um sub-projeto precisar navegá-las.

> **Nota de implementação (deliberada, decidida no planejamento):** os
> relacionamentos `TeamSeason→player_seasons` e `PlayerSeason→Player` acima
> **não foram implementados**. As Global Constraints do plano
> (`2026-09-02-persistencia-seed-sintetico.md`) sobrescreveram esta seção com
> "Sem relacionamentos ORM entre bounded contexts": `player_seasons` vive em
> `performance` e `players` em `roster`, então os repositórios usam joins
> explícitos por coluna de FK em vez de `relationship(...)` cross-context. Os
> únicos `relationship(...)` que shipparam são intra-`roster`
> (Season→League→Region, Team/Season em TeamSeason). Foi essa a abordagem
> baseada em join que shipou.
- `overall_cache` / `overall_cache_updated_at` em `team_seasons`: colunas
  presentes no model, população fica para C.

Value objects não-linha (`Overall`, `CohortStats` em `rating`; `PhaseResult`,
`SimulatedMatch` em `simulation`) permanecem dataclasses puras, sem alteração.

`rating/domain/services.py` e `simulation/domain/services.py` não mudam — a
assinatura pública deles é sobre `dict[str, float]` / `dict[Role, float]`, não
sobre entidades.

### Alembic

- `alembic init alembic` em `backend/`.
- `alembic.ini`: `script_location = alembic`, `sqlalchemy.url` vazio.
- `env.py`: importa todos os módulos de models (para registrar as tabelas em
  `Base.metadata`), define `target_metadata = Base.metadata`, resolve a URL a
  partir de `get_settings().database_url`, `context.configure(...,
  compare_type=True)`.
- `0001_initial.py`: gerada por `alembic revision --autogenerate`, revisada à
  mão para conferir que os 6 enums (`role_type`, `match_format`, `side_type`,
  `data_source`, `champion_class`, `objective_type`) e os índices de apoio do
  schema original aparecem. Uma migration cobre o schema inteiro.

### docker-compose.yml (raiz do repo)

```yaml
services:
  db:
    image: postgres:16
    environment:
      POSTGRES_USER: ff15
      POSTGRES_PASSWORD: ff15
      POSTGRES_DB: ff15
    ports: ["5432:5432"]
    volumes: ["ff15_pgdata:/var/lib/postgresql/data"]
volumes:
  ff15_pgdata:
```

Bate com `DATABASE_URL=postgresql://ff15:ff15@localhost:5432/ff15` já em
`.env.example`.

## Repositórios

Portas (`Protocol`, `@runtime_checkable`) e implementações SQLAlchemy. Só o
necessário para validar o mapeamento e destravar B/C:

| Porta | Contexto | Assinatura |
|---|---|---|
| `SeasonRepository` | roster | `list_all() -> list[Season]` · `get(season_id: int) -> Season \| None` |
| `RosterRepository` | roster | `team_seasons_for_season(season_id: int) -> list[TeamSeason]` · `players_for_team_season(team_season_id: int) -> list[Player]` |
| `PlayerSeasonRepository` | performance | `list_for_cohort(role: Role, season_id: int, region_id: int) -> list[PlayerSeasonProfile]` · `list_for_team_season(team_season_id: int) -> list[PlayerSeasonProfile]` |

`list_for_cohort` faz o join `player_seasons → team_seasons → teams` filtrando
por `teams.region_id` e `team_seasons.season_id` e `player_seasons.role`. É a
consulta central do pipeline de rating; construída agora para provar o caminho
role/season/região ponta a ponta.

Cada implementação recebe uma `Session` no construtor. Sem unit-of-work
explícito neste sub-projeto — os repositórios só leem; o seed escreve pela
`Session` diretamente.

## Seed sintético

### `SeedConfig` (`scripts/seed/config.py`)

```python
@dataclass(frozen=True)
class SeedConfig:
    regions: tuple[str, ...] = ("LCK", "LEC", "LPL", "LTA-N")  # 1 liga por região
    seasons_per_league: int = 3
    teams_per_season: int = 10
    roster_churn: float = 0.20      # fração do roster que troca entre seasons
    import_rate: float = 0.15       # fração de jogadores com home_region != região de competição
    champions: int = 10
    pro_pool_size: int = 4          # campeões no pool pro por jogador/season
    rng_seed: int = 15
```

Escala default: 4 regiões × 3 seasons × 10 times × 5 jogadores = **600
player_seasons**, cohort de 10 por (role, season, região) — igual ao número
real de times numa liga tier 1 (LCK/LEC têm ~10). Com `k=15`, o shrinkage fica
com `peso_local ≈ 10/25 = 0.4`, ou seja meio apoiado na baseline global — que é
exatamente o regime pro qual o shrinkage foi desenhado.

### `generate(config) -> SeedData` (`generate.py`, puro)

`SeedData` é uma dataclass com listas de dicts (uma por tabela), em ordem de
dependência de FK. Sem import de SQLAlchemy, sem `Session`.

Regras de geração:

- **Estrutura**: uma `region` por nome, uma `league` (tier 1) por região,
  `seasons_per_league` seasons por liga (anos 2023–2025, split "Spring"),
  `patch_start`/`patch_end` plausíveis.
- **Times**: `teams_per_season` times por região, um `team_season` por
  (time, season). Tier de força por time (sorteado uma vez por região) →
  desloca as médias de métrica dos jogadores daquele time → `final_standing`
  coerente com o tier no fim da geração.
- **Jogadores e perfis pro**: 5 jogadores por `team_season`, um por role.
  Métricas amostradas de `GLOBAL_BASELINE` (reusando o dict de
  `rating/domain/services.py`) deslocadas por `arquétipo × 0.3σ` + tier do
  time. Arquétipo por jogador: carry (`+1.8σ`), mediano (`0`), fraco
  (`-1.8σ`), distribuídos para dar spread dentro de cada cohort.
- **Continuidade de roster**: entre seasons consecutivas de uma região,
  `(1 - roster_churn)` dos jogadores permanece no mesmo time (alimenta
  `splits_together` do chemistry em sub-projeto futuro); o resto é
  redistribuído ou aposentado.
- **home_region_id**: = região de competição, exceto `import_rate` dos
  jogadores, que recebem outra região.
- **Champions**: `config.champions` campeões com `primary_class` variado.
- **Champion pool pro**: `pro_pool_size` entradas por player_season, `games`
  somando ~`games_played`, `wins` coerente com o overall implícito.
- **SoloQ**: um `player_soloq_snapshots` por jogador/season (`snapshot_date`
  dentro do split, `rank_tier`/`lp` correlacionados ao arquétipo), pool soloq
  mais amplo que o pro.
- **Determinismo**: toda aleatoriedade vem de um único
  `np.random.default_rng(config.rng_seed)`. Mesma config → bytes idênticos.

### `load(session, data)` (`load.py`)

Insere `data` na ordem de FK. Usa `session.execute(insert(Model), rows)` (bulk)
ou `add_all`. Não faz `commit` — quem chama decide (o `__main__` commita, os
testes revertem).

### `__main__.py`

`generate(DEFAULT_CONFIG)` → `load` numa `SessionLocal()` → `commit` → imprime
resumo: contagem por tabela e tamanho médio/mínimo de cohort por (role, season,
região).

## Testes

Suíte atual (9 testes unitários puros) permanece intacta e sem dependência de
infra.

### `tests/conftest.py`

- `engine` (escopo de sessão): usa `src.shared_kernel.database.engine`. Antes de
  ceder, tenta `engine.connect()`; se falhar, todos os testes marcados
  `@pytest.mark.db` recebem `pytest.skip("Postgres indisponível — docker compose up -d db")`.
- `db_session` (escopo de função): abre `connection = engine.connect()`,
  `trans = connection.begin()`, `Session(bind=connection)`, `begin_nested()`;
  no teardown faz `session.close()` / `trans.rollback()` / `connection.close()`.
  Isola cada teste sem recriar schema.
- Assume schema já migrado (`alembic upgrade head` no setup local / job de CI).

### Novos testes

| Arquivo | Cobre |
|---|---|
| `tests/roster/infrastructure/test_season_repository.py` | insere region/league/season, `list_all`/`get` retornam `Season` com relacionamento navegável |
| `tests/roster/infrastructure/test_roster_repository.py` | `team_seasons_for_season`, `players_for_team_season` |
| `tests/performance/infrastructure/test_player_season_repository.py` | `list_for_cohort` filtra por role+season+região corretamente; `list_for_team_season` |
| `tests/scripts/test_generate.py` | **puro, sem banco**: contagens batem com a config; todo cohort (role, season, região) tem tamanho esperado; determinismo (duas chamadas → saída idêntica); ordenação de FK em `SeedData` |
| `tests/scripts/test_seed_load.py` | `@pytest.mark.db`: `generate` com config reduzida + `load` numa `db_session`; todas as FKs resolvem; contagens conferem |
| `tests/interfaces/test_roster_api.py` | `@pytest.mark.db`: `TestClient` com `get_session` sobrescrito para `db_session`; `GET /roster/seasons` retorna o que o loader inseriu |

`pyproject.toml`: registrar o marker `db` em `[tool.pytest.ini_options]`
`markers`. `pytest` roda tudo; `pytest -m "not db"` mantém a experiência
offline.

## Impacto em arquivos existentes

- `backend/pyproject.toml` — `+ pydantic-settings`; marker `db`.
- `backend/src/roster/domain/entities.py` — dataclasses → models.
- `backend/src/performance/domain/entities.py` — dataclasses → models; `ChampionPoolEntry` (value object) substituído por `PlayerChampionPoolPro` / `PlayerChampionPoolSoloq` + `Champion`.
- `backend/src/shared_kernel/value_objects.py` — `+ match_format`, `side_type`, `champion_class` (enums).
- `backend/interfaces/api/main.py` — registra `roster.router`.
- `backend/schema/ff15_schema_v1.sql` → `docs/reference/ff15_schema_v1.sql`.
- `README.md`, `CLAUDE.md` — regra de pureza do domínio reescrita; comandos de setup (`docker compose`, `alembic upgrade head`, `python -m scripts.seed`).
- `.gitignore` — já cobre `.env`; nada a mudar.

Nenhuma mudança em `rating/domain/services.py`, `simulation/domain/services.py`,
`shared_kernel` além dos enums, ou nos 9 testes atuais.

## Critério de pronto

```
docker compose up -d db
cd backend
alembic upgrade head          # cria as 16 tabelas + 6 enums
python -m scripts.seed        # roda limpo, imprime resumo com cohorts
pytest                        # 9 atuais + ~6 novos arquivos, verde
pytest -m "not db"            # verde sem Postgres
uvicorn interfaces.api.main:app --reload
curl localhost:8000/roster/seasons   # retorna as seasons do seed
```

## Riscos e mitigações

- **Autogenerate do Alembic não reproduz o schema à mão fielmente** (ordem de
  colunas, `CHECK (team_season_home_id <> team_season_away_id)`, comentários).
  Mitigação: a migration inicial é revisada manualmente contra
  `docs/reference/ff15_schema_v1.sql`; `CHECK`s explícitos entram como
  `__table_args__` nos models.
- **Models = domínio acopla o núcleo ao SQLAlchemy.** Aceito conscientemente
  no brainstorm; o custo real (importar SQLAlchemy para rodar a matemática de
  fase) é baixo porque os serviços de `rating`/`simulation` operam sobre dicts.
- **Cohort sintético pequeno demais em região menor.** `teams_per_season=8`
  fixo entre regiões evita isso no default; regiões "menores" são simuladas via
  tier de força, não via tamanho de cohort, neste sub-projeto.
