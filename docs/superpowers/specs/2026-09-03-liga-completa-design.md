# Sub-projeto D — Liga completa (fase de grupos + playoff)

**Data:** 2026-09-03
**Status:** design aprovado, aguardando revisão do spec
**Depende de:** A (persistência/seed), C (pipeline de rating), B (orquestração de partida)
**Escopo:** D-a apenas. D-b (torneio internacional) fica adiado — precisa de tabela
`tournaments`, modelagem cross-região e semântica de "região" resolvida (ver TD-1).

---

## 1. Objetivo

Simular uma temporada inteira de uma liga: fase de grupos com partidas BO3,
classificação com tie-breakers, e um playoff de eliminação simples (BO3 nas
quartas e semis, BO5 na final). Persistir todas as partidas, gravar o
`final_standing` de cada `team_season`, e expor a liga por API (um POST simula
tudo, dois GET leem standings e bracket).

Formato escolhido pelo usuário (verbatim):
> "seguir um formato padrão com fase de grupos com BO3 + playoff com partidas
> e eliminações únicas até o Finals sendo BO5 nos playoffs"

Não é o formato LCK/LEC real (round-robin duplo). É um formato de torneio
padrão, estilo MSI.

---

## 2. Formato da competição

### 2.1 Fase de grupos

- **2 grupos.** Times divididos o mais igualmente possível; com número ímpar de
  times o grupo A leva o extra.
- **Seeding (snake) por rating.** Os `team_season` da season são ordenados por
  `team_season_overall.geral` desc. Distribuição serpentina: seeds 1→A, 2→B,
  3→B, 4→A, 5→A, 6→B, 7→B, 8→A, 9→A, 10→B. Equilibra a força entre os grupos.
- **Round-robin simples dentro do grupo, BO3.** Cada par de times de um mesmo
  grupo joga uma vez. Grupo de 5 → C(5,2) = 10 partidas. Total (10 times):
  20 partidas de grupo.
- **Classificação do grupo:** ver §2.3.
- **Top 3 de cada grupo avançam** → 6 times no playoff.

Restrições de tamanho: `len(team_ids) >= 6` e cada grupo `>= 3` times, senão
`InvalidLeagueSize`. (Com 6 times: grupos de 3, top 3 = todos avançam — permitido
mas degenerado; documentado, não bloqueado.)

### 2.2 Playoff — eliminação simples

Seis classificados: `A1 A2 A3` (grupo A, rank 1–3) e `B1 B2 B3` (grupo B).

Chaveamento cruzado (evita reencontro de mesmo grupo antes da final):

| Round | `round` | Partida | Formato |
|-------|---------|---------|---------|
| Quartas | 1 | QF1: A2 vs B3 | BO3 |
| Quartas | 1 | QF2: B2 vs A3 | BO3 |
| Semis | 2 | SF1: A1 vs vencedor(QF2) | BO3 |
| Semis | 2 | SF2: B1 vs vencedor(QF1) | BO3 |
| Final | 3 | vencedor(SF1) vs vencedor(SF2) | BO5 |

A1 e B1 têm bye para as semis. Sem re-seed entre rounds — o bracket é fixo.

### 2.3 Classificação e tie-breakers

`GroupStanding`: `team_season_id, wins, losses, games_won, games_lost, rank`.

Ordenação:
1. **Vitórias de série (wins) desc.**
2. Empate → **head-to-head**: sub-tabela contando só as séries entre os times
   empatados; mais wins nessa sub-tabela sobe. (Se ainda houver empate de 3+
   times com ciclo, cai para o próximo critério.)
3. Ainda empate → **game diff** (`games_won - games_lost`) desc.
4. Ainda empate → **sorteio semeado**: `numpy.random.default_rng(seed)` embaralha
   os empatados de forma determinística. `seed` é o root seed da liga.

BO3 nunca empata em série (2-0 ou 2-1), então `wins + losses == jogos do time`.

### 2.4 `final_standing`

`assign_final_standings` produz um dict `{team_season_id: standing}` cobrindo
todos os `team_season` da season, bijeção com `1..N`:

| Standing | Quem |
|----------|------|
| 1 | Campeão (vencedor da Final) |
| 2 | Vice (perdedor da Final) |
| 3–4 | Perdedores das semis, ordenados por (rank de grupo asc, game diff de grupo desc) |
| 5–6 | Perdedores das quartas, mesma ordenação |
| 7..N | Não-classificados: ordenados por (rank de grupo asc, game diff de grupo desc), grupos intercalados (A rank4, B rank4, A rank5, ...) |

Isto **sobrescreve** o `final_standing` que o seed sintético gravou
(`scripts/seed/generate.py` deriva de força sintética + ruído). É esperado: após
rodar a liga, o standing reflete a simulação, não o palpite do seed.

---

## 3. Arquitetura

Bounded context: **`competition`** (as tabelas `matches`/`games` já vivem lá).

```
src/competition/
  domain/
    entities.py        # + Match.stage, Match.round; + LeagueRun (novo)
    league.py          # NOVO: GroupStage, StandingsCalculator, PlayoffBracket,
                       #       assign_final_standings — tudo puro, dict/dataclass
  application/
    ports.py           # NOVO: LeagueRepository (Protocol)
    league_orchestrator.py  # NOVO: LeagueOrchestrator
  infrastructure/sqlalchemy/
    league_repository.py    # NOVO: SqlAlchemyLeagueRepository

src/simulation/infrastructure/sqlalchemy/simulated_match_writer.py
                       # persist() ganha params stage/round (default None)

interfaces/api/routers/competition.py   # NOVO: 1 POST + 2 GET
interfaces/api/main.py                  # registra competition.router
```

### 3.1 Domínio — `src/competition/domain/league.py`

Tudo puro: opera sobre `int` ids e dataclasses, sem ORM, sem I/O. Testável sem
Postgres.

```python
@dataclass(frozen=True)
class GroupMatchup:
    group: str            # "A" | "B"
    team_a_id: int
    team_b_id: int

@dataclass(frozen=True)
class GroupStagePlan:
    groups: dict[str, list[int]]      # {"A": [ids ordenados por seed], "B": [...]}
    matchups: list[GroupMatchup]      # ordem determinística

class GroupStage:
    @staticmethod
    def build(team_ids: list[int]) -> GroupStagePlan:
        """team_ids já ordenado por rating desc. Split snake, round-robin por grupo.
        Levanta InvalidLeagueSize se len < 6 ou algum grupo < 3."""
```

`InvalidLeagueSize(Exception)`: atributos `n_teams: int`, `reason: str`.

```python
@dataclass(frozen=True)
class SeriesResult:
    """Resultado de uma série já simulada, na forma que o domínio consome."""
    team_a_id: int
    team_b_id: int
    winner_id: int
    games_a: int          # games vencidos por A
    games_b: int

@dataclass(frozen=True)
class GroupStanding:
    team_season_id: int
    wins: int
    losses: int
    games_won: int
    games_lost: int
    rank: int             # 1-based dentro do grupo

class StandingsCalculator:
    @staticmethod
    def rank(group_team_ids: list[int],
             results: list[SeriesResult],
             seed: int) -> list[GroupStanding]:
        """results = todas as séries do grupo. Ordena por wins / H2H / game diff /
        sorteio semeado. Retorna standings com rank preenchido, ordenados."""
```

```python
@dataclass(frozen=True)
class PlayoffTie:
    round: int                 # 1=QF, 2=SF, 3=Final
    slot: str                  # "QF1","QF2","SF1","SF2","F"
    fmt: str                   # "BO3" | "BO5"
    a: TieSlot                 # int (team_season_id fixo) | FeedRef
    b: TieSlot

@dataclass(frozen=True)
class FeedRef:
    from_slot: str             # ex.: "QF2" — vencedor dessa tie
    kind: str = "winner"

@dataclass(frozen=True)
class BracketPlan:
    ties: list[PlayoffTie]     # ordem topológica: QF1,QF2,SF1,SF2,F

class PlayoffBracket:
    @staticmethod
    def build(qualified: dict[str, list[int]]) -> BracketPlan:
        """qualified = {"A":[a1,a2,a3], "B":[b1,b2,b3]} (rank 1-3).
        Monta o bracket cruzado fixo de §2.2."""
```

```python
@dataclass(frozen=True)
class ResolvedTie:
    slot: str
    round: int
    team_a_id: int
    team_b_id: int
    winner_id: int

def assign_final_standings(
    all_team_ids_by_season: list[int],
    standings: dict[str, list[GroupStanding]],   # {"A":[...], "B":[...]}
    resolved: list[ResolvedTie],                 # todas as ties do playoff
) -> dict[int, int]:
    """Retorna {team_season_id: standing} bijetivo com 1..N. Ver §2.4."""
```

### 3.2 Aplicação — `LeagueOrchestrator`

```python
@dataclass(frozen=True)
class TieResult:
    slot: str
    round: int
    team_a_id: int
    team_b_id: int
    winner_id: int
    match_id: int

@dataclass(frozen=True)
class LeagueResult:
    season_id: int
    seed: int
    champion_team_season_id: int
    groups: dict[str, list[GroupStanding]]
    playoff: list[TieResult]
    final_standings: dict[int, int]

class LeagueNotReady(Exception):
    """rating.recompute pulou team_seasons (roster incompleto / cohort vazio)."""
    def __init__(self, skipped: list[tuple[int, str]]) -> None: ...

class SeasonHasNoTeams(Exception): ...

class LeagueAlreadySimulated(Exception):
    def __init__(self, season_id: int) -> None: ...

class LeagueOrchestrator:
    def __init__(
        self,
        rating_service: RatingService,
        match_simulator: MatchSimulator,
        match_writer: SqlAlchemySimulatedMatchWriter,  # via Protocol na prática
        league_repo: LeagueRepository,
    ) -> None: ...

    def simulate(self, season_id: int, seed: int | None,
                 force: bool = False) -> LeagueResult:
        ...
```

Fluxo de `simulate`:

1. Se `league_repo.run_exists(season_id)` e não `force` → `LeagueAlreadySimulated`.
   Se `force` → `league_repo.wipe_league(season_id)` (ver §4.3).
2. `report = rating_service.recompute(season_id)`. Se `report.skipped` não-vazio
   → `LeagueNotReady([(s.team_season_id, s.reason) for s in report.skipped])`.
3. `ranked = league_repo.team_seasons_ranked(season_id)` — `list[int]` por
   `team_season_overall.geral` desc, tie por `team_season_id` asc. Vazio →
   `SeasonHasNoTeams`.
4. `root = seed if seed is not None else int(np.random.SeedSequence().entropy & 0x7FFFFFFFFFFFFFFF)`.
5. `plan = GroupStage.build(ranked)`.
6. Fase de grupos: para cada `GroupMatchup` (índice `i`):
   `sub = match_simulator.simulate(m.team_a_id, m.team_b_id, MatchFormat.BO3,
   seed=_derive(root, "G", i))`; `match_id = match_writer.persist(sub,
   stage="GROUP", round=0)`. Acumula `SeriesResult`.
7. `standings = {g: StandingsCalculator.rank(ids, results_do_grupo, root)
   for g, ids in plan.groups.items()}`.
8. `qualified = {g: [s.team_season_id for s in standings[g][:3]] for g in ("A","B")}`.
9. `bracket = PlayoffBracket.build(qualified)`. Resolve as ties em ordem,
   substituindo `FeedRef` pelo vencedor já conhecido:
   `sub = match_simulator.simulate(a_id, b_id, fmt, seed=_derive(root, "P", tie.slot))`;
   `match_id = match_writer.persist(sub, stage="PLAYOFF", round=tie.round)`.
10. `resolved` de todas as ties → `champion = tie "F" .winner_id`.
11. `final = assign_final_standings(ranked, standings, resolved)`.
12. `league_repo.set_final_standings(final)`.
13. `league_repo.record_run(season_id, root, champion)`.
14. **Não commita.** O endpoint commita.

`_derive(root: int, tag: str, key) -> int`:
```python
def _derive(root: int, tag: str, key) -> int:
    h = zlib.crc32(f"{tag}:{key}".encode())
    return int(np.random.SeedSequence([root, h]).generate_state(1, dtype=np.uint64)[0]
               & 0x7FFFFFFFFFFFFFFF)
```
Determinístico e reproduzível; cada partida ganha um stream próprio a partir do
root. O `root` efetivo é sempre gravado em `league_runs.seed`.

### 3.3 Port — `LeagueRepository`

`src/competition/application/ports.py` (sem import de SQLAlchemy):

```python
@runtime_checkable
class LeagueRepository(Protocol):
    def run_exists(self, season_id: int) -> bool: ...
    def team_seasons_ranked(self, season_id: int) -> list[int]: ...
    def set_final_standings(self, standings: dict[int, int]) -> None: ...
    def record_run(self, season_id: int, seed: int, champion_team_season_id: int) -> None: ...
    def wipe_league(self, season_id: int) -> None: ...
    # leitura para os GET:
    def load_run(self, season_id: int) -> LeagueRunView | None: ...
    def load_league_series(self, season_id: int) -> list[PersistedSeries]: ...
```

`LeagueRunView` (`season_id, seed, champion_team_season_id, created_at`) e
`PersistedSeries` (`match_id, stage, round, team_a_id, team_b_id, winner_id,
games_a, games_b`) são dataclasses de leitura no módulo de ports.

### 3.4 Adapter — `SqlAlchemyLeagueRepository`

- `team_seasons_ranked`: `select(TeamSeason.id).join(TeamSeasonOverall).where(
  TeamSeason.season_id == sid).order_by(TeamSeasonOverall.geral.desc(),
  TeamSeason.id)`. (Inner join — todo team_season tem cache após o passo 2.)
- `set_final_standings`: `UPDATE team_seasons SET final_standing = :s WHERE id = :id`
  em bulk (`session.execute(update(...), [{"id":..., "s":...}, ...])`).
- `record_run`: insere `LeagueRun`.
- `wipe_league`: ver §4.3.
- `load_league_series`: join `matches` (`stage IS NOT NULL`, `season_id = sid`)
  + agrega `games` por `match_id` para contar `games_a`/`games_b` e derivar
  `winner_id` (já em `matches.winner_team_season_id`).

### 3.5 Writer estendido

`SqlAlchemySimulatedMatchWriter.persist(self, sim, *, stage: str | None = None,
round: int | None = None) -> int`. Passa `stage`/`round` para o `Match(...)`.
Default `None`/`None` preserva o comportamento de B (partida exhibition).
O `SimulatedMatchWriter` Protocol em `simulation/application/ports.py` ganha os
kwargs opcionais na assinatura.

---

## 4. Persistência — migration 0004

### 4.1 `matches` — 2 colunas novas

```python
op.execute("CREATE TYPE match_stage AS ENUM ('GROUP', 'PLAYOFF')")
op.add_column("matches", sa.Column(
    "stage", postgresql.ENUM("GROUP", "PLAYOFF", name="match_stage", create_type=False),
    nullable=True))
op.add_column("matches", sa.Column("round", sa.SmallInteger(), nullable=True))
op.create_index(
    "idx_matches_league", "matches", ["season_id", "stage", "round"],
    postgresql_where=sa.text("stage IS NOT NULL"))
```

- `stage` nullable: partidas de `POST /simulation/matches` (B) gravam `NULL` =
  exhibition. `round`: grupo=0, QF=1, SF=2, Final=3.
- Model: `Match.stage: Mapped[MatchStage | None]`, `Match.round: Mapped[int | None]`
  (`SmallInteger`). Novo enum `MatchStage(str, Enum)` em
  `competition/domain/entities.py` + `match_stage_enum` no mesmo módulo (segue o
  padrão de `objective_type_enum`).
- `downgrade`: drop index, drop colunas, `DROP TYPE match_stage`.

### 4.2 Tabela `league_runs`

```python
op.create_table(
    "league_runs",
    sa.Column("id", sa.Integer(), primary_key=True),
    sa.Column("season_id", sa.Integer(), sa.ForeignKey("seasons.id"), nullable=False),
    sa.Column("seed", sa.BigInteger(), nullable=False),
    sa.Column("champion_team_season_id", sa.Integer(),
              sa.ForeignKey("team_seasons.id"), nullable=False),
    sa.Column("created_at", sa.DateTime(timezone=True),
              server_default=sa.text("now()"), nullable=False),
    sa.UniqueConstraint("season_id", name="uq_league_runs_season_id"),
)
```

Model `LeagueRun` em `competition/domain/entities.py`.

### 4.3 `wipe_league(season_id)` — usado por `force=true`

Ordem (respeita FKs):
1. `DELETE FROM games WHERE match_id IN (SELECT id FROM matches WHERE season_id = :sid AND stage IS NOT NULL)`
2. `DELETE FROM matches WHERE season_id = :sid AND stage IS NOT NULL`
3. `DELETE FROM league_runs WHERE season_id = :sid`
4. `UPDATE team_seasons SET final_standing = NULL WHERE season_id = :sid`

Partidas exhibition (`stage IS NULL`) nunca são tocadas.

### 4.4 `alembic check`

`alembic check` deve ficar limpo após a migration + os models. Rodar
`alembic upgrade head` e `alembic check` no plano.

### 4.5 conftest

`backend/tests/conftest.py`: `_ALL_TABLES` passa de 17 para 18 (`league_runs`
antes de `team_seasons` na ordem, já que tem FK para `seasons`/`team_seasons` —
`CASCADE` cobre, mas manter a ordem topológica). Atualizar o comentário "17
tabelas" e o README/CLAUDE.md se citarem o número.

---

## 5. API — `interfaces/api/routers/competition.py`

Prefix `/leagues`, tag `competition`. Registrado em `main.py`.

### 5.1 `POST /leagues/{season_id}/simulate`

Query: `force: bool = False`. Body: `{"seed": int | null}` (opcional, default
`{seed: null}` via `Body(default_factory=...)`).

Constrói o orchestrator (helper `_orchestrator(session)`, análogo a `_service`
do router de rating), chama `simulate(season_id, body.seed, force)`, e no sucesso
`session.commit()`.

| Situação | HTTP |
|----------|------|
| OK | 200 + `LeagueResultOut` |
| `LeagueAlreadySimulated` | 409 (detail: "use ?force=true para re-simular") |
| `SeasonHasNoTeams` | 404 |
| `LeagueNotReady` | 422 (detail: `{skipped: [{team_season_id, reason}]}`) |
| `InvalidLeagueSize` | 422 (detail: `{n_teams, reason}`) |

`LeagueResultOut`: `season_id, seed, champion_team_season_id,
groups: {A: [StandingOut], B: [StandingOut]}, playoff: [TieOut],
final_standings: [{team_season_id, standing}]` (lista ordenada por standing).

### 5.2 `GET /leagues/{season_id}/standings`

`league_repo.load_run` → 404 se `None`. Reconstrói:
- grupos: `load_league_series` filtra `stage == GROUP`; agrupa por componente
  conexa do grafo de confrontos (times que se enfrentaram = mesmo grupo);
  rótulos "A"/"B" pela ordem do menor `team_season_id`. `StandingsCalculator.rank`
  re-rodado com `run.seed` para reproduzir tie-breakers.
- `final_standings`: `SELECT id, final_standing FROM team_seasons WHERE
  season_id = :sid AND final_standing IS NOT NULL ORDER BY final_standing`.

Resposta: `{groups: {A: [StandingOut], B: [StandingOut]}, final_standings: [...]}`.

### 5.3 `GET /leagues/{season_id}/bracket`

404 se sem run. `load_league_series` filtra `stage == PLAYOFF`, ordena por
`round` e por slot. Cada tie: `{round, slot, team_a_id, team_b_id, winner_id,
match_id, games_a, games_b}`. Slot derivado da ordem dentro do round (QF1/QF2 por
`match_id` asc; SF idem; F único).

Resposta: `{ties: [TieOut], champion_team_season_id}`.

---

## 6. Testes

### 6.1 Puros (sem `@pytest.mark.db`) — `tests/competition/test_league.py`

- `GroupStage.build`: split snake determinístico para 10 e 8 times; schedule tem
  C(k,2) confrontos por grupo, sem repetição, todos intra-grupo;
  `InvalidLeagueSize` para 5 times e para uma lista que geraria grupo de 2.
- `StandingsCalculator.rank`:
  - caso base sem empates (ordena por wins);
  - empate de 2 → resolvido por head-to-head;
  - empate de 2 com H2H 1-1 impossível em BO3 round-robin simples (jogam 1×);
    então empate real de 2 → game diff;
  - empate de 3 em ciclo (A>B, B>C, C>A) → cai para game diff;
  - empate total (mesmo wins, mesmo game diff) → sorteio: mesma `seed` dá mesma
    ordem, `seed` diferente pode dar ordem diferente.
- `PlayoffBracket.build`: 5 ties, ordem topológica QF→SF→F; QF1 = A2 vs B3,
  QF2 = B2 vs A3; SF1.a = A1, SF1.b = FeedRef("QF2"); SF2.a = B1,
  SF2.b = FeedRef("QF1"); F entre FeedRef("SF1") e FeedRef("SF2"); formatos
  BO3/BO3/BO3/BO3/BO5.
- `assign_final_standings`: bijeção com `1..10`; campeão=1, vice=2; semifinalistas
  em 3–4; quartas-perdedores em 5–6; não-classificados 7–10 na ordem esperada.
- `_derive`: determinístico (mesma entrada → mesmo int); tags/keys diferentes →
  ints diferentes (checagem de colisão num conjunto pequeno).

### 6.2 Integração (`@pytest.mark.db`) — `tests/competition/test_league_orchestrator.py`

Fixture: carrega o dataset do seed (`scripts.seed` `generate()` + `load()`) numa
season, ou um mini-builder de 10 team_seasons com rosters completos.

- `simulate(season_1, seed=42)`:
  - 20 matches `stage=GROUP round=0` + 5 matches `stage=PLAYOFF` (rounds 1,1,2,2,3);
  - `games` coerentes (BO3: 2–3 games; BO5 final: 3–5);
  - 6 `team_season` distintos aparecem no playoff, 3 de cada grupo;
  - `final_standing` de todos os 10 team_seasons preenchido, bijeção `1..10`;
  - `league_runs` tem 1 linha com `seed=42` e `champion` = vencedor da final.
- **Determinismo:** `simulate(season, seed=42, force=True)` duas vezes →
  mesmo `champion`, mesmo `final_standings`.
- **Idempotência:** 2º `simulate` sem `force` → `LeagueAlreadySimulated`.
- **force:** cria uma partida exhibition (`stage=NULL`) antes; após
  `simulate(force=True)` ela continua lá, as de liga foram recriadas.
- **LeagueNotReady:** season com um team_season de roster incompleto → 422 e
  nenhuma escrita persistida (rollback pela transação do teste).
- API: `POST` então `GET /standings` e `GET /bracket` retornam dados coerentes
  com o `LeagueResult` (mesmos grupos, mesmo campeão).

### 6.3 Regressão

`pytest -m "not db"` continua passando sem Postgres. A suíte de B/C intacta
(o writer ganhou só kwargs opcionais).

---

## 7. Docs a atualizar

- `CLAUDE.md`: bloco de comandos (exemplo de `POST /leagues/{id}/simulate`);
  descrição do context `competition` (hoje uma linha genérica) com o fluxo da liga;
  contagem de tabelas 17→18 se citada.
- `README.md`: se listar endpoints, adicionar os 3.
- `docs/TECH_DEBT.md`: registrar dívida nova que o review final apontar. Candidatos
  já previstos: (a) `wipe_league` faz `DELETE` sem checar se algum `game` de liga
  é referenciado por `game_player_stats` (não é hoje — B não popula stats);
  (b) reconstrução de grupos por componente conexa assume que todo par intra-grupo
  jogou (verdade no round-robin, frágil se o formato mudar).

---

## 8. Fora de escopo (YAGNI)

- Torneio internacional / cross-região (D-b).
- Simulação parcial ou resumível (rodar só a fase de grupos, parar, retomar).
- Re-seed de playoff entre rounds.
- Múltiplos `league_runs` por season / histórico de runs.
- Datas de calendário realistas (`match_date` = `date.today()`, herdado de B).
- Standings ao vivo / streaming de resultados.
- Configuração de número de grupos ou de classificados por request (fixo: 2 grupos,
  top 3).

---

## 9. Riscos e decisões

- **Sobrescrever `final_standing` do seed.** Consciente: o seed é um palpite
  inicial, a liga é a fonte após rodar. `wipe_league` restaura `NULL`, não o valor
  do seed.
- **`recompute` interno é caro** (TD-7: cohort re-computado por time). Aceitável
  na escala de portfólio; o orchestrator roda `recompute` uma vez, não por match.
- **Reconstrução de grupos por grafo de confrontos** nos GET, em vez de persistir
  a atribuição. Mantém `matches` como fonte única; válido enquanto o formato for
  round-robin intra-grupo. Anotado como TD candidato (§7).
- **Empate de 3+ times com ciclo de H2H.** Resolvido caindo para game diff — não
  se tenta mini-tabela recursiva. Documentado no código.
- **`seed` como `BigInteger`.** O root pode vir do usuário (qualquer int) ou de
  `SeedSequence().entropy` (128 bits, mascarado para 63 bits ao persistir).
- **`competition/application` importa `MatchSimulator` e o writer de
  `simulation`.** `MatchSimulator` já é serviço de aplicação puro sobre ports
  injetadas; o orchestrator o consome direto em vez de definir mais uma port
  `SeriesSimulator`. Segue o precedente de B (o context `simulation` importa
  `rating.application`). Se incomodar no review, extrai-se uma port depois — não
  é load-bearing.
