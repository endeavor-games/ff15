# Sub-projeto E1 — ETL Oracle's Elixir

**Status:** design aprovado, pronto pro plano de implementação.
**Data:** 2026-09-03.
**Contexto:** primeira fatia do sub-projeto E (ingestão de dados reais). E é grande
demais pra uma spec — decompõe por fonte. E1 = só Oracle's Elixir. E2 = Riot API
(solo queue). E3 = Leaguepedia/Cargo (estrutura, bio de jogador). Cada fatia:
spec → plano → execução.

## 1. Objetivo

Substituir o dataset sintético (`scripts/seed`) por dados reais de pro play pra um
recorte pequeno (uma liga, um a dois anos), lendo os CSVs anuais da Oracle's
Elixir. O pipeline é **parametrizável** (allowlist de liga + anos) e
**idempotente** (re-rodar não duplica; expandir é só re-rodar com mais escopo).

Entregável mínimo: `python -m scripts.etl_oracles_elixir --league LCK --years 2024,2025`
popula `regions`, `leagues`, `seasons`, `teams`, `team_seasons`, `players`,
`champions`, `player_seasons` (as 7 métricas que o `OverallCalculator` consome),
`player_champion_pool_pro` — com dados reais, e o `rating`/`simulation`/`competition`
rodam sobre eles sem mudança.

**Fora de escopo E1:** solo queue (`player_soloq_snapshots`,
`player_champion_pool_soloq`), bio de jogador (país, região de origem, idade),
standings finais reais, recompute do `GLOBAL_BASELINE`, HTTP de qualquer tipo.

## 2. Decisões de design (travadas no brainstorm)

1. **Só Oracle's Elixir.** Sem Leaguepedia, sem Riot nesta fatia.
2. **Escopo parametrizável, começa com uma liga.** Config carrega allowlist de
   liga (nome canônico) + anos; CLI sobrescreve. Expansão até as ~6 regiões
   principais (LCK, LPL, LEC, LTA N., LTA S., + 6ª) é só ampliar o allowlist e
   re-rodar. Nada no código fixa "LCK".
3. **Tabela `external_identity`** (`source`, `external_id`, `entity_type`,
   `entity_id`, `UNIQUE(source, external_id)`) mapeia id externo → id nosso.
   Só `player`/`team`/`champion` usam (nomes mutam no OE ao longo do tempo).
   `regions`/`leagues`/`seasons`/`team_seasons` resolvem por chave natural que
   já existe. Escala pra E2 (PUUID Riot) e E3 (página Leaguepedia).
4. **`consistency_score` = inverso do coeficiente de variação do KDA por game.**
   `kdas` = `(k+a)/max(d,1)` por game; `cv = pstdev(kdas)/mean(kdas)`;
   `score = clamp(100*(1-cv), 0, 100)`; `N<2 → 50.0`. Determinística, sem
   parâmetro pra calibrar. Trocável por composto depois sem migration (só
   recomputa `player_seasons`).
5. **CSV drop manual** em `backend/data/oracles_elixir/*.csv` (gitignored). ETL lê
   arquivo local. Sem fetch HTTP — testes ficam offline. O usuário baixa o
   ano/liga que quer da página da OE.

## 3. Módulos & camadas

```
backend/src/performance/
  domain/
    etl.py                    # NOVO, puro (sem ORM, sem I/O):
                              #   GameRow, PlayerSeasonAgg, ChampPoolAgg dataclasses
                              #   aggregate(rows: list[GameRow]) -> AggregateResult
                              #   consistency_score(kdas: list[float]) -> float
  infrastructure/etl/
    __init__.py
    identity.py               # ExternalIdentityResolver(session):
                              #   resolve(source, ext_id, entity_type, create_fn) -> int
    oracles_elixir/
      __init__.py
      config.py               # OEConfig dataclass
      league_map.py           # LEAGUE_ALIASES: {raw -> canonical}; REGION_BY_LEAGUE: {canonical -> (code, name)}
      champion_class.py       # CHAMPION_CLASS: {name -> ChampionClass}; DEFAULT_CLASS; helper get_class(name)
      reader.py               # read(config) -> list[GameRow]; OESchemaError
      loader.py               # OracleElixirLoader(session, resolver): load(agg: AggregateResult) -> LoadReport
backend/src/shared_kernel/
  identity.py                 # NOVO model ExternalIdentity (tabela external_identity)
backend/alembic/versions/
  0005_external_identity.py   # NOVO
backend/scripts/etl_oracles_elixir/
  __init__.py
  __main__.py                 # CLI; monta OEConfig, roda read -> aggregate -> load, commita
backend/data/oracles_elixir/  # gitignored (.gitkeep committado)
backend/tests/fixtures/
  oe_sample.csv               # ~20 linhas, usado pelos testes de reader/loader
```

- **Regra do domínio mantida:** `domain/etl.py` opera sobre dataclasses e listas,
  zero SQLAlchemy, zero `pandas`. Toda a matemática de agregação é testável sem
  DB e sem arquivo.
- `reader.py` é o único que importa `pandas`. `loader.py` + `identity.py` são os
  únicos que importam `Session`.
- `loader.py` é o único módulo que conhece dois bounded contexts (roster +
  performance) ao mesmo tempo — mesmo pragmatismo já aceito em
  `scripts/seed/load.py`.
- `ExternalIdentity` mora em `shared_kernel/` (não em `performance/domain`) porque
  mapeia entidades de 3 contextos. `alembic/env.py` ganha
  `import src.shared_kernel.identity  # noqa: F401`.

## 4. Schema: `external_identity` + migration 0005

```python
# backend/src/shared_kernel/identity.py
from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Index, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from src.shared_kernel.database import Base
from src.shared_kernel.sql_types import data_source_enum
from src.shared_kernel.value_objects import DataSource


class ExternalIdentity(Base):
    __tablename__ = "external_identity"
    __table_args__ = (
        UniqueConstraint("source", "external_id", name="uq_external_identity_source_ext"),
        Index("idx_external_identity_entity", "entity_type", "entity_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    source: Mapped[DataSource] = mapped_column(data_source_enum)
    external_id: Mapped[str] = mapped_column(String(128))
    entity_type: Mapped[str] = mapped_column(String(32))   # "player" | "team" | "champion"
    entity_id: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
```

- **Sem FK em `entity_id`** — aponta pra `players.id` / `teams.id` / `champions.id`
  conforme `entity_type`. Invariante garantida pelo resolver, não pelo banco.
  Registrado como **TD-28**.
- `entity_type` como `String(32)`, não enum — E2/E3 podem somar tipos sem
  migration.
- Migration `0005_external_identity.py`: rev `0005`, `down_revision = '0004'`.
  1 `CREATE TABLE`. Reusa `data_source_enum` já materializado pela 0001 —
  declarar `postgresql.ENUM(..., name='data_source', create_type=False)` e **não**
  chamar `.create()` (o tipo já existe). Autogerada de `Base.metadata` e revisada
  à mão pra confirmar que não tenta re-criar o enum. `downgrade()` = `drop_table`.
- Bumps que a migration obriga:
  - `backend/tests/conftest.py::_db_baseline` — somar `external_identity` à lista
    do `TRUNCATE ... RESTART IDENTITY CASCADE`.
  - `backend/tests/test_migrations.py` — somar `"external_identity"` ao set
    `EXPECTED_TABLES` (o teste usa `<=`, é aditivo); `test_expected_enums_exist`
    inalterado (nenhum enum novo).
  - `README.md` — contagem de tabelas no bloco de schema (18 → 19).
  - `CLAUDE.md` — nota do contexto `shared_kernel` menciona `external_identity`.

## 5. Fonte: formato do CSV Oracle's Elixir

Um CSV por ano: `{year}_LoL_esports_match_data_from_OraclesElixir.csv`. Cada game
tem 12 linhas: 10 de jogador (`participantid` 1-10) + 2 de time (`participantid`
100/200, `position == "team"`). O ETL usa **só as linhas de jogador**.

Colunas consumidas (nomes do schema 2023+; `reader.py` valida presença):

| Coluna CSV | Uso |
|---|---|
| `gameid` | agrupar linhas do mesmo game (não persistido) |
| `datacompleteness` | filtro: só `== "complete"` |
| `league` | → liga canônica via `LEAGUE_ALIASES` → allowlist |
| `year` | season |
| `split` | season (`split_name`) |
| `date` | `seasons.start_date`/`end_date` (min/max) |
| `patch` | `seasons.patch_start`/`patch_end` (min/max), `patch_range` do champ pool |
| `position` | descarta `"team"`; `top/jng/mid/bot/sup` → `Role` |
| `playerid` | `oe:player:…` → `external_identity` |
| `playername` | `players.handle` |
| `teamid` | `oe:team:…` → `external_identity` |
| `teamname` | `teams.name`, base do `short_code` |
| `champion` | `champions.name`, `external_id` (nome), champ pool |
| `result` | `wins` do champ pool (0/1) |
| `kills`, `deaths`, `assists` | `kda`, `kill_participation`, `consistency_score` |
| `teamkills` | denominador de `kill_participation` |
| `gamelength` | segundos; denominador de `cs_per_min`, `vision_score_per_min` |
| `minionkills`, `monsterkills` | `cs_per_min` |
| `visionscore` | `vision_score_per_min` |
| `earnedgoldshare` | `gold_share` (média) |
| `damageshare` | `damage_share` (média) |

`position` do CSV: `top→TOP`, `jng→JUNGLE`, `mid→MID`, `bot→ADC`, `sup→SUPPORT`.

## 6. Pipeline — 4 estágios

### 6.1 `read(config) -> list[GameRow]`  (`reader.py`)

1. Pra cada ano em `config.years`, abre `config.data_dir / csv_pattern.format(year=...)`.
   Ausente → `FileNotFoundError` com o path completo, **antes** de tocar o banco.
2. Valida que todas as colunas da seção 5 existem → senão `OESchemaError` listando
   as faltantes.
3. Descarta linhas com `datacompleteness != config.min_data_completeness`.
4. Descarta linhas `position == "team"`.
5. Resolve `league` → canônico via `LEAGUE_ALIASES`; descarta linhas cuja liga
   canônica não está em `config.leagues`.
6. Converte cada linha num `GameRow` (dataclass, tipos já parseados: ints,
   floats, `date`, `Role`). Linha `complete` com numérico vazio/`NaN` num campo
   consumido → descarta a linha, incrementa contador `dropped_incomplete`.
7. Retorna `list[GameRow]`. Loga: linhas lidas, descartadas por completude,
   descartadas por liga, `GameRow` finais.

### 6.2 `aggregate(rows) -> AggregateResult`  (`domain/etl.py`, puro)

Agrupa por `(playerid, teamid, year, split)`. Cada grupo → 1 `PlayerSeasonAgg`:

```python
@dataclass(frozen=True)
class PlayerSeasonAgg:
    playerid: str            # oe:player:...
    playername: str
    teamid: str              # oe:team:...
    teamname: str
    league: str              # canônico
    year: int
    split: str
    role: Role               # position modal do grupo
    games_played: int
    kda: float
    cs_per_min: float
    gold_share: float
    damage_share: float
    kill_participation: float
    vision_score_per_min: float
    consistency_score: float
    champ_pool: list[ChampPoolAgg]   # (champion, games, wins, patch_min, patch_max)
```

Fórmulas (Σ = soma sobre os games do grupo):

| Campo | Fórmula |
|---|---|
| `games_played` | N (contagem de games) |
| `kda` | `(Σkills + Σassists) / max(Σdeaths, 1)` |
| `cs_per_min` | `Σ(minionkills + monsterkills) / (Σgamelength / 60)` |
| `gold_share` | `mean(earnedgoldshare)` |
| `damage_share` | `mean(damageshare)` |
| `kill_participation` | `Σ(kills + assists) / max(Σteamkills, 1)` |
| `vision_score_per_min` | `Σvisionscore / (Σgamelength / 60)` |
| `consistency_score` | `consistency_score([ (k+a)/max(d,1) for game ])` |
| `role` | `position` mais frequente no grupo (empate → ordem TOP<JGL<MID<ADC<SUP) |

```python
def consistency_score(kdas: list[float]) -> float:
    if len(kdas) < 2:
        return 50.0
    m = mean(kdas)
    if m == 0:
        return 0.0
    cv = pstdev(kdas) / m
    return max(0.0, min(100.0, 100.0 * (1.0 - cv)))
```

`champ_pool`: sub-grupo por `champion` → `games` = count, `wins` = `Σresult`,
`patch_min`/`patch_max` = min/max `patch` (string; comparação lexicográfica é
suficiente pro formato `NN.MM` normalizado — `reader.py` zero-pad o minor).

`AggregateResult` também expõe os **conjuntos de entidades-pai** que aparecem:
`leagues: set[str]`, `seasons: set[(league, year, split)]`,
`teams: set[(teamid, teamname, league)]`,
`players: set[(playerid, playername, league, role)]`,
`champions: set[str]`. O loader itera sobre esses conjuntos, não re-deriva do CSV.

### 6.3 `ExternalIdentityResolver`  (`identity.py`)

```python
class ExternalIdentityResolver:
    def __init__(self, session: Session) -> None: ...

    def resolve(
        self,
        source: DataSource,
        external_id: str,
        entity_type: str,
        create_fn: Callable[[], int],
    ) -> int:
        """SELECT em external_identity. Hit → retorna entity_id.
        Miss → chama create_fn() (que faz o INSERT sem id explícito e devolve
        o id via flush/RETURNING), grava o par, retorna o id."""
```

- Cache em memória por instância (`dict[(source, external_id), int]`) evita
  re-`SELECT` dentro da mesma execução.
- Uma instância por execução do ETL (uma Session).

### 6.4 `OracleElixirLoader.load(agg) -> LoadReport`  (`loader.py`)

Não commita. Ordem de FK:

1. **regions** — `REGION_BY_LEAGUE[canonical]` → `(code, name)`. Upsert por
   `regions.code` (`unique`). `SELECT` → `INSERT` se falta.
2. **leagues** — 1 por `agg.leagues`. Upsert por `uq_leagues (region_id, name)`.
3. **seasons** — 1 por `agg.seasons`. `split_name` = valor cru do CSV.
   `patch_start`/`patch_end`, `start_date`/`end_date` calculados dos `GameRow`
   daquele `(league, year, split)`. Upsert por `uq_seasons (league_id, year, split_name)`.
4. **teams** — `resolver.resolve(ORACLES_ELIXIR, teamid, "team", create_team)`.
   `create_team`: `INSERT` `{name: teamname, short_code: _slug(teamname, region_id),
   region_id, founded_year: None}`. `_slug`: iniciais das palavras do `teamname`
   em upper; se der `<2` chars, os 4 primeiros chars alfanuméricos do nome em
   upper; trunca em `[:16]`; colisão com `uq_teams (short_code, region_id)` →
   sufixo numérico (`FOO`, `FOO2`, `FOO3`).
5. **team_seasons** — 1 por `(team, season)` visto. `final_standing = None`.
   Upsert por `uq_team_seasons (team_id, season_id)`.
6. **players** — `resolver.resolve(ORACLES_ELIXIR, playerid, "player", create_player)`.
   `create_player`: `INSERT` `{handle: playername (+ sufixo em colisão com
   uq_players.handle), real_name: None, country: None,
   home_region_id: <region da league>, birth_year: None,
   primary_role: agg role, debut_year: None}`.
   Player já resolvido mas com `playername` diferente do CSV → `UPDATE handle`
   (+ sufixo se colidir). `primary_role` não é reescrito.
7. **champions** — `resolver.resolve(ORACLES_ELIXIR, champion_name, "champion", create_champion)`.
   `create_champion`: `INSERT` `{name, primary_class: get_class(name),
   release_year: None}`.
8. **player_seasons** — pra cada `PlayerSeasonAgg`: resolve player_id +
   team_season_id. `DELETE FROM player_seasons WHERE player_id=? AND team_season_id=?`
   e re-`INSERT` com as 7 métricas (arredondadas/clampadas pro range dos
   `Numeric`) + `source = ORACLES_ELIXIR`. (`DELETE`+`INSERT` em vez de diff:
   o `UNIQUE(player_id, team_season_id)` garante 0 ou 1 linha; re-inserir é
   trivial e idempotente.)
9. **player_champion_pool_pro** — após inserir o `player_season`, `DELETE` os
   pools daquele `player_season_id` e re-`INSERT` do `champ_pool`:
   `{champion_id, games, wins, patch_range: "min–max" ou None se min==max}`.

`LoadReport`: contagem de `INSERT` e `UPDATE` por tabela (pros deltas do CLI).

Arredondamento na escrita (evita estouro dos `Numeric`):
`kda` → `round(x, 2)` (`Numeric(5,2)`); `cs_per_min`, `vision_score_per_min` →
`round(x, 2)` (`Numeric(4,2)`); `gold_share`, `damage_share`, `kill_participation`
→ `round(min(x, 9.9999), 4)` (`Numeric(5,4)`); `consistency_score` → `round(x, 2)`.

## 7. Entrypoint — `python -m scripts.etl_oracles_elixir`

```
--league LCK           # repetível; default = OEConfig.leagues
--years 2023,2024,2025 # csv; default = OEConfig.years
--data-dir PATH        # default = OEConfig.data_dir
--dry-run              # flush + rollback em vez de commit
```

Fluxo: monta `OEConfig` → `read` → `aggregate` → `OracleElixirLoader(session,
ExternalIdentityResolver(session)).load(agg)` → `commit` (ou `rollback` no
dry-run) → imprime `LoadReport` como deltas + resumo de descartes do `read`.

Erro em qualquer estágio → `rollback` implícito (Session fecha sem commit),
exit != 0, mensagem clara. Nada persiste parcialmente.

## 8. Erros

| Situação | Comportamento |
|---|---|
| CSV do ano ausente | `FileNotFoundError` com path; aborta antes do DB |
| Coluna OE faltando | `OESchemaError` listando colunas ausentes; no `reader.py` |
| Liga no allowlist sem nenhuma linha | warning no log, segue (ano pode não ter aquela liga) |
| `champion` fora de `CHAMPION_CLASS` | usa `DEFAULT_CLASS`, acumula num set, loga 1× no fim |
| Linha `complete` com numérico vazio/NaN | descarta a linha, conta em `dropped_incomplete`; grupo com >5% descartado → warning |
| Falha no meio do load | 1 Session, 1 commit → rollback total, nada persiste |

## 9. Testes

| Alvo | Marker | Cobre |
|---|---|---|
| `domain/etl.py::aggregate` | — | 1 jogador × 3 games montados à mão → as 7 métricas + `consistency_score` conferidas na mão; role modal; champ pool multi-patch |
| `domain/etl.py::consistency_score` | — | N=1 → 50.0; N≥2 estável → alto; volátil → baixo; mean=0 → 0.0; clamp |
| `reader.py::read` | — | `oe_sample.csv` (~20 linhas: 2 games, linhas team+player, 1 `partial`, 1 liga fora do allowlist): confere filtros, alias de liga, parse de tipos, `OESchemaError` com CSV sem coluna |
| `identity.py::resolve` | `db` | 1ª chamada cria + grava par; 2ª acerta cache/SELECT, não duplica; `entity_id` correto |
| `loader.py::load` | `db` | carrega `oe_sample.csv` inteiro → conta as 9 tabelas; **re-roda o mesmo load → 0 linha nova** (idempotência); muda 1 métrica no CSV → `UPDATE` reflete, 0 linha nova em players/teams/champions |
| `scripts/etl_oracles_elixir` | `db` | `main(["--league","LCK","--years","2024","--data-dir", tmp])` → exit 0, `LoadReport` com counts esperados; `--dry-run` → 0 linha persistida |
| `test_migrations.py` | `db` | 19 tabelas; `external_identity` presente; 7 enums (inalterado) |

Meta: +~25 testes. Suíte total ~198.

## 10. Global Constraints (pro plano)

- Python 3.12, SQLAlchemy 2.0 declarativo (`Mapped[...]`, `mapped_column`,
  `from __future__ import annotations`).
- `domain/etl.py` **não importa** `sqlalchemy` nem `pandas`. `pandas` só em
  `reader.py`.
- Models são a fonte de verdade do schema; migration `0005` autogerada e revisada
  à mão; `alembic check` limpo depois.
- `data_source_enum` reusado, nunca re-criado (`create_type=False`, sem `.create()`).
- `external_identity` só pra `player`/`team`/`champion`. Demais entidades: chave
  natural.
- ETL nunca commita dentro de `loader.py`/`identity.py` — só o entrypoint.
- Sem HTTP em lugar nenhum de E1.
- Testes que precisam de Postgres marcados `@pytest.mark.db`.
- Não quebrar `scripts/seed` — ele coexiste (dados sintéticos pros testes
  rápidos; `source` distingue). `_db_baseline` continua truncando tudo.
- Cada `player_seasons` escrito com `source = DataSource.ORACLES_ELIXIR`.

## 11. Débito técnico registrado por E1

`docs/TECH_DEBT.md` ganha:

- **TD-24** — `players.home_region_id` = região de competição; `country`/
  `birth_year`/`debut_year` = NULL. Import detection e bônus mesma-nacionalidade/
  mesma-região do `ChemistryCalculator` degradados. Destrava: E3 (Leaguepedia).
  Supersede parcial de TD-2.
- **TD-25** — `team_seasons.final_standing` = NULL pra dados OE. Fix: derivar de
  playoff results OE ou W-L de regular season.
- **TD-26** — `champions.primary_class` = `DEFAULT_CLASS` fora do mapa curado.
  Ninguém lê `primary_class` hoje. Fix: completar `CHAMPION_CLASS` ou Data Dragon.
- **TD-27** — `teams.short_code` = slug do `teamname` + sufixo em colisão (OE não
  tem acrônimo). Fix: mapa curado de acrônimos.
- **TD-28** — `external_identity.entity_id` sem FK (polimórfico entre 3 tabelas).
  Órfão possível se a entidade-alvo for deletada. Fix: trigger de validação ou
  tabela de mapeamento por tipo.
- **TD-29** — recompute do `GLOBAL_BASELINE` real destravou (há dado OE), mas
  exige ≥3 regiões pra não enviesar. Fora de escopo E1. Entregável futuro:
  `scripts/recompute_baseline` (mean/std de cada métrica sobre `player_seasons`
  com `source != MANUAL`) → tabela `metric_baseline` lida pelo `OverallCalculator`
  com o dict atual como fallback.

## 12. Passos manuais do usuário (fora do código)

1. Baixar da [Oracle's Elixir](https://oracleselixir.com/tools/downloads) o CSV do
   ano desejado, salvar em `backend/data/oracles_elixir/{year}_LoL_esports_match_data_from_OraclesElixir.csv`.
2. `cd backend && alembic upgrade head` (aplica 0005).
3. `python -m scripts.etl_oracles_elixir --league LCK --years 2024,2025`.
4. `python -m scripts.recompute_ratings` (recacheia os overalls sobre o dado real).
5. Atribuição obrigatória a OraclesElixir.com — já no README.
