# E3b — ETL Leaguepedia/Cargo (prêmios individuais e colocação de playoffs) — Design Spec

**Data:** 2026-09-05  
**Contexto:** `performance` / `roster`  
**Escopo:** Ingestão de prêmios individuais (MVP, All-Pro, Rookie) e colocações reais de torneios/playoffs (`final_standing`) via Leaguepedia Cargo API.  
**Resolve Débitos:** **TD-25** (`team_seasons.final_standing = NULL`) e oportunamente **TD-6** (`deps.py::get_session` rollback).

---

## 1. Visão Geral e Motivação

Atualmente, os dados históricos de pro-players e times ingeridos via Oracle's Elixir (E1) não contêm prêmios individuais nem colocações finais de campeonatos:
- `team_seasons.final_standing` permanece `NULL` para dados reais (**TD-25**).
- Prêmios individuais como MVP de Split, Finals MVP e 1st/2nd/3rd All-Pro Teams não são modelados nem persistidos no banco.
- O futuro **Rating v2** necessita desses dados para aplicar bônus de premiação aos pro-players históricos (ex: Faker campeão/MVP somando bônus sobre a nota crua de stats).

O **E3b** extrai da Cargo API do Leaguepedia:
1. Prêmios individuais oficiais da tabela `IndividualAchievements`.
2. Colocações finais dos times em playoffs da tabela `TournamentResults`.
3. Popula um novo catálogo relacional e parametrizável de prêmios (`awards` e `player_awards`) e atualiza `team_seasons.final_standing`.

---

## 2. Modelo de Dados e Schema (Alembic Migration 0010)

### 2.1 Tabela `awards` (Catálogo Parametrizado)
Armazena a definição canônica de cada categoria de prêmio e seu peso base para alimentar o futuro Rating v2:

```sql
CREATE TABLE awards (
    id SERIAL PRIMARY KEY,
    code VARCHAR(32) NOT NULL UNIQUE,
    name VARCHAR(64) NOT NULL,
    default_weight NUMERIC(4, 2) NOT NULL DEFAULT 1.0,
    description TEXT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

**Seed inicial canônico inserido na migration:**
- `SPLIT_MVP`: "Split MVP" (default_weight = 10.0)
- `FINALS_MVP`: "Finals MVP" (default_weight = 8.0)
- `ALL_PRO_1ST`: "1st All-Pro Team" (default_weight = 5.0)
- `ALL_PRO_2ND`: "2nd All-Pro Team" (default_weight = 3.0)
- `ALL_PRO_3RD`: "3rd All-Pro Team" (default_weight = 1.5)
- `ROOKIE_OF_SPLIT`: "Rookie of the Split" (default_weight = 4.0)

### 2.2 Tabela `player_awards` (Premiações dos Jogadores)
Registra cada prêmio conquistado por um pro-player em uma temporada específica:

```sql
CREATE TABLE player_awards (
    id SERIAL PRIMARY KEY,
    player_id INTEGER NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    season_id INTEGER NOT NULL REFERENCES seasons(id) ON DELETE CASCADE,
    award_id INTEGER NOT NULL REFERENCES awards(id) ON DELETE RESTRICT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_player_season_award UNIQUE (player_id, season_id, award_id)
);

CREATE INDEX idx_player_awards_player ON player_awards(player_id);
CREATE INDEX idx_player_awards_season ON player_awards(season_id);
CREATE INDEX idx_player_awards_award ON player_awards(award_id);
```

### 2.3 Tabela Existente `team_seasons`
Sem DDL novo. A coluna existente `final_standing: SmallInteger | None` recebe o `UPDATE` com a colocação real de playoff (1 = Campeão, 2 = Vice, 3 = 3º, etc.).

---

## 3. Fontes de Dados e Integração com Leaguepedia Cargo API

Reusa o `CargoClient` já testado e validado em `src.performance.infrastructure.etl.leaguepedia.cargo_client`.

### 3.1 Prêmios Individuais (`IndividualAchievements`)
- **Tabela Cargo:** `IndividualAchievements`
- **Campos Consultados:** `Player`, `OverviewPage`, `Description`, `Place_Number`, `AchievementType`
- **Filtro (WHERE):** `IndividualAchievements.AchievementType = 'Award' OR IndividualAchievements.Description LIKE '%All-Pro%' OR IndividualAchievements.Description LIKE '%MVP%'`
- **Mapeador Puro (`parse_award_code`):**
  - `"Regular Season MVP"`, `"Split MVP"`, `"Player of the Split"`, `"MVP"` (em split) $\rightarrow$ `SPLIT_MVP`
  - `"Finals MVP"`, `"Playoff MVP"` $\rightarrow$ `FINALS_MVP`
  - `"1st All-Pro Team"`, `"All-Pro 1st Team"` $\rightarrow$ `ALL_PRO_1ST`
  - `"2nd All-Pro Team"`, `"All-Pro 2nd Team"` $\rightarrow$ `ALL_PRO_2ND`
  - `"3rd All-Pro Team"`, `"All-Pro 3rd Team"` $\rightarrow$ `ALL_PRO_3RD`
  - `"Rookie of the Split"`, `"Outstanding Rookie"` $\rightarrow$ `ROOKIE_OF_SPLIT`
  - Qualquer outra descrição fora do catálogo é ignorada de forma limpa.

### 3.2 Colocações de Torneio (`TournamentResults`)
- **Tabela Cargo:** `TournamentResults`
- **Campos Consultados:** `Event`, `Team`, `Place_Number`
- **Filtro:** Eventos de playoffs da season (ex: `LCK 2024 Spring Playoffs`).
- **Lógica de Place:** `Place_Number` é um inteiro positivo gerado pelo Leaguepedia representando a colocação superior do empate (ex: 3-4th $\rightarrow$ 3; 5-6th $\rightarrow$ 5), atendendo à diretriz de desempate escolhida.

---

## 4. Arquitetura de Componentes

```
backend/src/performance/infrastructure/etl/leaguepedia/
├── cargo_client.py              (existente, compartilhado)
├── redirects.py                 (existente, aliases -> OverviewPage)
├── overrides.py / overrides.json (existente, mapa manual)
├── awards_parser.py             (NOVO: funções puras parse_award_code, match_tournament_to_season)
├── awards_loader.py             (NOVO: upsert player_awards + UPDATE team_seasons)
└── awards_service.py            (NOVO: orquestração Cargo -> Parser -> Loader -> Report)

backend/scripts/
└── etl_leaguepedia_awards/      (NOVO: CLI executável)
    ├── __init__.py
    └── __main__.py
```

### 4.1 Funções Puras (`awards_parser.py`)
- `parse_award_code(description: str) -> str | None`: Converte texto arbitrário da wiki em código de prêmio canônico ou `None`.
- `is_playoff_event(event_name: str) -> bool`: Identifica se o evento do Leaguepedia refere-se aos playoffs do split.
- `match_tournament_to_season(event_or_overview: str, seasons_lookup: dict[tuple[str, int, str], int]) -> int | None`: Casa o nome do torneio com a season correspondente `(league_code, year, split_name)`.

### 4.2 Loader (`LeaguepediaAwardsLoader`)
- Opera na `Session` aberta pela CLI (nunca executa `commit()` internamente).
- `record_player_award(player_id: int, season_id: int, award_code: str) -> bool`:
  Executa upsert idempotente via `INSERT ... ON CONFLICT (player_id, season_id, award_id) DO NOTHING`.
- `update_team_standing(team_id: int, season_id: int, place_number: int) -> bool`:
  Atualiza `team_seasons.final_standing = place_number`.

### 4.3 Serviço (`LeaguepediaAwardsService`)
- Orquestra a extração:
  1. Busca prêmios na tabela `IndividualAchievements` para as seasons solicitadas.
  2. Resolve o pro-player usando `redirect_map` e `overrides`.
  3. Insere em `player_awards` via loader.
  4. Busca colocações na tabela `TournamentResults` para os playoffs das ligas.
  5. Atualiza `team_seasons.final_standing`.
- Retorna `AwardsSyncReport`:
  ```python
  @dataclass(frozen=True)
  class AwardsSyncReport:
      awards_inserted: int
      standings_updated: int
      unmatched_players: list[tuple[str, str]]
      unmatched_teams: list[tuple[str, str]]
  ```

### 4.4 CLI (`scripts/etl_leaguepedia_awards/__main__.py`)
- Uso:
  - `python -m scripts.etl_leaguepedia_awards --all`
  - `python -m scripts.etl_leaguepedia_awards --season-id 1`
  - `python -m scripts.etl_leaguepedia_awards --league LCK --year 2024`
- Abre e fecha a `SessionLocal()`, executa `commit()` transacional e imprime relatório claro no console.

---

## 5. Resolução Oportunista do TD-6

Em `backend/src/interfaces/api/deps.py`:
- Ajustar `get_session()` para adicionar `session.rollback()` no bloco `except:` antes de re-levantar a exceção:
  ```python
  def get_session() -> Generator[Session, None, None]:
      session = SessionLocal()
      try:
          yield session
      except Exception:
          session.rollback()
          raise
      finally:
          session.close()
  ```

---

## 6. Estratégia de Testes

1. **Testes Unitários:**
   - `test_awards_parser.py`: Todas as variações de nomes de prêmios e torneios com cobertura 100% (funções puras).
   - `test_awards_loader.py`: Idempotência de inserção em `player_awards` e atualização de `team_seasons.final_standing`.
   - `test_awards_service.py`: Coordenação com MockTransport de `httpx` simulando respostas reais da Cargo API.
2. **Testes de Integração:**
   - `test_etl_leaguepedia_awards.py` (`@pytest.mark.db`): Execução da CLI completa com banco de teste e cliente mockado.
   - `test_migrations.py`: Validação da migração 0010 (upgrade e downgrade limpos).
3. **Qualidade:**
   - `ruff check .` sem violações.
   - `alembic check` limpo.
