# Estatísticas reais Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Montar o banco do site só com estatísticas reais das cinco ligas (2023–2025), lidas das súmulas do Leaguepedia, com uma carta por jogador, time e ano.

**Architecture:** Uma importação nova (`leaguepedia/stats.py` + `scripts/etl_leaguepedia_stats`) converte as súmulas do Cargo em `GameRow` e reaproveita `aggregate` e o `OracleElixirLoader`, generalizado para outra fonte. Um comando `scripts/build_real_db` monta um banco vazio na ordem: estatísticas, bio, prêmios, overalls. O seed continua só para os testes.

**Tech Stack:** Python 3.12, SQLAlchemy 2.1, httpx (`CargoClient`), pytest; Next.js para o texto do site.

**Spec:** `docs/superpowers/specs/2026-12-22-estatisticas-reais-design.md`

## Global Constraints

- Ligas do site e nomes no Leaguepedia: LCK→("LCK",), LPL→("LPL",), LEC→("LEC",), LCS→("LCS", "LTA North"), CBLOL→("CBLOL", "LTA South"). Anos 2023, 2024, 2025.
- Fora: torneios internacionais, LCK CL, LDL, Academy, qualificatórias, a LTA cross-conference, 2026.
- Uma temporada por liga e ano: `split_name` = `"Ano"` (constante `ANNUAL_SPLIT`).
- Temporada de jogador só com pelo menos 5 jogos no ano por aquele time (`MIN_GAMES = 5`).
- Mais de 2% de linhas descartadas numa liga e ano (`MAX_DROPPED = 0.02`) para a importação com erro.
- `source` das temporadas de jogador e de `external_identity` = `DataSource.LEAGUEPEDIA`; id externo do jogador = `Link` do Leaguepedia.
- Nick repetido entre pessoas diferentes: o segundo usa o `Link` inteiro (com o "(…)"), nunca um sufixo numérico.
- Cache das respostas do Cargo em `backend/data/leaguepedia_cache/` (no `.gitignore`).
- Testes nunca no banco `ff15`: `DATABASE_URL=postgresql://ff15:ff15@localhost:5432/ff15_test2`. O banco do site novo é montado em `ff15_real`; o `ff15` só é trocado com confirmação do usuário.
- Commits com `git -c core.safecrlf=false commit` e o trailer `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Lint: `ruff check .` em `backend/`.

## Review Focus

1. Dois jogadores diferentes com o mesmo nick ("Envy (Bruno Farias)" e "Envy (Santeri Sillanpää)"): dois cadastros, o segundo com o `Link` como nick. Teste na Task 1.
2. Jogo em que um jogador vem sem `VisionScore`: a linha cai e é contada; acima de 2% numa liga e ano a importação para. Testes nas Tasks 2 e 4.
3. Jogador que trocou de time no meio do ano: duas cartas, uma por time, cada uma com os seus jogos. Teste na Task 2.
4. Queda de rede ou "ratelimited" no meio da coleta: o que já veio fica no cache e a segunda passada não pede de novo. Teste na Task 3.
5. Rodar a importação duas vezes no mesmo banco: nada duplica e os ids das temporadas ficam. Teste na Task 4.

---

### Task 1: Loader aceita outra fonte e outro nome de liga

**Files:**
- Modify: `backend/src/performance/infrastructure/etl/oracles_elixir/loader.py`
- Test: `backend/tests/performance/infrastructure/etl/test_loader.py`

**Interfaces:**
- Produces: `OracleElixirLoader(session, resolver, source: DataSource = DataSource.ORACLES_ELIXIR)`. A região sai de `region_for(canonical_league(league))`, então "LCS" e "CBLOL" funcionam. `PlayerSeasonAgg.playerid` diferente de `playername` serve de nick alternativo quando o nick está tomado por outra pessoa.

- [ ] **Step 1: Write the failing tests**

```python
def test_loader_writes_with_the_given_source_and_site_league_names(db_session):
    agg = AggregateResult(player_seasons=(_agg("Faker", "Faker", "T1", "LCS"),), seasons=(_bounds("LCS"),))
    OracleElixirLoader(db_session, ExternalIdentityResolver(db_session), source=DataSource.LEAGUEPEDIA).load(agg)
    ps = db_session.scalar(select(PlayerSeasonProfile))
    assert ps.source == DataSource.LEAGUEPEDIA
    assert db_session.scalar(select(Region.code)) == "NA"
    assert db_session.scalar(select(ExternalIdentity.source)) == DataSource.LEAGUEPEDIA

def test_two_people_with_the_same_nick_get_the_page_name_not_a_number(db_session):
    agg = AggregateResult(
        player_seasons=(_agg("Envy (Bruno Farias)", "Envy", "paiN Gaming", "CBLOL"),
                        _agg("Envy (Santeri Sillanpää)", "Envy", "Fnatic", "LEC")),
        seasons=(_bounds("CBLOL"), _bounds("LEC")),
    )
    OracleElixirLoader(db_session, ExternalIdentityResolver(db_session), source=DataSource.LEAGUEPEDIA).load(agg)
    assert set(db_session.scalars(select(Player.handle))) == {"Envy", "Envy (Santeri Sillanpää)"}
```

`_agg(playerid, playername, teamname, league)` and `_bounds(league)` are small helpers in the test file: year 2024, split `"Ano"`, role MID, 10 games, plausible metrics.

- [ ] **Step 2: Run, expect FAIL** — `cd backend; DATABASE_URL=postgresql://ff15:ff15@localhost:5432/ff15_test2 .venv/Scripts/python.exe -m pytest tests/performance/infrastructure/etl/test_loader.py -q` → the two new tests fail (no `source` parameter; `KeyError: 'LCS'`).
- [ ] **Step 3: Implement** — add the `source` parameter (replaces `_SOURCE` in `resolve` calls and `ps.source`); `region_for(canonical_league(league))`; `_free_handle(wanted, exclude_id, alt: str | None = None)` tries `alt` before numbered suffixes, called with `alt=agg.playerid if agg.playerid != agg.playername else None`.
- [ ] **Step 4: Run** the whole `tests/performance/infrastructure/etl/` folder → all pass (existing Oracle's Elixir tests unchanged).
- [ ] **Step 5: Commit** — `feat(etl): loader takes a data source and site league names`.

### Task 2: Súmula do Leaguepedia vira GameRow

**Files:**
- Create: `backend/src/performance/infrastructure/etl/leaguepedia/stats.py`
- Test: `backend/tests/performance/infrastructure/etl/leaguepedia/test_stats.py`

**Interfaces:**
- Produces:
  - `LEAGUES: dict[str, tuple[str, ...]]` (Global Constraints), `ANNUAL_SPLIT = "Ano"`, `MIN_GAMES = 5`, `MAX_DROPPED = 0.02`.
  - `display_handle(link: str) -> str` — tira o " (…)" do fim.
  - `scoreboard_to_rows(raw: list[dict], league: str, year: int) -> tuple[list[GameRow], int]` — `raw` são linhas do Cargo com os campos `GameId, Link, Team, Role, Champion, Kills, Deaths, Assists, Gold, CS, DamageToChampions, VisionScore, PlayerWin, Gamelength_Number, DateTime_UTC, Patch`; devolve as linhas boas e quantas linhas de jogador caíram.
  - `keep_full_seasons(agg: AggregateResult, min_games: int = MIN_GAMES) -> tuple[AggregateResult, int]` — tira temporadas com menos jogos e devolve quantas tirou.

- [ ] **Step 1: Write the failing tests**

```python
def test_a_game_becomes_ten_rows_with_shares_from_the_five_teammates():
    rows, dropped = scoreboard_to_rows(_game("G1", gold=[10000, 8000, 12000, 9000, 6000]), "LPL", 2024)
    assert dropped == 0 and len(rows) == 10
    mid = next(r for r in rows if r.playerid == "Knight (Zhuo Ding)")
    assert mid.playername == "Knight" and mid.split == "Ano" and mid.league == "LPL"
    assert mid.earnedgoldshare == pytest.approx(12000 / 45000)
    assert mid.teamkills == sum(r.kills for r in rows if r.teamname == mid.teamname)
    assert mid.gamelength == round(30.5 * 60) and mid.monsterkills == 0
    assert {r.role for r in rows} == set(Role)  # "Bot" vira ADC

def test_a_row_without_vision_drops_only_that_player():
    raw = _game("G1"); raw[3]["VisionScore"] = ""
    rows, dropped = scoreboard_to_rows(raw, "LPL", 2024)
    assert dropped == 1 and len(rows) == 9

def test_a_player_who_changed_team_mid_year_gets_one_season_per_team():
    raw = _games(6, team="EDward Gaming") + _games(6, team="Top Esports", start=100)  # mesmo Link "Ahn (X)"
    agg = aggregate(scoreboard_to_rows(raw, "LPL", 2024)[0])
    mine = [p for p in agg.player_seasons if p.playerid == "Ahn (X)"]
    assert sorted((p.teamname, p.games_played) for p in mine) == [("EDward Gaming", 6), ("Top Esports", 6)]

def test_seasons_with_fewer_than_five_games_are_left_out():
    agg = aggregate(scoreboard_to_rows(_games(4), "LCK", 2023)[0])
    kept, removed = keep_full_seasons(agg)
    assert kept.player_seasons == () and removed == len(agg.player_seasons)
```

`_game`/`_games` are fixtures in the test file building realistic Cargo rows (two teams, five roles each).

- [ ] **Step 2: Run, expect FAIL** (module missing): `pytest tests/performance/infrastructure/etl/leaguepedia/test_stats.py -q`.
- [ ] **Step 3: Implement** in `stats.py`. Shares (`earnedgoldshare`, `damageshare`) and `teamkills` are computed per game and team from the rows that survived; a game where a team has fewer than 5 usable rows drops that team's rows. `gameid`/`teamid` keep the Leaguepedia values; `teamid` = team name. `date` from `DateTime_UTC`; `patch` normalized to `NN.MM`.
- [ ] **Step 4: Run** the file → PASS.
- [ ] **Step 5: Commit** — `feat(etl): turn Leaguepedia scoreboards into game rows`.

### Task 3: Coleta com cache em disco

**Files:**
- Modify: `backend/src/performance/infrastructure/etl/leaguepedia/stats.py`
- Modify: `.gitignore` (add `backend/data/leaguepedia_cache/`)
- Test: `backend/tests/performance/infrastructure/etl/leaguepedia/test_stats.py`

**Interfaces:**
- Consumes: `CargoClient.query(tables, fields, *, where, order_by, join_on) -> list[dict]` (já pagina e repete em "ratelimited").
- Produces: `fetch_scoreboards(client, cache_dir: Path, league: str, year: int) -> list[dict]` — acha os torneios da liga no ano (`Tournaments`: liga em `LEAGUES[league]`, ano, nível principal, sem qualificatória) e busca `ScoreboardPlayers` junto com `ScoreboardGames` desses torneios; cada consulta fica em `cache_dir/<sha1 dos parâmetros>.json`.

- [ ] **Step 1: Write the failing tests**

```python
def test_second_fetch_reads_the_cache_and_asks_nothing(tmp_path):
    client = _FakeCargo(tournaments=["LPL/2024 Season/Spring Season"], rows=_game("G1"))
    first = fetch_scoreboards(client, tmp_path, "LPL", 2024)
    second = fetch_scoreboards(_FailingCargo(), tmp_path, "LPL", 2024)
    assert first == second and len(first) == 10

def test_lcs_2025_asks_for_lta_north(tmp_path):
    client = _FakeCargo(tournaments=[], rows=[])
    fetch_scoreboards(client, tmp_path, "LCS", 2025)
    assert "LTA North" in client.wheres[0]
```

- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Implement.** Write the cache file only after a query returns whole (no partial files). The exact `Tournaments` filter is the builder's call; check it against real counts in Task 7.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** — `feat(etl): fetch Leaguepedia scoreboards with a disk cache`.

### Task 4: Script `etl_leaguepedia_stats`

**Files:**
- Create: `backend/scripts/etl_leaguepedia_stats/__init__.py`, `__main__.py`
- Test: `backend/tests/scripts/test_etl_leaguepedia_stats.py`

**Interfaces:**
- Consumes: Tasks 1–3.
- Produces: `run(session, client, cache_dir: Path, leagues: list[str], years: list[int]) -> StatsReport`, where `StatsReport` has `rows: dict[tuple[str, int], int]`, `dropped: dict[tuple[str, int], int]`, `short_seasons: int`, `load: LoadReport`. Raises `TooManyDropped(league, year, share)` above `MAX_DROPPED`, before writing anything. CLI: `python -m scripts.etl_leaguepedia_stats --all` (all five leagues, 2023–2025) or `--league X --years 2024`; prints the report and commits.

- [ ] **Step 1: Write the failing tests** (`@pytest.mark.db`)

```python
def test_run_loads_one_annual_season_per_league(db_session, tmp_path):
    report = run(db_session, _FakeCargo(rows=_games(6)), tmp_path, ["LPL"], [2024])
    assert db_session.scalars(select(Season.split_name)).all() == ["Ano"]
    assert report.rows[("LPL", 2024)] == 60

def test_rerun_changes_nothing_and_keeps_ids(db_session, tmp_path):
    run(db_session, _FakeCargo(rows=_games(6)), tmp_path, ["LPL"], [2024])
    ids = set(db_session.scalars(select(PlayerSeasonProfile.id)))
    run(db_session, _FakeCargo(rows=_games(6)), tmp_path, ["LPL"], [2024])
    assert set(db_session.scalars(select(PlayerSeasonProfile.id))) == ids

def test_too_many_dropped_rows_stop_before_writing(db_session, tmp_path):
    rows = _games(6); [r.update(VisionScore="") for r in rows[:5]]
    with pytest.raises(TooManyDropped):
        run(db_session, _FakeCargo(rows=rows), tmp_path, ["LPL"], [2024])
    assert db_session.scalar(select(func.count()).select_from(PlayerSeasonProfile)) == 0
```

Fixtures `_FakeCargo` and `_games` come from Task 2/3's test module (import them or move them to a shared `conftest`).

- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Implement** with `OracleElixirLoader(..., source=DataSource.LEAGUEPEDIA)`, `aggregate`, `keep_full_seasons`.
- [ ] **Step 4: Run** the new file and `tests/performance/infrastructure/etl/` → PASS. `ruff check .` clean.
- [ ] **Step 5: Commit** — `feat(etl): import real stats from Leaguepedia scoreboards`.

### Task 5: Bio, prêmios e colocação para a temporada anual

**Files:**
- Modify: `backend/src/performance/infrastructure/etl/leaguepedia/service.py` (bio)
- Modify: `backend/src/performance/infrastructure/etl/leaguepedia/awards_parser.py`, `awards_service.py`, `awards_loader.py`
- Test: `backend/tests/performance/infrastructure/etl/leaguepedia/test_service.py`, `test_awards_parser.py`, `test_awards_service.py`, `test_awards_loader.py`

**Interfaces:**
- Consumes: `LEAGUES`, `ANNUAL_SPLIT` (Task 2); `external_identity` rows with `source=LEAGUEPEDIA`, `entity_type="player"`, `external_id=Link` (Task 4).
- Produces: bio resolves a player's page from his `LEAGUEPEDIA` external id before the handle lookup. `match_tournament_to_season` accepts any split when the season's split is `ANNUAL_SPLIT`, and matches the league by any name in `LEAGUES[league]`. The awards service's Cargo clauses use the same names. `update_team_standing` keeps the best (smallest) placing: writes when the stored value is NULL or larger.

- [ ] **Step 1: Write the failing tests**

```python
def test_annual_season_takes_any_split_and_lta_names():
    lookup = {("LCS", 2025, "Ano"): 7, ("LCK", 2024, "Ano"): 8}
    assert match_tournament_to_season("LTA North 2025 Split 3 Playoffs", lookup) == 7
    assert match_tournament_to_season("LCK 2024 Summer Playoffs", lookup) == 8
    assert match_tournament_to_season("LCK 2024 Spring Playoffs", {("LCK", 2024, "Spring"): 1}) == 1  # split ainda casa quando não é anual

def test_standing_keeps_the_best_placing_of_the_year(db_session):
    # time com final_standing 3 (Spring); Summer traz 1 e depois 4
    loader.update_team_standing(team_id, season_id, 1)
    loader.update_team_standing(team_id, season_id, 4)
    assert _standing(db_session) == 1

def test_bio_uses_the_page_saved_by_the_stats_import():
    # player "Envy" com external_identity LEAGUEPEDIA "Envy (Bruno Farias)" → busca essa página, não a do redirect
```

Replace `test_loader_never_overwrites_an_existing_final_standing` with the best-placing rule (the old rule protected the seed's values; the real database has none).

- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `tests/performance/infrastructure/etl/leaguepedia/` and `tests/scripts/test_etl_leaguepedia_*` → PASS.
- [ ] **Step 5: Commit** — `feat(etl): bio, awards and standings follow the annual season`.

### Task 6: Comando `build_real_db`

**Files:**
- Create: `backend/scripts/build_real_db/__init__.py`, `__main__.py`
- Modify: `CLAUDE.md` (Comandos: `python -m scripts.build_real_db` monta o banco do site; o seed é para os testes)
- Test: `backend/tests/scripts/test_build_real_db.py`

**Interfaces:**
- Consumes: `scripts.etl_leaguepedia_stats.run`, `scripts.etl_leaguepedia_bio.__main__.main`, `scripts.etl_leaguepedia_awards.__main__.main`, `scripts.recompute_card_overalls.__main__.run(session, None, version=2)`, `scripts.recompute_ratings.__main__.run(session, None, version=2)`.
- Produces: `build(session, client, cache_dir) -> None`; raises `DatabaseNotEmpty` when `players` has any row. CLI uses `DATABASE_URL` and prints each step's report.

- [ ] **Step 1: Write the failing test**

```python
def test_build_refuses_a_database_with_players(db_session, tmp_path):
    db_session.add(Player(handle="x", primary_role=Role.MID)); db_session.flush()
    with pytest.raises(DatabaseNotEmpty):
        build(db_session, _FakeCargo(rows=[]), tmp_path)
```

- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Implement** — order: stats (five leagues, 2023–2025), bio `--all`, awards `--all`, card overalls, team overalls; commit after each step so a later failure keeps the earlier work.
- [ ] **Step 4: Run** the file → PASS; full backend suite on `ff15_test2` → PASS.
- [ ] **Step 5: Commit** — `feat: build the site database from real data`.

### Task 7: Montar `ff15_real` e comparar

No code; the controller runs it and reports.

- [ ] **Step 1:** `docker exec ff15-db-1 createdb -U ff15 ff15_real`; `cd backend; DATABASE_URL=...ff15_real alembic upgrade head`.
- [ ] **Step 2:** `DATABASE_URL=...ff15_real .venv/Scripts/python.exe -m scripts.build_real_db` (background, long). Expected: exits 0.
- [ ] **Step 3: Check the spec's criteria** with SQL on `ff15_real`: no player season with source other than `LEAGUEPEDIA`; no `lower(handle)` repeated; rows per league and year within 5% of LCK 2023: 4.880, LEC 2024: 2.940, LCS 2023: 2.640, CBLOL 2024: 2.630; LPL rows = 10 × games − dropped; every LPL team with ≥5 players per year.
- [ ] **Step 4: Comparison** — top 20 overalls in `ff15` vs `ff15_real`, and cards per tier (`frontend/lib/tiers.ts` ranges) in each. If more than half of the real cards fall in one tier, stop and tell the user.
- [ ] **Step 5:** Show the user the comparison and ask to swap. Swap only on their yes: rename `ff15` to `ff15_seed_backup`, rename `ff15_real` to `ff15` (the API on :8000 must be stopped by the user first, since it holds connections).

### Task 8: Texto do site

**Files:**
- Modify: `frontend/app/sobre/page.tsx`, `frontend/app/faq/page.tsx`, `frontend/app/page.tsx`
- Test: `frontend/tests/components/copy.test.mjs`

- [ ] **Step 1: Failing test** — in `copy.test.mjs`: no page under `frontend/app` contains "estimad".
- [ ] **Step 2: Run** `npm test` in `frontend/` → FAIL on `/sobre`.
- [ ] **Step 3:** `/sobre`: "As estatísticas de cada temporada vêm das partidas oficiais, pelas súmulas do Leaguepedia." `/faq`: same fact wherever it says the numbers are estimated. Home: the three fixed cards (Faker, Chovy, Caps) get `player_season_id` and `overall` from `ff15_real` (Task 7), season 2024 kept if present.
- [ ] **Step 4:** `npm test`, `npx tsc --noEmit`, `npm run lint` → pass.
- [ ] **Step 5: Commit** — `docs(site): stats now come from official games`.
