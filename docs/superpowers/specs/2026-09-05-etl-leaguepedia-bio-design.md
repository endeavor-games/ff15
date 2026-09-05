# E3a — ETL Leaguepedia/Cargo (bio de jogador) — Design

**Data:** 2026-09-05
**Status:** aprovado (brainstorm), pendente review da spec
**Contexto:** `performance` bounded context, `src/performance/infrastructure/etl/leaguepedia/`
**Fatia:** E3a de E3. E3b (prêmios individuais + colocação de playoff) é spec própria, depois, projetada junto do Rating v2.

## Objetivo

Preencher a bio dos `players` que o E1 (Oracle's Elixir) já criou — `country`,
`home_region_id` (região de **origem**, não de competição), `birth_year`,
`real_name` — a partir da tabela Cargo `Players` do Leaguepedia. Só `UPDATE`,
nunca cria player. Idempotente.

Destrava **TD-24** (bio NULL pós-E1) e **TD-2** (nacionalidade espúria no
chemistry — o fix de 1 linha do `ChemistryCalculator` entra como tarefa aqui).

## Decisões travadas no brainstorm

1. **Identidade E3a → player interno:** auto-match por `handle` contra
   `PlayerRedirects.AllName` do Leaguepedia (resolve aliases/nomes antigos →
   página canônica `OverviewPage`), case-insensitive. Um arquivo de override
   **commitado** (`overrides.json`, `player_id`/`handle` → `OverviewPage`)
   cobre colisões e sobras. Não-casados saem num relatório, exit 0.
2. **Campos:** `country`, `home_region_id`, `birth_year`, `real_name`.
   Leaguepedia é fonte de verdade — **sobrescreve os 4 sempre**, idempotente.
3. **`home_region_id`:** derivado de `Players.Country` (nacionalidade) via
   `COUNTRY_TO_REGION` mantido à mão (produz só os 7 códigos que já existem:
   KR/CN/EU/NA/SA/AP/VN). País fora do mapa → `home_region_id` fica **NULL**
   + entra no relatório `no_region`. Não bloqueia os outros 3 campos.
4. **Cliente HTTP:** promover `etl/riot/rate_limiter.py` → `etl/rate_limiter.py`
   (compartilhado; E2 passa a importar de lá). `CargoClient` novo e dedicado
   em `etl/leaguepedia/` reusa o `RateLimiter`.
5. **Sem migration.** Só `UPDATE players` + linhas em `external_identity`
   (`source=LEAGUEPEDIA`). Sem `Settings` novo (Cargo não tem auth).
6. **Escopo `--all`:** todo `players` (todos vieram do E1). Targeted:
   `--player-id` (repetível), `--handle` (repetível).

## Estrutura de arquivos

### Refactor prévio (1 tarefa, 1 commit)

- **Move:** `src/performance/infrastructure/etl/riot/rate_limiter.py` →
  `src/performance/infrastructure/etl/rate_limiter.py`
- **Edita imports (de `...etl.riot.rate_limiter` para `...etl.rate_limiter`):**
  - `src/performance/infrastructure/etl/riot/client.py`
  - `tests/performance/infrastructure/etl/riot/test_client.py`
  - `tests/performance/infrastructure/etl/riot/test_rate_limiter.py` →
    move junto para `tests/performance/infrastructure/etl/test_rate_limiter.py`
- Resolve parte do TD-E2-6.

### Módulos novos — `src/performance/infrastructure/etl/leaguepedia/`

| Arquivo | Responsabilidade | Depende de |
|---|---|---|
| `__init__.py` | vazio | — |
| `cargo_client.py` | `CargoClient(*, transport=None, rate_limiter=None, timeout=10.0, sleep=time.sleep)`. Métodos: `query(tables, fields, where=None, order_by=None) -> list[dict]` (paginação interna de 500, `maxlag=5`, resiliência 503-lag/429/5xx). `CargoApiError(Exception)`. | `httpx`, `RateLimiter` |
| `redirects.py` | `fetch_redirect_map(client: CargoClient) -> dict[str, str]` — varre `PlayerRedirects` (`AllName`, `OverviewPage`), devolve `{AllName.lower(): OverviewPage}`. Aliases que resolvem pra >1 página são omitidos (forçam override). | `CargoClient` |
| `overrides.py` | `load_overrides(path: Path \| None = None) -> dict[str, str]` — lê `overrides.json` (default: ao lado do módulo). Chaves são `str(player_id)` **ou** `handle` (case-insensitive, normalizado pra lower). | stdlib |
| `overrides.json` | `{}` inicial. Commitado. Curado à mão. | — |
| `region_map.py` | `COUNTRY_TO_REGION: dict[str, str]` (nacionalidade → código de região) + `derive_region(country: str \| None) -> str \| None`. | — |
| `bio.py` | **Puro** (sem httpx/SQLAlchemy). `BioUpdate` (frozen dataclass: `country: str\|None`, `home_region_id: int\|None`, `birth_year: int\|None`, `real_name: str\|None`). `parse_birth_year(birthdate: str \| None) -> int \| None` (aceita `YYYY-MM-DD` ou `YYYY-*` com ano 1980–2015; senão `None`). `build_bio_update(cargo_row: dict, region_id: int \| None) -> BioUpdate`. | stdlib |
| `loader.py` | `LeaguepediaBioLoader(session)`. `apply(player_id: int, bio: BioUpdate, overview_page: str) -> None` — `UPDATE players SET country, home_region_id, birth_year, real_name WHERE id=player_id`; **upsert por `(source, entity_type, entity_id)`** da linha `external_identity` `LEAGUEPEDIA` (se já existe pra esse player, atualiza `external_id` pro `overview_page` atual — cobre troca de página via override; senão insere). `flush()`, **não commita**. `region_id_for(code: str) -> int` (cache em memória de `regions.code → id`; erro duro se código não existe). | `Player`, `Region`, `ExternalIdentity`, `DataSource` |
| `service.py` | `LeaguepediaBioService(client, redirect_map, overrides, loader)`. `sync(targets: list[tuple[int, str]]) -> BioSyncReport` onde `targets` são `(player_id, handle)`. `BioSyncReport` (frozen): `matched: int`, `unmatched: list[tuple[int, str]]`, `no_region: list[tuple[int, str]]`, `merged_pages: list[tuple[str, list[int]]]`. | os módulos acima |
| `scripts/etl_leaguepedia_bio/__init__.py` + `__main__.py` | CLI `python -m scripts.etl_leaguepedia_bio`. Flags `--all` \| `--player-id` (append) \| `--handle` (append); erro se nenhuma. Carrega targets do banco, monta `CargoClient` real, `fetch_redirect_map`, `load_overrides`, roda `service.sync`, `session.commit()`, imprime o report. `raise SystemExit` **não** — unmatched/no_region são normais, exit 0. | tudo acima, `SessionLocal` |

### Fix TD-2 (1 tarefa)

- `src/simulation/domain/services.py::ChemistryCalculator._pair_score` linha ~89:
  `if p1["country"] == p2["country"]:` → `if p1["country"] is not None and p1["country"] == p2["country"]:`
  e o `elif p1["home_region_id"] == p2["home_region_id"]:` ganha o mesmo guard
  (`p1["home_region_id"] is not None and ...`).
- Re-validar `tests/simulation/test_phase_scoring_and_carryover.py` e qualquer
  teste de `ChemistryCalculator` — devem continuar passando ou ser
  conscientemente atualizados (constantes de design travadas por regressão).

### Docs

- `docs/TECH_DEBT.md`: TD-24 → Resolvidos; TD-2 → Resolvidos (com nota "fix do
  código feito no E3a"); TD-25 continua aberto (é E3b); adiciona TD-E3a-1..4.
  Backlog geral: E3 vira "E3a ✅ / E3b ⏳"; renumera.
- `CLAUDE.md`: comando novo na lista backend; nota que solo queue (E2) + bio
  (E3a) estão implementados, falta E3b (prêmios) e Leaguepedia de time.
- `README.md`: atribuição Leaguepedia CC BY-SA 3.0 (já mencionada; confirmar).

## Fluxo `LeaguepediaBioService.sync`

```
1. redirect_map já carregado (dict alias_lower -> OverviewPage)
2. Pra cada (player_id, handle) em targets:
     page = overrides.get(str(player_id)) or overrides.get(handle.lower())
            or redirect_map.get(handle.lower())
     page None  → unmatched.append((player_id, handle)); continue
     resolved[page].append(player_id)
3. rows = client.query("Players",
            "OverviewPage,Name,Country,Birthdate,Residency",
            where=f"OverviewPage IN ({lista})")   # chunk de ~50 se preciso
   by_page = {row["OverviewPage"]: row for row in rows}
4. Pra cada (page, player_ids) em resolved:
     row = by_page.get(page)
     row None → unmatched += [(pid, "<page sem linha em Players>") for pid in player_ids]; continue
     len(player_ids) > 1 → merged_pages.append((page, player_ids))   # segue, aplica em todos
     region_code = derive_region(row["Country"])
     region_id   = loader.region_id_for(region_code) if region_code else None
     bio = build_bio_update(row, region_id)
     region_code None and row["Country"] → no_region.append((pid, row["Country"])) pra cada pid
     Pra cada pid em player_ids: loader.apply(pid, bio, page); matched += 1
5. return BioSyncReport(matched, unmatched, no_region, merged_pages)
```

## CargoClient — detalhes

- **Endpoint:** `https://lol.fandom.com/api.php`
- **Params fixos:** `action=cargoquery`, `format=json`, `maxlag=5`, `limit=500`
- **Paginação:** `offset` += 500 até página < 500. Guard: máx 20 páginas/query
  (`CargoApiError` se exceder — algo errado no `where`).
- **Resposta:** `{"cargoquery": [{"title": {<campos>}}, ...]}` → achata pra
  `list[dict]` dos `title`. `{"error": {"info": ...}}` → `CargoApiError`.
- **Resiliência:** 503 + lag (ou `Retry-After`) → espera e re-tenta ≤3;
  429 → back-off por `Retry-After` ≤3; outros 5xx → 2 re-tentativas com
  back-off fixo; depois `raise_for_status()`. `RateLimiter.wait()` antes de
  cada request (default 2.0s de intervalo mínimo — Cargo é lento e pede uso
  moderado).
- **Timeout:** 10s. **Sem auth.**

## Casos de borda

| Situação | Comportamento |
|---|---|
| `Country` vazio | `country=None`, `home_region_id=None`, `no_region` |
| `Birthdate` = `""` / `2000-00-00` / `2000-01` / lixo | `parse_birth_year` → `None` |
| ano fora de 1980–2015 | `None` (provável erro de dado) |
| `Name` vazio | `real_name=None` |
| `OverviewPage` resolvido mas sem linha em `Players` | `unmatched` com nota |
| 2 players → mesma `OverviewPage` | aplica a bio nos 2; `merged_pages` avisa |
| código de região do mapa não existe em `regions` | erro duro (bug no mapa) |
| re-run | idempotente: mesmo UPDATE; `external_identity` já existe → atualiza `external_id` (no-op se igual) |
| override muda a página de um player já sincronizado | UPDATE reescreve bio da página nova; `external_identity` tem seu `external_id` atualizado (não cria 2ª linha) |
| `--handle` que não bate com nenhum player no banco | ignora, nota no report |

## Testes

- **Sem rede real.** `httpx.MockTransport` pra todo request Cargo.
- **Puros (sem I/O):** `parse_birth_year` (tabela de casos), `derive_region`,
  `build_bio_update`.
- `fetch_redirect_map`: mock de 2 páginas → testa paginação + dedup de alias
  ambíguo.
- `CargoClient`: mock de 200 multi-página, 503-lag→retry, 429→retry, erro de
  API → `CargoApiError`, guard de 20 páginas.
- `LeaguepediaBioLoader` (`@pytest.mark.db`): UPDATE dos 4 campos +
  `external_identity` + idempotência + `region_id_for` cache.
- `LeaguepediaBioService` (fakes): matched / unmatched / no_region /
  merged_pages; override tem prioridade sobre redirect; `str(player_id)` e
  `handle` ambos funcionam como chave de override.
- CLI (`@pytest.mark.db`, monkeypatch do client, fixture TRUNCATE igual E2
  Task 8): `--all` sincroniza, report impresso, exit 0 com unmatched.
- `rate_limiter` movido: `test_rate_limiter.py` no novo path continua verde.
- **Suíte inteira + `ruff check` + `alembic check`** verdes ao fim.

## TDs

**Resolve:** TD-24 (bio NULL), TD-2 (fix do código + dado real).

**Fora de escopo:** E3b (prêmios, All-Pro, colocação — schema novo);
`debut_year` (fica NULL); fusão de players duplicados (só reporta); criar
player novo; atualizar `teams`/`team_seasons`.

**Deixa aberto:**
- **TD-E3a-1** — `overrides.json` e `COUNTRY_TO_REGION` curados à mão.
- **TD-E3a-2** — match depende do `PlayerRedirects` do Leaguepedia estar completo.
- **TD-E3a-3** — `home_region_id` NULL pra país fora do mapa (Turquia, Austrália, OCE...).
- **TD-E3a-4** — `Residency` do Cargo ignorado (por design — `home_region_id` é nacionalidade).

**Dependências:** E1 precisa ter rodado. Não bloqueia Rating v2 nem M4.

## Global Constraints (pro plano)

- Python 3.12, `from __future__ import annotations`, SQLAlchemy 2.0.
- `ruff check .` limpo (config em `backend/pyproject.toml`).
- `CargoClient` + funções puras de `bio.py` nunca importam SQLAlchemy;
  `RateLimiter` e `bio.py` nunca importam httpx.
- Nenhum teste faz chamada de rede real.
- `service.py`/`loader.py` **nunca** commitam — a CLI commita.
- `external_identity` reusada, sem tabela nova, sem migration.
- Nenhuma mudança em M1/M2/M3/E1/E2 além de: mover `rate_limiter.py` (+ 2
  imports), o fix de 1 linha do `ChemistryCalculator` (TD-2), e os docs.
- Leaguepedia: fonte não-comercial, CC BY-SA 3.0, atribuição obrigatória.
