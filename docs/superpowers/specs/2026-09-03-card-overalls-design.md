# Sub-projeto M1 — Overall por carta (`player_season_overall`)

**Status:** design aprovado, pronto pro plano.
**Data:** 2026-09-03.
**Épico:** Modo Manager (M1 → M2 run+draft → M3 liga da run → M4 frontend). M1 é a
fundação: dá a cada `player_season` um overall congelado, que é o número da
carta no draft e a base da força de time no Manager.

## 1. Objetivo

Hoje o `RatingService.compute` (contexto `rating`) roda
`OverallCalculator.compute(role, starter_metrics, cohort_metrics)` **por titular
de um `team_season`** e cacheia o agregado em `team_season_overall`. M1 roda a
mesma fórmula **por `player_season`** e persiste o resultado numa tabela nova
`player_season_overall` (cache derivado, nunca fonte de verdade).

Entregável: `python -m scripts.recompute_card_overalls` popula
`player_season_overall` pra todo `player_season` do banco; `GET
/rating/cards/{player_season_id}` lê um; a força de time do Manager (M3) será a
média ponderada por role de 5 desses números.

**Fora de escopo M1:** o conceito de "run", o draft, o time do jogador, a liga
da run — tudo M2/M3. M1 não adiciona nenhuma tabela de Manager, só a de cache.

## 2. Decisões de design (travadas no brainstorm do épico)

1. **Overall congelado por `player_season`, cohort original.** Cada carta guarda
   o overall que o jogador teria na season real dela (Faker-2024 = o MID overall
   real dele em LCK 2024), calculado contra o cohort `(role, season, região)`
   real. Não há recomputo contra cohort global nem cohort-da-run.
2. **Mesma régua pra jogador e adversários.** A força de time no Manager (M3) é
   sempre a média ponderada dos 5 overalls congelados — vale pro time montado no
   draft e pros `team_seasons` pré-montados. `RatingService` (agregação por
   `team_season` com `select_starters`) fica intocado; o Manager não o usa.
3. **`get` é read-only.** `CardRatingService.get(player_season_id)` só lê a
   tabela de cache; não faz read-through nem write-back. Recomputar é sempre o
   CLI explícito. Isso contorna TD-3 (buracos de staleness) e TD-4 (commit
   implícito de cache) na tabela nova — ela não tenta ser esperta.
4. **`recompute` memoiza cohorts.** Um `recompute` agrupa os alvos por
   `(role, season_id, region_id)` e chama `list_for_cohort` uma vez por grupo
   distinto (endereça TD-7 no caminho da carta).

## 3. Débitos resolvidos por M1

| TD | O que M1 faz |
|---|---|
| **TD-1** (semântica de "região" divergente) | `SqlAlchemyTeamSeasonDirectory.resolve` passa a derivar `region_id` de `Team.region_id` (join `TeamSeason → Team`), a **mesma coluna** que `SqlAlchemyPlayerSeasonRepository.list_for_cohort` já usa. Hoje é no-op em todo dado existente (seed e OE setam `Team.region_id == League.region_id`); passa a estar correto quando E3 trouxer região de origem real / rosters de import. O novo `SqlAlchemyCardDirectory` usa `Team.region_id` desde o início. Move TD-1 pra "Resolvidos". |
| **TD-7** (cohort recomputado por entidade) | parcial — `CardRatingService.recompute` memoiza `list_for_cohort` por `(role, season_id, region_id)`. O caminho de `simulation` (`team_strength_source`) não muda; TD-7 fica aberto mas com nota. |
| **TD-19** (~6k warnings de `pytest_asyncio`) | `pyproject.toml [tool.pytest.ini_options]` ganha `filterwarnings = ["ignore::DeprecationWarning:pytest_asyncio.*"]`. Move TD-19 pra "Resolvidos". |
| **TD-14** (testes estruturais incompletos) | o teste do model novo trava PK, FK, e todas as colunas — dá o exemplo pro resto. Não fecha TD-14 (models antigos seguem parcialmente cobertos), só nota. |

Débitos **flagados pro épico, não M1**: TD-13 (`naming_convention` `column_0_N_name`
— fazer em M2 se aparecer unique composto), TD-9 (`ruff` — passo isolado antes
de M2), TD-17 (upper bounds + venv). TD-29 (`GLOBAL_BASELINE` placeholder) segue
bloqueado em "E1 expandido"; os overalls de carta vão deslocar quando a baseline
real entrar — é um `recompute`, documentado.

## 4. Schema: `player_season_overall` + migration 0006

```python
# backend/src/rating/domain/entities.py  (adicionar ao arquivo existente)
class PlayerSeasonOverall(Base):
    """Cache do overall de uma carta (player_season). Derivado, nunca fonte de
    verdade: sempre recomputável de player_seasons via CardRatingService."""

    __tablename__ = "player_season_overall"

    player_season_id: Mapped[int] = mapped_column(
        ForeignKey("player_seasons.id"), primary_key=True
    )
    overall: Mapped[float] = mapped_column(Numeric(4, 1, asdecimal=False))
    cohort_size: Mapped[int] = mapped_column(Integer)
    source_watermark: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    computed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
```

- `overall` `Numeric(4,1)` — o valor 0-100 com 1 casa, como `Overall.value` (`round(x, 1)`). Range `[0.0, 999.9]` cobre com folga.
- `cohort_size` — nº de `player_seasons` no cohort no momento do compute. Útil pra display ("avaliado vs 47 jogadores") e debug de shrinkage.
- `source_watermark` — `MAX(player_seasons.created_at)` da season, gravado pra detecção de staleness futura. **`get` não age sobre ele** (read-only); só o `recompute` sobrescreve.
- Migration `0006_player_season_overall.py`: rev `0006`, `down_revision = '0005'`. 1 `CREATE TABLE`, sem enum novo. Autogerada de `Base.metadata` e revisada à mão; `alembic check` limpo depois. `downgrade()` = `drop_table`.
- Bumps obrigatórios:
  - `backend/tests/conftest.py::_ALL_TABLES` — somar `"player_season_overall"` (comentário "19 tabelas" → "20 tabelas").
  - `backend/tests/test_migrations.py::EXPECTED_TABLES` — somar `"player_season_overall"`.
  - `README.md` — contagem de schema 19 → 20.
  - `CLAUDE.md` — bloco de comandos + nota do contexto `rating`.

## 5. TD-1 fix — `SqlAlchemyTeamSeasonDirectory.resolve`

**Antes:**
```python
select(TeamSeason.season_id, League.region_id)
    .join(Season, Season.id == TeamSeason.season_id)
    .join(League, League.id == Season.league_id)
    .where(TeamSeason.id == team_season_id)
```

**Depois:**
```python
select(TeamSeason.season_id, Team.region_id)
    .join(Team, Team.id == TeamSeason.team_id)
    .where(TeamSeason.id == team_season_id)
```

- `Season` e `League` deixam de ser usados em `team_season_directory.py` — remover os imports.
- `RatingService.compute`/`get`/`recompute` não mudam de assinatura; a `region_id` dentro do `TeamSeasonRef` passa a vir de `Team`. Em dado sintético e OE, `Team.region_id == League.region_id`, então os testes de rating existentes seguem verdes sem mudança.
- Novo teste em `backend/tests/rating/` (ou onde os testes de directory vivem): monta um `TeamSeason` cujo `Team.region_id` difere da `League.region_id` da season, e assere `resolve().region_id == Team.region_id`. Trava a consistência com `list_for_cohort`.
- `EmptyCohort` (levantada por `RatingService.compute` quando `list_for_cohort` volta `[]`) continua existindo — a semântica unificada torna o cohort-vazio-espúrio impossível, mas cohort genuinamente vazio (um role sem nenhum jogador na região inteira) ainda pode acontecer.

## 6. `CardDirectory` — porta + adapter

```python
# backend/src/rating/application/ports.py  (adicionar)
@dataclass(frozen=True)
class CardRef:
    role: Role
    season_id: int
    region_id: int


@runtime_checkable
class CardDirectory(Protocol):
    def resolve(self, player_season_id: int) -> CardRef | None: ...
    def card_refs(self, season_id: int | None) -> list[tuple[int, CardRef]]: ...
    def source_watermark(self, season_id: int) -> datetime | None: ...
```

```python
# backend/src/rating/infrastructure/sqlalchemy/card_directory.py  (novo)
class SqlAlchemyCardDirectory:
    def __init__(self, session: Session) -> None: ...

    def resolve(self, player_season_id: int) -> CardRef | None:
        # select PlayerSeasonProfile.role, TeamSeason.season_id, Team.region_id
        #   join TeamSeason on TeamSeason.id == PlayerSeasonProfile.team_season_id
        #   join Team on Team.id == TeamSeason.team_id
        #   where PlayerSeasonProfile.id == player_season_id
        ...

    def card_refs(self, season_id: int | None) -> list[tuple[int, CardRef]]:
        # mesmo join, sem where de id; where TeamSeason.season_id == season_id se dado.
        # order by PlayerSeasonProfile.id
        ...

    def source_watermark(self, season_id: int) -> datetime | None:
        # idêntico a SqlAlchemyTeamSeasonDirectory.source_watermark
        # (MAX(player_seasons.created_at) join TeamSeason where season_id == ?)
        ...
```

## 7. `CardRatingService` — application

```python
# backend/src/rating/application/card_rating_service.py  (novo)

class CardNotRated(Exception):
    """player_season existe mas não tem linha em player_season_overall
    (recompute nunca rodou pra ele)."""

class PlayerSeasonNotFound(Exception): ...


@dataclass(frozen=True)
class RatedCard:
    player_season_id: int
    overall: float          # 0-100, 1 casa
    cohort_size: int
    role: Role
    computed_at: datetime


@dataclass
class CardRecomputeReport:
    recomputed: int = 0
    skipped: list[tuple[int, str]] = field(default_factory=list)   # (player_season_id, reason)
    cohorts_queried: int = 0     # nº de list_for_cohort distintos (prova a memoização)


class CardRatingService:
    def __init__(
        self,
        player_seasons: PlayerSeasonRepository,   # já existe (list_for_cohort, list_for_team_season)
        directory: CardDirectory,
        cache: CardOverallCacheRepo,              # nova porta (get/upsert), impl SQLAlchemy
    ) -> None: ...

    def recompute(self, season_id: int | None) -> CardRecomputeReport:
        # 1. refs = directory.card_refs(season_id)
        # 2. agrupa refs por (role, season_id, region_id)
        # 3. pra cada grupo distinto: cohort = player_seasons.list_for_cohort(role, season_id, region_id)  [1x]
        #      cohort_metrics = {m: [c.as_metrics_dict()[m] for c in cohort] for m in METRICS}
        #      watermark = directory.source_watermark(season_id)
        #      pra cada (ps_id, ref) do grupo:
        #          ps = <o PlayerSeasonProfile correspondente — vem do próprio cohort se estiver lá,
        #               senão skip com motivo "não está no próprio cohort" (não deveria acontecer)>
        #          overall = OverallCalculator().compute(role, ps.as_metrics_dict(), cohort_metrics).value
        #          cache.upsert(ps_id, overall, len(cohort), watermark, now())
        #          report.recomputed += 1
        #      report.cohorts_queried += 1
        # cohort vazio -> skip todos os membros com motivo "cohort vazio"
        ...

    def get(self, player_season_id: int) -> RatedCard:
        # ref = directory.resolve(player_season_id); None -> PlayerSeasonNotFound
        # row = cache.get(player_season_id); None -> CardNotRated
        # return RatedCard(player_season_id, float(row.overall), row.cohort_size, ref.role, row.computed_at)
        ...
```

`CardOverallCacheRepo` (porta + impl): `get(player_season_id) -> PlayerSeasonOverall | None`, `upsert(player_season_id, overall, cohort_size, source_watermark, computed_at)` via `pg_insert(...).on_conflict_do_update(index_elements=["player_season_id"], ...)` — copia o padrão de `SqlAlchemyOverallCacheRepo`.

**Nota de memoização:** o `player_season` avaliado é membro do próprio cohort
(`list_for_cohort` inclui ele — mesma role/season/região). Então o `recompute`
pega o `PlayerSeasonProfile` de dentro do cohort já carregado, sem query extra
por carta. `cohorts_queried` no report prova que o nº de queries é o nº de
cohorts distintos, não o nº de cartas.

## 8. CLI — `python -m scripts.recompute_card_overalls`

```
--season-id N     # opcional; sem ele, recomputa todas as cartas do banco
```

Espelha `scripts/recompute_ratings`: monta `CardRatingService` sobre
`SessionLocal()`, roda `recompute(season_id)`, `commit`, imprime
`recomputed: N`, `cohorts_queried: K`, e os skips.

`backend/scripts/recompute_card_overalls/__init__.py` + `__main__.py` com
`run(session, season_id) -> CardRecomputeReport` e `main(argv=None)` (o teste
importa `run`, como `test_recompute_ratings.py` faz).

## 9. Endpoint — `GET /rating/cards/{player_season_id}`

No router `interfaces/api/routers/rating.py` existente:

```python
class CardOverallOut(BaseModel):
    player_season_id: int
    overall: float
    cohort_size: int
    role: str
    computed_at: datetime

@router.get("/cards/{player_season_id}", response_model=CardOverallOut)
def get_card_overall(player_season_id: int, session: Session = Depends(get_session)):
    service = CardRatingService(
        SqlAlchemyPlayerSeasonRepository(session),
        SqlAlchemyCardDirectory(session),
        SqlAlchemyCardOverallCacheRepo(session),
    )
    try:
        card = service.get(player_season_id)
    except PlayerSeasonNotFound:
        raise HTTPException(404, "player_season não existe") from None
    except CardNotRated:
        raise HTTPException(409, "carta ainda não avaliada — rode recompute_card_overalls") from None
    return CardOverallOut(...)
```

- `from None` no `raise HTTPException` (não repete o TD-10 nos endpoints novos).
- Smoke `@pytest.mark.db`: recomputa uma season, `GET` de uma carta → 200 + shape; carta inexistente → 404; carta não-avaliada → 409.

## 10. Testes

| Alvo | Marker | Cobre |
|---|---|---|
| `PlayerSeasonOverall` model | `db` | tabela registrada, PK `player_season_id`, FK pra `player_seasons`, 4 colunas + tipos |
| `SqlAlchemyTeamSeasonDirectory.resolve` (TD-1) | `db` | `Team.region_id ≠ League.region_id` → `resolve().region_id == Team.region_id`; caso normal (iguais) inalterado |
| `SqlAlchemyCardDirectory` | `db` | `resolve` retorna `(role, season_id, region_id)` corretos; `card_refs(None)` lista todos; `card_refs(season)` filtra; `source_watermark` = MAX created_at |
| `CardRatingService.recompute` | `db` | recomputa N cartas de uma season sintética; `cohorts_queried` == nº de `(role, season, região)` distintos (não N); um `player_season` conhecido tem `overall` plausível (0-100) e igual ao que `OverallCalculator.compute` daria com o mesmo cohort; cohort vazio → skip |
| `CardRatingService.get` | `db` | carta avaliada → `RatedCard`; `player_season` inexistente → `PlayerSeasonNotFound`; existente não-avaliada → `CardNotRated` |
| `scripts.recompute_card_overalls` | `db` | `run(session, season_id)` popula a tabela; counts batem |
| `GET /rating/cards/{id}` | `db` | 200 + shape; 404; 409 |
| `test_migrations` | `db` | `player_season_overall` no set |
| pyproject `filterwarnings` (TD-19) | — | rodar `pytest -q` e confirmar que os ~6k `DeprecationWarning` de `pytest_asyncio` sumiram do summary |

Meta: +~14 testes.

## 11. Global Constraints (pro plano)

- Python 3.12, SQLAlchemy 2.0 declarativo (`Mapped[...]`, `mapped_column`, `from __future__ import annotations`).
- `rating/domain/` não importa FastAPI nem SQLAlchemy; `OverallCalculator` (matemática validada) **não muda** — M1 só o chama com input diferente.
- Models são a fonte de verdade; migration `0006` autogerada e revisada; `alembic check` limpo depois.
- `player_season_overall` é cache derivado, nunca fonte de verdade (mesma regra de `team_season_overall`).
- `CardRatingService.get` é read-only — nunca faz upsert/commit.
- `CardRatingService.recompute` chama `list_for_cohort` **uma vez por `(role, season_id, region_id)` distinto**, não uma vez por carta.
- Repositórios são `Protocol` em `application/ports.py`, impl em `infrastructure/sqlalchemy/`.
- Endpoints novos: `raise HTTPException(...) from None`.
- Não quebrar `scripts/seed`, `scripts/recompute_ratings`, nem os testes de `rating` existentes.
- Testes que precisam de Postgres: `@pytest.mark.db`.

## 12. Débito técnico registrado / movido por M1

`docs/TECH_DEBT.md`:
- **TD-1** → mover pra "Resolvidos" (com o commit da mudança em `team_season_directory.resolve`).
- **TD-19** → mover pra "Resolvidos" (`filterwarnings` no pyproject).
- **TD-7** → editar a nota: "parcialmente endereçado em M1 (`CardRatingService.recompute` memoiza cohort); o caminho de `simulation` segue como descrito."
- Nenhum TD novo esperado de M1 (escopo pequeno, sem HTTP, sem fonte externa).

## 13. Passos manuais do usuário

1. `cd backend && alembic upgrade head` (aplica 0006).
2. `python -m scripts.recompute_card_overalls` (depois de `scripts.seed` e/ou o ETL).
3. Re-rodar sempre que `player_seasons` mudar (novo seed, novo ingest OE).
