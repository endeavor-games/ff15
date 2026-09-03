# Sub-projeto B — Orquestração de partida

**Data:** 2026-09-03
**Status:** aprovado para planejamento
**Contexto maior:** quarto sub-projeto do FF15 (A + C merged). Fecha a
Fase-1-MVP do roadmap: `dataset persistido → overall → simulação → resultado`.
Depende de A (persistência) e C (pipeline de rating). Não depende do ETL.

## Objetivo

Ligar a matemática de simulação já validada (`PhaseScorer`, `CarryOverEngine`,
`ChemistryCalculator` — `simulation/domain/services.py`) a uma orquestração de
partida completa: dado dois `team_season`, buscar os overalls por role (via C) e
os dados de entrosamento, rodar as 3 fases, decidir o vencedor de cada game,
encadear uma série BoN, gerar um narrative log, e persistir a partida em
`matches`/`games`.

Entrega o endpoint `POST /simulation/matches` (peça de portfólio: narrative
log) e o `MatchSimulator` que a liga completa (D) vai chamar programaticamente.

**Não-objetivos:** jitter de overall por game / eventos estocásticos de
`consistency_score` (fatores v2); draft/pick-ban; calibração de `k`/`decay`/
`gain` do `CarryOverEngine`; liga/tabela/playoffs (sub-projeto D); Time Machine
UI (F). Cross-era é *suportado* na persistência mas não tem UI aqui.

## Decisões de design (tomadas no brainstorm)

1. **Vencedor de um game = Bernoulli no `win_probability_a` da fase TEAMFIGHT.**
   Essa fase já carrega o carry-over de laning+objetivos (`state` acumulado), então
   é a probabilidade do time A vencer o game. `rng.random() < p_teamfight`.
2. **Persiste em `matches` + `games`** (`is_simulated=true`). Narrative log em
   `matches.narrative_log JSONB`. Migration `0003`.
3. **Cross-season suportado.** `matches.season_id` vira nullable — partida entre
   team_seasons de seasons diferentes grava `season_id=NULL`; mesma season grava
   o id. A simulação em si sempre funciona (cada time usa o cohort da própria
   season via C).
4. **`splits_together` = query real** — nº de seasons **consecutivas** ≤ a season
   atual em que o (player, team) aparece em `player_seasons`, cap 3.
5. **Narrative log = uma linha por game + resumo da série.** Template-based,
   determinístico (o `~{min}` é função do `effective_diff`, não sorteado).
6. **`simulation` consome C por um port** (`TeamStrengthSource`) + adapter sobre
   `RatingService.get` (usa o cache read-through do C). `simulation` não importa
   `rating.application` diretamente na camada de domínio/aplicação.
7. **Chemistry entra escalando os overalls** — `adj = {role: v * (1 + modifier)}`
   antes de `simulate_phases`. O `CarryOverEngine` fica **intocado**.
8. **Mesmas probabilidades de fase em todo game da série** — a variância game-a-game
   é só o draw de Bernoulli. Jitter por game = fatores v2.

## Arquitetura

`simulation` ganha `application/` e `infrastructure/sqlalchemy/`, e
`domain/narrative.py`. `domain/services.py` (`PhaseScorer`, `CarryOverEngine`,
`ChemistryCalculator`) e os 6 testes de `tests/simulation/` **não mudam**.
`competition/domain/entities.py::Match` ganha 1 coluna e afrouxa 1.

```
backend/
├── alembic/versions/0003_matches_simulacao.py     # season_id nullable + narrative_log JSONB
├── src/
│   ├── simulation/
│   │   ├── domain/
│   │   │   ├── entities.py                # reshape SimulatedMatch; + GameResult
│   │   │   ├── services.py                # INTOCADO
│   │   │   └── narrative.py               # NOVO: describe_game, summarize_series, build_narrative_log (puro)
│   │   ├── application/
│   │   │   ├── ports.py                   # TeamStrengthSource, ChemistryRosterSource, SimulatedMatchWriter
│   │   │   └── match_simulator.py         # MatchSimulator
│   │   └── infrastructure/sqlalchemy/
│   │       ├── team_strength_source.py    # SqlAlchemyTeamStrengthSource (adapter sobre RatingService)
│   │       ├── chemistry_roster_source.py # SqlAlchemyChemistryRosterSource (starters + splits_together)
│   │       └── simulated_match_writer.py  # SqlAlchemySimulatedMatchWriter (matches + games)
│   └── competition/domain/entities.py     # Match: season_id -> nullable; + narrative_log
└── interfaces/api/
    ├── main.py                            # + include_router(simulation.router)
    └── routers/simulation.py              # POST /simulation/matches
```

Sem CLI (D chama `MatchSimulator` direto; o `POST` é a interface pública).

### Migration `0003`

Autogerada de `Base.metadata` + revisão manual (processo de `0001`/`0002`):

- `op.alter_column("matches", "season_id", existing_type=sa.Integer(), nullable=True)`
- `op.add_column("matches", sa.Column("narrative_log", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")))`
- `downgrade()`: `op.drop_column("matches", "narrative_log")` +
  `op.alter_column("matches", "season_id", nullable=False)`. **Caveat:** o
  downgrade de `season_id` falha se existir linha com `season_id IS NULL` — é o
  comportamento esperado de um downgrade destrutivo, anotar no docstring da
  migration.

Revisão manual confere: `narrative_log` é `JSONB` (não `JSON`), `server_default`
`'[]'::jsonb`, `nullable=False`; `season_id` fica `nullable=True` e as FKs de
`matches` (as 3 pra `team_seasons`, o CHECK `teams_differ`) não são tocadas.

### `competition/domain/entities.py::Match` (mudança)

```python
season_id: Mapped[int | None] = mapped_column(ForeignKey("seasons.id"), nullable=True)
narrative_log: Mapped[list] = mapped_column(JSONB, server_default=text("'[]'::jsonb"))
```
`JSONB` de `sqlalchemy.dialects.postgresql`. Resto do `Match` (as 3 FKs
team_seasons, `match_date`, `format`, `winner_team_season_id`, `is_simulated`,
`created_at`, o `CheckConstraint teams_differ`) intocado. `Mapped[list]` +
`server_default` → o model é a fonte; `alembic check` limpo depois.

### `simulation/domain/entities.py` (reshape)

`SimulatedMatch` hoje é single-game e **nenhum código ou teste o usa** — reshape
livre. `PhaseResult` (frozen dc) **intocado**.

```python
@dataclass
class GameResult:
    game_number: int
    blue_side_is_a: bool          # lado alterna: game ímpar -> A azul
    winner_is_a: bool
    phase_results: list[PhaseResult]   # os 3, para o narrative

@dataclass
class SimulatedMatch:
    team_season_a_id: int
    team_season_b_id: int
    match_format: MatchFormat
    seed: int
    chemistry_modifier_a: float
    chemistry_modifier_b: float
    games: list[GameResult]
    winner_is_a: bool
    narrative_log: list[str]

    @property
    def wins_a(self) -> int: return sum(g.winner_is_a for g in self.games)

    @property
    def wins_b(self) -> int: return sum(not g.winner_is_a for g in self.games)
```

`MatchFormat` já existe em `shared_kernel/value_objects.py` (BO1/BO3/BO5).

## Domínio novo (puro) — `simulation/domain/narrative.py`

Funções puras, determinísticas, sem I/O nem RNG.

```python
def describe_game(game: GameResult, label_a: str, label_b: str) -> str:
    """1-2 frases derivadas dos 3 PhaseResult do game."""

def summarize_series(wins_a: int, wins_b: int, label_a: str, label_b: str) -> str:
    """'Série: {vencedor} {maior}-{menor} {perdedor}.'"""

def build_narrative_log(games: list[GameResult], wins_a: int, wins_b: int,
                        label_a: str, label_b: str) -> list[str]:
    return [describe_game(g, label_a, label_b) for g in games] + [
        summarize_series(wins_a, wins_b, label_a, label_b)
    ]
```

`describe_game` — normaliza tudo pra perspectiva do **vencedor do game** (`w` =
`label_a` se `game.winner_is_a` senão `label_b`; `l` = o outro). Para cada fase,
`led_w` = o vencedor do game liderou a fase (`win_probability_a > 0.5`
XOR `not winner_is_a`). Padrões (tabela, primeira match vence):

| Padrão (laning, obj, teamfight do vencedor) | Template |
|---|---|
| liderou as 3 | `"Game {n}: {w} controlou do início ao fim (teamfight {p}%)."` |
| liderou laning+obj, teamfight apertado (0.45–0.55) | `"Game {n}: {w} construiu a vantagem cedo e segurou no fio ({p}%)."` |
| perdeu laning, liderou obj+teamfight | `"Game {n}: {l} venceu as rotas, mas {w} respondeu nos objetivos e fechou aos ~{min}min."` |
| perdeu laning+obj, virou no teamfight | `"Game {n}: {l} dominou o early, {w} virou no teamfight decisivo aos ~{min}min ({p}%)."` |
| teamfight 0.45–0.55 (qualquer early) | `"Game {n}: jogo equilibrado, {w} decidiu no detalhe ({p}%)."` |
| fallback | `"Game {n}: {w} venceu ({p}%)."` |

- `p` = `round(win_prob_do_vencedor_no_teamfight * 100)`
- `min` = `_minute_mark(teamfight_phase_result)` — determinístico:
  `round(38 - 13 * min(abs(2 * win_prob_a - 1), 1.0))` → jogo mais decidido
  (prob longe de 0.5) fecha mais cedo (~25min), jogo apertado ~38min.

`summarize_series`: `hi, lo = sorted([wins_a, wins_b], reverse=True)`; vencedor =
quem tem `hi`. `"Série: {w} {hi}-{lo} {l}."`

## Application layer

### `simulation/application/ports.py`

`Protocol`, `@runtime_checkable`, **zero import de SQLAlchemy** (só `typing`,
`Role` do shared_kernel, `SimulatedMatch` do domínio):

```python
class TeamStrengthSource(Protocol):
    def role_overalls(self, team_season_id: int) -> dict[Role, float]: ...
    def label(self, team_season_id: int) -> str: ...
    def season_id(self, team_season_id: int) -> int | None: ...

class ChemistryRosterSource(Protocol):
    def roster(self, team_season_id: int) -> list[dict]: ...
    # 5 dicts: {"team_id": int, "splits_together": int, "country": str | None, "home_region_id": int | None}

class SimulatedMatchWriter(Protocol):
    def persist(self, sim: SimulatedMatch) -> int: ...   # -> match_id; não commita
```

`role_overalls` / `label` / `season_id` levantam as exceções do `RatingService`
(`TeamSeasonNotFound`, `IncompleteRoster`, `EmptyCohort`) quando o adapter as
recebe — propagadas cruas; o router mapeia.

### `simulation/application/match_simulator.py`

```python
_WINS_NEEDED = {MatchFormat.BO1: 1, MatchFormat.BO3: 2, MatchFormat.BO5: 3}

class MatchSimulator:
    def __init__(self, strength: TeamStrengthSource, chemistry_roster: ChemistryRosterSource) -> None: ...

    def simulate(self, ts_a_id: int, ts_b_id: int,
                 fmt: MatchFormat, seed: int | None) -> SimulatedMatch:
```

1. `seed = seed if seed is not None else int.from_bytes(os.urandom(4), "big")`;
   `rng = np.random.default_rng(seed)`
2. `ov_a = self._strength.role_overalls(ts_a_id)`; `ov_b = self._strength.role_overalls(ts_b_id)`
3. `chem_a = ChemistryCalculator().team_modifier(self._chemistry_roster.roster(ts_a_id))`; idem `chem_b`
4. `adj_a = {r: v * (1 + chem_a) for r, v in ov_a.items()}`; idem `adj_b`
5. `wins_needed = _WINS_NEEDED[fmt]`; `games = []`; `wins_a = wins_b = 0`; `n = 0`
   - `while wins_a < wins_needed and wins_b < wins_needed:`
     - `n += 1`
     - `phase_results = CarryOverEngine().simulate_phases(adj_a, adj_b)` (lista de 3 `PhaseResult`)
     - `winner_is_a = bool(rng.random() < phase_results[-1].win_probability_a)`
     - `games.append(GameResult(n, blue_side_is_a=(n % 2 == 1), winner_is_a=winner_is_a, phase_results=list(phase_results)))`
     - `wins_a += winner_is_a; wins_b += not winner_is_a`
6. `winner_is_a = wins_a > wins_b`
7. `label_a = self._strength.label(ts_a_id)`; `label_b = self._strength.label(ts_b_id)`
   `narrative_log = build_narrative_log(games, wins_a, wins_b, label_a, label_b)`
8. `return SimulatedMatch(ts_a_id, ts_b_id, fmt, seed, chem_a, chem_b, games, winner_is_a, narrative_log)`

`MatchSimulator` **não** persiste nem commita. `os` + `numpy` importados aqui.
`simulate_phases` recebe as tuplas `(LANING, OBJECTIVES, TEAMFIGHT)` default —
não passar `phases`. Determinismo: mesmo `seed` + mesmos overalls/rosters →
mesmo `SimulatedMatch` (o `os.urandom` só é chamado quando `seed is None`).

## Infra

### `simulation/infrastructure/sqlalchemy/team_strength_source.py`

`SqlAlchemyTeamStrengthSource(session: Session)`:

- `role_overalls(id)`:
  ```python
  from src.rating.application.rating_service import RatingService
  from src.rating.infrastructure.sqlalchemy.overall_cache_repo import SqlAlchemyOverallCacheRepo
  from src.rating.infrastructure.sqlalchemy.team_season_directory import SqlAlchemyTeamSeasonDirectory
  from src.performance.infrastructure.sqlalchemy.player_season_repository import SqlAlchemyPlayerSeasonRepository

  service = RatingService(
      SqlAlchemyPlayerSeasonRepository(self._session),
      SqlAlchemyTeamSeasonDirectory(self._session),
      SqlAlchemyOverallCacheRepo(self._session),
  )
  rated = service.get(id)   # read-through; propaga TeamSeasonNotFound / IncompleteRoster / EmptyCohort
  return {role: overall.value for role, overall in rated.overall.role_overalls.items()}
  ```
  (o adapter é `infrastructure`, então importar `rating.application`/`infrastructure` aqui é ok — a regra "sem SQLAlchemy" vale para `application/ports.py`, não para adapters.)
- `label(id)`: `select(Team.short_code).join(TeamSeason, TeamSeason.team_id == Team.id).where(TeamSeason.id == id)` → `str`; `None` → `TeamSeasonNotFound(id)`
- `season_id(id)`: `select(TeamSeason.season_id).where(TeamSeason.id == id)` → `int | None` (o `id` inexistente também dá `None` — mas `label`/`role_overalls` já teriam levantado antes no fluxo do simulator; `season_id` é chamado só pelo writer, depois da simulação ter dado certo)

### `simulation/infrastructure/sqlalchemy/chemistry_roster_source.py`

`SqlAlchemyChemistryRosterSource(session: Session)`:

- `roster(id)`:
  1. `profiles = SqlAlchemyPlayerSeasonRepository(session).list_for_team_season(id)`
  2. `starters = select_starters(profiles)` (importa a fn pura de `src.rating.domain.services`)
  3. `team_id, season = ` resolvidos de `TeamSeason` (`select(TeamSeason.team_id, Season.year, Season.split_name).join(Season, ...).where(TeamSeason.id == id)`)
  4. para cada `(role, ps)` em `starters`: `player = session.get(Player, ps.player_id)`;
     `{"team_id": team_id, "country": player.country, "home_region_id": player.home_region_id,
       "splits_together": self._splits_together(ps.player_id, team_id, season_year, season_split)}`
  5. retorna a lista dos 5 dicts

- `_splits_together(player_id, team_id, current_season_id) -> int` (cap 3):
  - `_SPLIT_RANK = {"Winter": 0, "Spring": 1, "Summer": 2}` (fallback `.get(x, 1)`) — só a chave de ordenação
  - **A — sequência de seasons do time:** todas as seasons em que o `team_id` teve
    um `team_season`, ordenadas asc por `(year, _SPLIT_RANK[split_name])`. Dá o
    "calendário" daquele time. `idx_cur` = posição da `current_season_id` nessa lista.
  - **B — seasons do jogador nesse time:** o conjunto de `season_id` em que
    `(player_id, team_id)` tem `player_season`
    (`select(TeamSeason.season_id).join(PlayerSeasonProfile, PlayerSeasonProfile.team_season_id == TeamSeason.id)
     .where(PlayerSeasonProfile.player_id == player_id, TeamSeason.team_id == team_id)`).
  - **Contagem:** caminha `idx = idx_cur, idx_cur - 1, ...` pela sequência A;
    conta quantas posições consecutivas (a partir de `idx_cur`, inclusive)
    estão no conjunto B. Para na primeira que não está. → `min(contagem, 3)`.
  - "Consecutivo" = adjacente **no calendário do próprio time** — pular um split
    que o time também pulou não quebra a sequência; pular um split que o time
    disputou (e o jogador não) quebra.
  - jogador só na `current_season_id` → 1 (ele mesmo conta como 1 split junto);
    ⚠️ **decisão:** o `ChemistryCalculator` faz `min(p1["splits_together"], p2["splits_together"])`
    e `* points_per_split` — a season atual em si não é "continuidade", então a
    contagem começa em **0** para quem está só na atual e conta +1 por season
    **anterior** contígua. `idx_cur` entra na contagem só se `idx_cur - 1` também
    estiver em B (i.e. conta o comprimento do sufixo contíguo **menos 1**, piso 0).
    Concretamente: `run = <nº de posições contíguas terminando em idx_cur que estão em B>`;
    retorna `min(max(run - 1, 0), 3)`.

> **Nota:** a aproximação é o `_SPLIT_RANK` fixo (assume Winter→Spring→Summer). O
> algoritmo em si (adjacência no calendário do time) é robusto a ligas que
> pularam splits. Refina o `_SPLIT_RANK` se o ETL trouxer nomes de split
> diferentes.

### `simulation/infrastructure/sqlalchemy/simulated_match_writer.py`

`SqlAlchemySimulatedMatchWriter(session: Session, strength: TeamStrengthSource)`:

- `persist(sim) -> int`:
  1. `sid_a = strength.season_id(sim.team_season_a_id)`; `sid_b = strength.season_id(sim.team_season_b_id)`
  2. `match_season_id = sid_a if sid_a == sid_b else None`
  3. `winner_ts = sim.team_season_a_id if sim.winner_is_a else sim.team_season_b_id`
  4. INSERT `Match(season_id=match_season_id, team_season_home_id=sim.team_season_a_id,
     team_season_away_id=sim.team_season_b_id, match_date=date.today(),
     format=sim.match_format, winner_team_season_id=winner_ts, is_simulated=True,
     narrative_log=sim.narrative_log)` → `session.flush()` (pega `match.id`)
  5. `patch` do game = `season.patch_start` do lado azul daquele game
     (`sid do lado azul` → `select(Season.patch_start).where(Season.id == ...)`;
     se o lado azul tem `season_id` do team_season, resolve via `TeamSeason → Season`).
     Cache local `{season_id: patch_start}` para não repetir query por game.
  6. para cada `GameResult`: INSERT `Game(match_id=match.id, game_number=g.game_number,
     patch=<patch do lado azul>, blue_side_team_season_id=(a if g.blue_side_is_a else b),
     winner_team_season_id=(a if g.winner_is_a else b), duration_seconds=None)`
  7. `return match.id`  — **não commita**

> `team_season_home_id` = A, `team_season_away_id` = B (convenção: A é o
> "home"/primeiro argumento). O CHECK `teams_differ` do schema garante A ≠ B —
> o router valida `a != b` antes e devolve 422.

## Router

`interfaces/api/routers/simulation.py` — `APIRouter(prefix="/simulation", tags=["simulation"])`,
registrado em `main.py` junto de `roster`/`rating`. Reusa `deps.get_session`.

```python
class SimulateIn(BaseModel):
    team_season_a_id: int
    team_season_b_id: int
    match_format: MatchFormat = MatchFormat.BO3
    seed: int | None = None

class GameOut(BaseModel):
    game_number: int
    blue_side_team_season_id: int
    winner_team_season_id: int

class SimulateOut(BaseModel):
    match_id: int
    seed: int
    winner_team_season_id: int
    wins_a: int
    wins_b: int
    chemistry_modifier_a: float
    chemistry_modifier_b: float
    games: list[GameOut]
    narrative_log: list[str]
```

`POST /simulation/matches`:
- `body.team_season_a_id == body.team_season_b_id` → `HTTPException(422, "team_season A e B são o mesmo")`
- `strength = SqlAlchemyTeamStrengthSource(session)`; `chem = SqlAlchemyChemistryRosterSource(session)`;
  `writer = SqlAlchemySimulatedMatchWriter(session, strength)`
- `sim = MatchSimulator(strength, chem).simulate(a, b, body.match_format, body.seed)`
- `match_id = writer.persist(sim)`; `session.commit()`
- monta `SimulateOut` (games: `blue_side` e `winner` resolvidos de `a`/`b`)
- `except TeamSeasonNotFound` → 404; `except IncompleteRoster as e` → 422 `{"missing_roles": [...]}`;
  `except EmptyCohort as e` → 422 `{"empty_cohort_role": e.role.value}`
- (importar as exceções de `src.rating.application.rating_service` e `src.rating.domain.services`)

## Impacto em arquivos existentes

- `backend/src/competition/domain/entities.py` — `Match.season_id` nullable + `narrative_log`.
- `backend/alembic/env.py` — nada (simulation não tem `domain/entities.py` com model novo; `SimulatedMatch`/`GameResult` são dataclasses puras, não `Base`).
- `backend/interfaces/api/main.py` — `+ include_router(simulation.router)`.
- `backend/tests/test_migrations.py` — assert `matches.narrative_log` existe e `matches.season_id` nullable.
- `README.md` / `CLAUDE.md` — endpoint `POST /simulation/matches`; contexto `simulation` ganha application/infra + narrative log.

**Não mudam:** `simulation/domain/services.py`, `simulation/domain/entities.py::PhaseResult`,
`tests/simulation/test_chemistry.py`, `tests/simulation/test_phase_scoring_and_carryover.py`,
`rating/**`, `performance/**`, sub-projetos A/C fora dos pontos acima.

## Testes

### Puros (`pytest -m "not db"`)

| Arquivo | Cobre |
|---|---|
| `tests/simulation/domain/test_narrative.py` | `describe_game` para os 6 padrões de liderança de fase (monta `GameResult` sintéticos com `PhaseResult` de `win_probability_a` escolhido); `_minute_mark` determinístico (jogo decidido → ~25, apertado → ~38); `summarize_series` placar+vencedor; `build_narrative_log` = n+1 linhas |
| `tests/simulation/application/test_match_simulator.py` | fakes `FakeStrength`/`FakeChemistryRoster`: determinismo (mesmo seed → mesmo `SimulatedMatch`); `seed=None` gera+retorna seed reproduzível; BO1/BO3/BO5 param em 1/2/3 vitórias; `chem_a>0` empurra `win_probability_a` do teamfight pra cima vs `chem_a=0`; `narrative_log` tem `len(games)+1` linhas; time +20 em todas as roles vence ≥8/10 seeds |

### `@pytest.mark.db`

| Arquivo | Cobre |
|---|---|
| `tests/simulation/infrastructure/test_team_strength_source.py` | `role_overalls` → 5 roles `float` (seed mínimo); `label` = `short_code`; `season_id`; id inexistente → `TeamSeasonNotFound`; roster incompleto → `IncompleteRoster`; team fora da região da liga → `EmptyCohort` (mesmo cenário do teste de C) |
| `tests/simulation/infrastructure/test_chemistry_roster_source.py` | `roster` → 5 dicts com as 4 chaves; `splits_together` (regra `run-1`, piso 0, cap 3): jogador só na season atual → 0; 1 season anterior contígua → 1; 4+ seasons contíguas (atual + 3 anteriores) → 3 (cap); gap no meio (jogador saiu e voltou) → conta só o sufixo contíguo |
| `tests/simulation/infrastructure/test_simulated_match_writer.py` | persiste `matches` (`is_simulated=True`, `narrative_log` = a lista) + N `games` (`game_number` 1..N, `blue_side` alterna, `winner` bate); mesma season → `matches.season_id` setado; seasons diferentes → `NULL` |
| `tests/interfaces/test_simulation_api.py` | `POST /simulation/matches` → 200, `match_id`, `narrative_log` não-vazio, 1 linha em `matches`; `seed` fixo → `winner_team_season_id` igual em 2 chamadas; `team_season_a_id` inexistente → 404; `a == b` → 422; roster incompleto → 422 `{missing_roles}` |
| `tests/test_migrations.py` | `matches.narrative_log` em `get_columns("matches")`; `matches.season_id` `nullable is True` |

`tests/simulation/test_chemistry.py` + `test_phase_scoring_and_carryover.py` — intocados.

## Critério de pronto

```
docker compose up -d db
cd backend
alembic upgrade head                       # matches.season_id nullable, + narrative_log
python -m scripts.seed && python -m scripts.recompute_ratings
pytest                                     # verde
pytest -m "not db"                         # verde
alembic check                              # "No new upgrade operations detected."
uvicorn interfaces.api.main:app --reload
curl -XPOST localhost:8000/simulation/matches \
  -H 'content-type: application/json' \
  -d '{"team_season_a_id":1,"team_season_b_id":2,"match_format":"BO5","seed":7}'
  # {match_id, seed:7, winner_team_season_id, wins_a, wins_b, games:[...],
  #  narrative_log:["Game 1: ...", ..., "Série: ... 3-2 ..."]}
```

## Riscos e mitigações

- **Mesmas probabilidades em todo game** — um BO5 vira Bernoulli(p) repetido 5×.
  É um modelo legítimo (a variância game-a-game real vem do RNG); jitter por
  game fica pros fatores v2. Sem risco de correção, só de "parece pouco variado"
  em séries longas.
- **`splits_together` com calendário irregular** — a regra de "um passo" no
  `_SPLIT_RANK` subconta quando uma liga pula um split. Aceito para B (o seed só
  tem "Spring"); refina no ETL.
- **`RatingService` instanciado por chamada no adapter** — 3 repos + a query de
  cohort por role. `role_overalls` é chamado 2× por simulação (um por time). O
  cache read-through de C absorve chamadas repetidas entre simulações da mesma
  season. Sem problema na escala de B; D vai querer bater o `recompute` antes de
  simular uma rodada inteira.
- **`POST` que escreve sem idempotência** — cada `POST /simulation/matches`
  insere uma partida nova (não há dedup por (a,b,seed)). Intencional: o mesmo
  confronto pode ser simulado várias vezes com seeds diferentes. D controla
  quantas partidas cria.
- **Downgrade de `0003` destrutivo** (`season_id` volta a NOT NULL) — falha com
  linhas NULL presentes. Documentado no docstring da migration; é o
  comportamento correto de um downgrade que remove uma capacidade.
- **`describe_game` perde nuance** — 6 padrões podem soar repetitivos entre
  muitos games. Aceito para B (peça de portfólio enxuta); enriquecer é iteração
  de conteúdo, não bloqueia.
