# Sub-projeto C — Pipeline de rating (application layer)

**Data:** 2026-09-02
**Status:** aprovado para planejamento
**Contexto maior:** terceiro sub-projeto do FF15 (A merged, B ainda não).
Fecha a Fase-1-MVP do roadmap: `dataset persistido → overall → (simulação)`.
Depende do sub-projeto A (persistência + seed). Não depende do ETL.

## Objetivo

Ligar a matemática de overall já validada (`OverallCalculator`, `rating/domain/`)
aos dados persistidos: montar o cohort a partir do banco, computar os 5 overalls
de role de um `team_season` + o overall geral, e servir isso por HTTP com um
cache read-through próprio do contexto `rating`.

Entrega o `dict[Role, float]` que o sub-projeto B (orquestração de partida) vai
consumir, e o `overall_geral` que o Fantasy Manager (F) e a liga (D) vão ler.

**Não-objetivos:** blend do perfil solo queue no overall (fica pros fatores v2);
champion pool analysis / playstyle clustering; orquestração de partida; qualquer
recalibração das constantes de `rating/domain/services.py`.

## Decisões de design (tomadas no brainstorm)

1. **Cache read-through, tabela própria do `rating`.** Nova tabela
   `team_season_overall` (não colunas em `team_seasons`) — `rating` é dono do
   próprio cache, sem escrever tabela de outro contexto.
2. **Staleness = comparação armazenada × viva.** O cache guarda o
   `source_watermark` (`MAX(player_seasons.created_at)` da season no momento do
   compute). Um read é stale se a linha de cache não existe OU
   `source_watermark < MAX(player_seasons.created_at)` atual da season. Pega
   re-seed automaticamente. **Não** pega edição in-place de `player_seasons`
   (não há `updated_at`; nada edita in-place hoje).
3. **Titular por role = maior `games_played`** (empate → menor `id`). O
   `overall_geral` é a média simples dos 5 titulares.
4. **Solo queue fora.** `OverallCalculator` roda como validado, só sobre
   `PlayerSeasonProfile.as_metrics_dict()` (métricas pro).
5. **API:** `GET /rating/team-seasons/{id}` (read-through) + `POST
   /rating/recompute` (`{season_id}` → uma season; `{}` → todas). CLI equivalente
   `python -m scripts.recompute_ratings [--season-id N]`.
6. **Dropa** `team_seasons.overall_cache` e `overall_cache_updated_at` — colunas
   especulativas do schema v1, nunca usadas, substituídas pela tabela nova.

## Arquitetura

O contexto `rating` ganha `domain/entities.py` (só o model de cache),
`application/` e `infrastructure/sqlalchemy/`. `domain/services.py` e
`domain/value_objects.py` (o `OverallCalculator`, `Overall`, `CohortStats`)
**não mudam**.

```
backend/
├── alembic/versions/0002_*.py               # nova; tabela team_season_overall, dropa 2 colunas
├── scripts/
│   └── recompute_ratings/
│       ├── __init__.py
│       └── __main__.py                       # python -m scripts.recompute_ratings
├── src/
│   ├── rating/
│   │   ├── domain/
│   │   │   ├── entities.py                   # NOVO: TeamSeasonOverall (cache/read-model)
│   │   │   ├── services.py                   # + select_starters(); IncompleteRoster
│   │   │   └── value_objects.py              # + TeamOverall
│   │   ├── application/
│   │   │   ├── ports.py                      # TeamSeasonDirectory, OverallCacheRepo, TeamSeasonRef
│   │   │   └── rating_service.py             # RatingService
│   │   └── infrastructure/sqlalchemy/
│   │       ├── team_season_directory.py      # SqlAlchemyTeamSeasonDirectory
│   │       └── overall_cache_repo.py         # SqlAlchemyOverallCacheRepo
│   └── roster/domain/entities.py             # - overall_cache, - overall_cache_updated_at do TeamSeason
└── interfaces/api/
    ├── main.py                               # + include_router(rating.router)
    └── routers/rating.py                     # GET /rating/team-seasons/{id}, POST /rating/recompute
```

### Migration `0002`

Autogerada de `Base.metadata` + revisão manual (mesmo processo da `0001`:
`prepend_sys_path`, `compare_type=True`, enums já existem). Conteúdo:

- `create_table("team_season_overall", ...)` — ver schema abaixo
- `drop_column("team_seasons", "overall_cache")`
- `drop_column("team_seasons", "overall_cache_updated_at")`
- `downgrade()` espelha: recria as 2 colunas (nullable, como no v1), dropa a tabela

Revisão manual confere: a tabela tem PK+FK em `team_season_id`, `role_overalls`
é `JSONB` (não `JSON`), `computed_at` tem `server_default=func.now()`, e o
`downgrade` restaura as colunas com o tipo original (`NUMERIC(6,2)` /
`TIMESTAMPTZ`).

### `rating/domain/entities.py` (novo)

```python
from sqlalchemy.dialects.postgresql import JSONB

class TeamSeasonOverall(Base):
    """Cache/read-model do overall de um team_season. NÃO é fonte de verdade —
    sempre recomputável a partir de player_seasons via RatingService."""
    __tablename__ = "team_season_overall"

    team_season_id: Mapped[int] = mapped_column(ForeignKey("team_seasons.id"), primary_key=True)
    geral: Mapped[float] = mapped_column(Numeric(6, 2, asdecimal=False))
    role_overalls: Mapped[dict] = mapped_column(JSONB)     # {"TOP": 78.2, "JUNGLE": 71.0, "MID":.., "ADC":.., "SUPPORT":..}
    source_watermark: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
```

`role_overalls` chaveado por `Role.value` (string), valores `float`.

### `roster/domain/entities.py` (mudança)

`TeamSeason` perde `overall_cache: Mapped[float | None]` e
`overall_cache_updated_at: Mapped[datetime | None]`. Nada mais no model muda
(`final_standing`, relationships `team`/`season`, `created_at`, o
`Index("idx_team_seasons_season", "season_id")` ficam). Grep confirma que nada
lê essas colunas (foram adicionadas especulativas no v1).

## Domínio novo (puro)

### `select_starters` (em `rating/domain/services.py`)

```python
class IncompleteRoster(Exception):
    def __init__(self, missing_roles: list[Role]): ...

def select_starters(player_seasons: list[PlayerSeasonProfile]) -> dict[Role, PlayerSeasonProfile]:
    """Por role, o player_season com maior games_played (empate -> menor id).
    Levanta IncompleteRoster(missing) se faltar alguma das 5 roles de ROLES."""
```

- agrupa por `ps.role`; dentro de cada role, `key=(-games_played, id)` e pega o primeiro
- `ROLES = (TOP, JUNGLE, MID, ADC, SUPPORT)`; roles ausentes → `IncompleteRoster(sorted missing)`
- lista vazia → `IncompleteRoster` com todas as 5

### `TeamOverall` (em `rating/domain/value_objects.py`)

```python
@dataclass(frozen=True)
class TeamOverall:
    team_season_id: int
    role_overalls: dict[Role, Overall]     # exatamente as 5
    geral: Overall

    @classmethod
    def from_role_overalls(cls, team_season_id: int, role_overalls: dict[Role, Overall]) -> "TeamOverall":
        mean_value = round(sum(o.value for o in role_overalls.values()) / len(role_overalls), 1)
        return cls(team_season_id, dict(role_overalls), Overall(mean_value))
```

`Overall` já valida `[0, 100]` no `__post_init__` — média de 5 valores no
intervalo continua no intervalo, sem caso de erro novo.

## Application layer

### `rating/application/ports.py`

```python
@dataclass(frozen=True)
class TeamSeasonRef:
    season_id: int
    region_id: int

@runtime_checkable
class TeamSeasonDirectory(Protocol):
    def resolve(self, team_season_id: int) -> TeamSeasonRef | None: ...
    def team_season_ids(self, season_id: int | None) -> list[int]: ...
    def source_watermark(self, season_id: int) -> datetime | None: ...

@runtime_checkable
class OverallCacheRepo(Protocol):
    def get(self, team_season_id: int) -> TeamSeasonOverall | None: ...
    def upsert(self, team_season_id: int, geral: float, role_overalls: dict[str, float],
               source_watermark: datetime, computed_at: datetime) -> None: ...
```

Sem import de SQLAlchemy neste arquivo (importa só `typing`, `datetime`,
`dataclasses`, `TeamSeasonOverall` do domínio, `Role`).

O cohort vem do port **já existente** `performance.application.ports.PlayerSeasonRepository`
(`list_for_cohort(role, season_id, region_id)`, `list_for_team_season(team_season_id)`) —
injetado direto no `RatingService`.

### `rating/application/rating_service.py`

```python
class RatingService:
    def __init__(self, player_seasons: PlayerSeasonRepository,
                 directory: TeamSeasonDirectory, cache: OverallCacheRepo) -> None: ...

    def compute(self, team_season_id: int) -> TeamOverall
    def get(self, team_season_id: int) -> TeamOverall
    def recompute(self, season_id: int | None) -> RecomputeReport
```

Exceções da application layer (o router mapeia p/ status):

- `TeamSeasonNotFound(team_season_id)` — `directory.resolve` devolveu `None`
- `SeasonHasNoData(season_id)` — `source_watermark` devolveu `None`
- `IncompleteRoster` (do domínio) — propagada

**`compute(team_season_id) -> TeamOverall`** (não toca cache):
1. `ref = directory.resolve(id)`; `None` → `TeamSeasonNotFound`
2. `starters = select_starters(player_seasons.list_for_team_season(id))` — pode levantar `IncompleteRoster`
3. para cada `role, ps` em `starters`:
   - `cohort = player_seasons.list_for_cohort(role, ref.season_id, ref.region_id)`
   - `cohort_metrics = {m: [c.as_metrics_dict()[m] for c in cohort] for m in METRICS}`
   - `role_overalls[role] = _CALCULATOR.compute(role, ps.as_metrics_dict(), cohort_metrics)`
   - (`_CALCULATOR = OverallCalculator()` — const de módulo, stateless)
4. `TeamOverall.from_role_overalls(id, role_overalls)`

**`get(team_season_id) -> TeamOverall`** (read-through):
1. `ref = directory.resolve(id)`; `None` → `TeamSeasonNotFound`
2. `wm = directory.source_watermark(ref.season_id)`; `None` → `SeasonHasNoData`
3. `cached = cache.get(id)`
4. se `cached is not None and cached.source_watermark >= wm`:
   → devolve `_from_cache(cached)`, `from_cache=True`
5. senão: `result = compute(id)`;
   `cache.upsert(id, result.geral.value, {r.value: o.value for r, o in result.role_overalls.items()}, wm, _now())`;
   devolve `result`, `from_cache=False`

`from_cache` é carregado num campo do retorno do service — `get` devolve
`(TeamOverall, from_cache: bool)`, ou um wrapper `GetResult`. **Decisão:** `get`
devolve `TeamOverall` e um `bool`; o router monta o DTO. (`compute` devolve só
`TeamOverall`.)

`_from_cache(row: TeamSeasonOverall) -> TeamOverall`: reconstrói
`role_overalls` de `{str: float}` para `{Role: Overall}`, `geral = Overall(row.geral)`.

**`recompute(season_id: int | None) -> RecomputeReport`**:
- `RecomputeReport = {recomputed: int, skipped: list[SkippedTeamSeason]}` onde
  `SkippedTeamSeason = {team_season_id: int, reason: str}`
- para cada `ts_id` em `directory.team_season_ids(season_id)`:
  - `try`: `r = compute(ts_id)`; `cache.upsert(...)`; `recomputed += 1`
  - `except (IncompleteRoster, SeasonHasNoData) as e`: append a `skipped` com `reason`
  - `TeamSeasonNotFound` não deve acontecer (ids vêm do directory) — se acontecer, propaga (bug)
- não faz `commit` — o caller (`__main__` / router) decide

`_now()` = `datetime.now(timezone.utc)`, inline no service (não injetado; os
testes de determinismo do overall já cobrem o cálculo, o service testa
orquestração).

## Infra

### `rating/infrastructure/sqlalchemy/team_season_directory.py`

`SqlAlchemyTeamSeasonDirectory(session: Session)`:

- `resolve`:
  ```python
  select(TeamSeason.season_id, League.region_id)
    .join(Season, Season.id == TeamSeason.season_id)
    .join(League, League.id == Season.league_id)
    .where(TeamSeason.id == team_season_id)
  ```
  → `TeamSeasonRef(season_id, region_id)` ou `None`
- `team_season_ids`: `select(TeamSeason.id).order_by(TeamSeason.id)`, com
  `.where(TeamSeason.season_id == season_id)` se `season_id is not None`
- `source_watermark`:
  ```python
  select(func.max(PlayerSeasonProfile.created_at))
    .join(TeamSeason, TeamSeason.id == PlayerSeasonProfile.team_season_id)
    .where(TeamSeason.season_id == season_id)
  ```
  → `datetime` ou `None` (season sem player_seasons)

Joins cross-context por coluna FK explícita — padrão do
`SqlAlchemyPlayerSeasonRepository` (sem `relationship()` cross-context).

### `rating/infrastructure/sqlalchemy/overall_cache_repo.py`

`SqlAlchemyOverallCacheRepo(session: Session)`:

- `get`: `session.get(TeamSeasonOverall, team_season_id)`
- `upsert`:
  ```python
  from sqlalchemy.dialects.postgresql import insert as pg_insert
  stmt = pg_insert(TeamSeasonOverall).values(
      team_season_id=..., geral=..., role_overalls=..., source_watermark=..., computed_at=...)
  stmt = stmt.on_conflict_do_update(
      index_elements=["team_season_id"],
      set_=dict(geral=stmt.excluded.geral, role_overalls=stmt.excluded.role_overalls,
                source_watermark=stmt.excluded.source_watermark, computed_at=stmt.excluded.computed_at))
  session.execute(stmt)
  ```
  Não faz `commit`.

## CLI

`backend/scripts/recompute_ratings/__init__.py` (vazio) +
`backend/scripts/recompute_ratings/__main__.py`:

```python
def main(argv: list[str] | None = None) -> None:
    # argparse: --season-id (int, opcional)
    session = SessionLocal()
    try:
        service = RatingService(
            SqlAlchemyPlayerSeasonRepository(session),
            SqlAlchemyTeamSeasonDirectory(session),
            SqlAlchemyOverallCacheRepo(session),
        )
        report = service.recompute(args.season_id)
        session.commit()
    finally:
        session.close()
    print(f"recomputed: {report.recomputed}")
    for s in report.skipped:
        print(f"  skipped team_season {s.team_season_id}: {s.reason}")
```

## Router

`backend/interfaces/api/routers/rating.py` — `APIRouter(prefix="/rating", tags=["rating"])`,
registrado em `main.py` (`app.include_router(rating.router)`), reusa
`interfaces.api.deps.get_session`.

- **`GET /rating/team-seasons/{team_season_id}`** → `TeamOverallOut`:
  ```python
  class TeamOverallOut(BaseModel):
      team_season_id: int
      geral: float
      role_overalls: dict[str, float]     # {"TOP": 78.2, ...}
      from_cache: bool
  ```
  - `RatingService(...).get(id)` → `(team_overall, from_cache)`
  - `session.commit()` (o read-through pode ter escrito o cache)
  - `TeamSeasonNotFound` → 404; `SeasonHasNoData` → 404
    (`detail="season sem player_seasons"`); `IncompleteRoster` → 422
    (`detail={"missing_roles": [...]}`)
- **`POST /rating/recompute`** → body `RecomputeIn {season_id: int | None = None}`:
  - `RatingService(...).recompute(body.season_id)` → `session.commit()`
  - resposta `{recomputed: int, skipped: [{team_season_id, reason}]}`
  - `season_id` que não existe → `team_season_ids` volta `[]` → `{recomputed: 0, skipped: []}` (não é erro)

Os três `SqlAlchemy*` são instanciados por request com a `session` da dep.

## Impacto em arquivos existentes

- `backend/src/roster/domain/entities.py` — `TeamSeason` perde 2 colunas.
- `backend/interfaces/api/main.py` — registra `rating.router`.
- `backend/tests/conftest.py` — `_db_baseline` TRUNCATE ganha `team_season_overall`.
- `backend/tests/test_migrations.py` — `EXPECTED_TABLES` + `team_season_overall`
  (17); novo assert de que `overall_cache` / `overall_cache_updated_at` não são
  colunas de `team_seasons`.
- `README.md` / `CLAUDE.md` — comando `python -m scripts.recompute_ratings`;
  contexto `rating` ganha application/infra; nota do cache read-through.

Nada muda em `rating/domain/services.py:OverallCalculator` (só ganha
`select_starters` + `IncompleteRoster` no mesmo arquivo),
`rating/domain/value_objects.py:{Overall,CohortStats}`, os 9+ testes de
`tests/rating/test_overall_calculator.py`, ou o sub-projeto A fora dos 2 pontos
acima.

## Testes

### Puros (`pytest -m "not db"`)

| Arquivo | Cobre |
|---|---|
| `tests/rating/domain/test_select_starters.py` | mais `games_played` ganha; empate → menor `id`; role faltando → `IncompleteRoster(missing)`; lista vazia → 5 missing |
| `tests/rating/domain/test_team_overall.py` | `from_role_overalls`: `geral` = média das 5 arredondada a 1 casa; `role_overalls` preservado |
| `tests/rating/application/test_rating_service.py` | fakes in-memory dos 3 ports: `compute` passa o cohort certo por role ao calculator; `get` com cache ausente → computa + `upsert` 1×; `get` com `source_watermark >= wm` → devolve do cache, **0** chamadas a `list_for_cohort` (spy); `get` com `source_watermark < wm` → recomputa; `recompute` itera todos, `IncompleteRoster` num time vira `skipped` sem abortar |

### `@pytest.mark.db`

| Arquivo | Cobre |
|---|---|
| `tests/rating/infrastructure/test_team_season_directory.py` | `resolve` traz `season_id`+`region_id` certos; `team_season_ids(None)` vs `(sid)`; `source_watermark` = MAX(created_at) de 2 player_seasons com datas distintas; `resolve` de id inexistente → `None`; `source_watermark` de season vazia → `None` |
| `tests/rating/infrastructure/test_overall_cache_repo.py` | `upsert` insere; segundo `upsert` mesmo `team_season_id` atualiza (on-conflict), 1 linha só; `get` devolve o model; `get` de ausente → `None` |
| `tests/interfaces/test_rating_api.py` | seed mínimo via fixtures: `GET` → `from_cache: false` + linha persistida; segundo `GET` sem mudança → `from_cache: true`; inserir `player_season` com `created_at` mais novo → próximo `GET` `from_cache: false`; `POST /rating/recompute {season_id}` → `recomputed` = nº de times; `GET` de team_season inexistente → 404; roster incompleto (4 roles) → 422 com `missing_roles` |
| `tests/scripts/test_recompute_ratings.py` | `generate(SMALL)` + `load` + `main([])` → linhas em `team_season_overall` = nº de team_seasons; `main(["--season-id", str(sid)])` → só os daquela season |
| `tests/test_migrations.py` | `team_season_overall` em `EXPECTED_TABLES`; `overall_cache`/`overall_cache_updated_at` ausentes de `inspect(engine).get_columns("team_seasons")` |

`tests/rating/test_overall_calculator.py` — intocado.

## Critério de pronto

```
docker compose up -d db
cd backend
alembic upgrade head                       # 17 tabelas; team_seasons sem overall_cache*
python -m scripts.seed
python -m scripts.recompute_ratings        # "recomputed: 120"
pytest                                     # verde
pytest -m "not db"                         # verde (inclui os testes puros de rating)
alembic check                              # limpo
python -m scripts.seed                     # o _db_baseline (fixture de sessão) faz
python -m scripts.recompute_ratings        # TRUNCATE ... CASCADE — re-semear após pytest
uvicorn interfaces.api.main:app --reload
curl localhost:8000/rating/team-seasons/1  # {geral, role_overalls: {...}}; from_cache: true
                                           # (recompute_ratings já populou); rode contra
                                           # um team_season não-recomputado p/ ver false
```

## Riscos e mitigações

- **`OverallCalculator` instanciado por role** — é `@dataclass` stateless com
  `shrinkage_k` default; uma const de módulo `_CALCULATOR` basta. Sem risco de
  estado compartilhado.
- **Staleness não pega edição in-place de `player_seasons`** — aceito: não há
  `updated_at` nem mecanismo de edição hoje; o re-seed (novo `created_at`) é
  pego. Quando o ETL (E) chegar com update incremental, adiciona-se
  `player_seasons.updated_at` e troca-se a fonte do watermark.
- **`GET` que escreve (read-through faz `upsert`)** — o endpoint faz
  `session.commit()` explícito. Se o `upsert` falhar, o request falha (500) em
  vez de servir sem cachear; aceitável — a falha é de banco, não de lógica.
- **Cohort inclui o próprio titular** — correto e esperado pelo
  `OverallCalculator` (o docstring do `compute` diz "inclui o próprio jogador").
  `list_for_cohort` já traz todos os player_seasons da role/season, incluindo o
  titular.
- **`role_overalls` JSONB chaveado por string** — `Role` é `str`/`Enum`, então
  `role.value` é a chave; a leitura reconstrói `Role(key)`. Sem ambiguidade.
