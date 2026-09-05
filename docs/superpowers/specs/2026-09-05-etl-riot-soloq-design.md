# Sub-projeto E2 — ETL Riot API (solo queue)

**Status:** design aprovado, pronto pro plano.
**Data:** 2026-09-05.
**Contexto:** segunda fatia do sub-projeto E (ingestão real). E1 trouxe pro play
via Oracle's Elixir. E2 traz o sinal **solo queue** (rank/LP + pool de
campeões por mastery) via Riot API — sinal distinto e não-fundível com o pro,
per o design original (`SoloQSnapshot` vs `PlayerSeasonProfile`).

## 1. Objetivo

`python -m scripts.etl_riot_soloq --all` (ou `--player-id N`) consulta a Riot
API pros jogadores que uma **fonte de identidade** (Riot ID conhecido) sabe
resolver, e grava um snapshot datado de rank/LP + o pool de campeões por
pontos de maestria. Idempotente por dia: rodar de novo no mesmo dia atualiza
o snapshot em vez de duplicar.

**Fora de escopo E2:** `games`/`wins` reais por campeão em solo queue (exigiria
agregação de histórico de partida via Match-v5, custo de rate-limit alto —
fica de TD pra E2.x); a fonte de identidade jogador→Riot ID de verdade (isso é
E3 — Leaguepedia/Cargo tem esse dado de forma mais estável que qualquer coisa
que a gente cure à mão, já que Riot ID muda por ano/rebrand e há contas
smurf); LPL/China (servidor não coberto pela Riot API pública).

## 2. Decisões de design (travadas no brainstorm)

1. **Fonte de identidade por trás de uma porta.** `PlayerRiotIdentityRepo`
   (`Protocol`) resolve `player_id -> RiotIdentity(riot_id, platform) | None`.
   Hoje implementada por um fixture pequeno e curado à mão
   (`fixture_identity.py`); quando E3 existir, essa é a ÚNICA peça trocada —
   nada mais em E2 muda. `platform` vem por entrada da fonte (não derivado da
   nossa `Region` — resolve de vez a ambiguidade LTA S = CBLOL(br1)+LLA(la1/la2)
   e evita reinventar um mapa região→servidor que teria exceções demais).
2. **Cache de PUUID reusando `external_identity`** (a mesma tabela de E1).
   `(source=RIOT_API, external_id=puuid, entity_type="player",
   entity_id=nosso_player_id)`. 1ª resolução via Account-v1 grava; rodadas
   seguintes pulam essa chamada. Rebrand de Riot ID não é auto-detectado —
   registrado como débito (TD).
3. **Mastery-only no MVP.** `player_champion_pool_soloq.games`/`wins` ficam
   `0` (o schema já tem `server_default="0"`); só `mastery_points` é real.
   Rank/LP (o dado mais valioso pro Manager) vem completo via League-v4.
4. **Upsert por dia.** `UniqueConstraint(player_id, snapshot_date)` nova em
   `SoloQSnapshot` — rodar 2x no mesmo dia atualiza a mesma linha.
5. **`season_id` do snapshot fica NULL.** Solo queue não é season-scoped
   (é "seu rank agora"), mantém o princípio de sinal distinto do pro.
6. **`httpx` sobe de dev-dependency pra dependência real** — primeira vez que
   o projeto faz HTTP de produção (E1 foi CSV estático de propósito).

## 3. Schema — migration 0010

Nenhuma tabela nova. `SoloQSnapshot` (já existe) ganha:

```python
__table_args__ = (
    Index(...),  # já existe
    UniqueConstraint("player_id", "snapshot_date", name="uq_soloq_snapshots_player_date"),
)
```

Migration `0010_soloq_snapshot_unique.py`: rev `0010`, `down_revision='0009'`.
1 `op.create_unique_constraint`. Autogerada, revisada à mão. `alembic check`
limpo depois. `downgrade` dropa a constraint.

## 4. Módulos & camadas

```
backend/src/performance/infrastructure/etl/riot/
  __init__.py
  identity.py          # PlayerRiotIdentityRepo (Protocol), RiotIdentity (dataclass)
  fixture_identity.py  # FixtureIdentityRepo — o "hoje" da porta acima
  client.py            # RiotApiClient — HTTP + rate limit + retry (httpx)
  rate_limiter.py       # RateLimiter — puro, sem I/O (testável isolado)
  champion_map.py       # bootstrap Data Dragon -> {championId: nome}, cacheado
  service.py            # RiotSoloQService — orquestra por jogador
  loader.py             # upsert em player_soloq_snapshots + player_champion_pool_soloq
backend/data/riot/
  champion_map.json      # cache do bootstrap Data Dragon (gitignored)
backend/scripts/etl_riot_soloq/
  __init__.py
  __main__.py
```

- Domínio puro (`build_snapshot`, `build_pool` — dataclasses in, dataclasses
  out, sem `httpx` nem SQLAlchemy) fica dentro de `service.py` como funções
  livres, testáveis sem rede nem banco — mesmo padrão do `domain/etl.py` de E1
  apesar de morar em `infrastructure/` aqui (E2 não tem volume de regra de
  negócio suficiente pra justificar um módulo `domain/` próprio; se crescer,
  extrai depois).
- `RateLimiter` isolado em arquivo próprio — é a única peça 100% pura e
  100% nova (nada parecido existe no projeto ainda).

## 5. `RiotApiClient` — rotas, rate limit, resiliência

- **Roteamento duplo**: *platform* (`kr`, `na1`, `euw1`, `br1`, `la1`, `la2`,
  `vn2`, ...) pra Summoner-v4/League-v4/Champion-Mastery-v4; *regional*
  (`americas`, `europe`, `asia`, `sea`) pra Account-v1. `platform` vem da
  `RiotIdentity`; a regional é derivada de `platform` por uma tabela fixa
  pequena (ex: `na1/br1/la1/la2 -> americas`, `euw1/eun1/tr1/ru -> europe`,
  `kr/jp1 -> asia`, `oc1/sg2/th2/tw2/vn2 -> sea`).
- **Endpoints usados**: `Account-v1` (riot_id → PUUID, 1x por jogador,
  cacheado), `League-v4` by PUUID (tier/rank/LP), `Champion-Mastery-v4` by
  PUUID (pontos por campeão).
- **Rate limit**: key de dev = 20 req/1s e 100 req/2min. `RateLimiter` fixo
  conservador (ex: 1 chamada a cada 1.2s) — simples, sem token-bucket
  sofisticado; o volume de E2 (fixture pequeno) não justifica mais que isso.
  Em `429`, respeita `Retry-After` do header e tenta de novo (máx 3x).
- **Resiliência por jogador**: `404` (conta/rank não encontrado) loga e pula
  pro próximo — não aborta a rodada. `401`/`403` (key inválida/expirada)
  **aborta a rodada inteira** com mensagem clara — não adianta tentar os
  próximos jogadores se a key morreu.
- Timeouts curtos (ex: 5s) — nunca trava a rodada esperando a Riot.

## 6. Resolução de campeão

`champion_map.py::ensure_champion_map(data_dir) -> dict[int, str]`:
- Se `backend/data/riot/champion_map.json` não existe, baixa
  `https://ddragon.leagueoflegends.com/api/versions.json` (pega a versão mais
  recente) e `.../cdn/{version}/data/en_US/champion.json`, extrai
  `{key: name}` (a Data Dragon usa `key` como o `championId` numérico em
  string) e grava o cache local.
- Se existe, só lê o cache — Data Dragon não é rate-limitada (CDN estático),
  mas não precisa rebaixar toda hora; um `--refresh-champion-map` força.
- `champion_id → champions.id`: casa por `champions.name`; se o campeão não
  existir ainda na tabela (lançamento recente que a seed/E1 não cobrem),
  `get_or_create` como E1 já faz — nunca falha por campeão desconhecido.

## 7. `RiotSoloQService` + loader

```python
@dataclass(frozen=True)
class RiotIdentity:
    riot_id: str      # "gameName#tagLine"
    platform: str     # "kr", "na1", "euw1", ...

class PlayerRiotIdentityRepo(Protocol):
    def resolve(self, player_id: int) -> RiotIdentity | None: ...
    def all_known_player_ids(self) -> list[int]: ...   # pro --all

@dataclass(frozen=True)
class SnapshotDraft:
    player_id: int
    snapshot_date: date
    server_region: str
    rank_tier: str | None   # ex: "GOLD II", "CHALLENGER" — None se unranked
    lp: int | None

@dataclass(frozen=True)
class PoolEntryDraft:
    champion_name: str
    mastery_points: int

def build_snapshot(player_id, platform, league_entries, today) -> SnapshotDraft: ...
def build_pool(mastery_entries, champion_map) -> list[PoolEntryDraft]: ...

class RiotSoloQService:
    def __init__(self, identity, client, champion_map, resolver, loader) -> None: ...
    def sync_player(self, player_id: int) -> SyncOutcome: ...   # sucesso/skip/erro, nunca propaga exceção de rede
    def sync_all(self) -> SyncReport: ...                       # itera all_known_player_ids()
```

- `sync_player`: `identity.resolve` → `None` = `SKIPPED_NO_IDENTITY`.
  `resolver` (o cache de PUUID via `external_identity`, ver §2) resolve ou
  cria via Account-v1. `client.get_league_entries` + `get_champion_mastery`.
  `build_snapshot`/`build_pool` (puro). `loader.upsert(...)` (não commita).
  Qualquer `HTTPStatusError` 404 → `SKIPPED_NOT_FOUND`; 401/403 propaga (pra
  `sync_all` abortar rápido); outros erros → `SKIPPED_ERROR` com o motivo.
- `loader.upsert`: `INSERT ... ON CONFLICT (player_id, snapshot_date) DO
  UPDATE` (mesmo padrão `pg_insert(...).on_conflict_do_update` de
  `SqlAlchemyOverallCacheRepo`); ao atualizar um snapshot existente, apaga o
  `player_champion_pool_soloq` antigo daquele snapshot e reinsere (mesma
  lógica de "delete + re-insert" do `OracleElixirLoader`).

## 8. CLI — `python -m scripts.etl_riot_soloq`

```
--player-id N     # repetível; sincroniza só esses
--all             # sincroniza todo player_id que a fonte de identidade resolve
--refresh-champion-map   # força rebaixar o champion.json da Data Dragon
```

Sem flag de escopo → erro pedindo `--player-id` ou `--all` explicitamente
(evita rodar "nada" silenciosamente). Imprime por jogador: sincronizado /
pulado (com motivo) / erro. Se um 401/403 aborta a rodada, imprime quantos
já foram sincronizados antes de abortar e sai com código != 0.

## 9. Config

`Settings.riot_api_key: str | None = None` (pydantic-settings, variável de
ambiente `RIOT_API_KEY`, nunca commitada). Se `None` no momento de rodar a
ETL, falha imediatamente com mensagem clara (não silenciosamente 401 em todo
jogador).

## 10. Débito técnico que E2 registra

- **TD-E2-1** — `games`/`wins` de `player_champion_pool_soloq` ficam `0` no
  MVP (só mastery). Fix: agregação via Match-v5 sobre uma janela de partidas
  recentes — custo de rate-limit alto, fazer só quando o volume de jogadores
  via E3 justificar.
- **TD-E2-2** — cache de PUUID em `external_identity` não detecta rebrand de
  Riot ID. Fix: comparar o `riot_id` atual da fonte de identidade contra o
  que gerou o cache; se divergir, re-resolver. Por ora, apagar a linha
  manualmente força.
- **TD-E2-3** — LPL/China inalcançável pela Riot API pública (limitação da
  própria Riot, não nossa). Documentar, não tem fix.
- **TD-E2-4** — fonte de identidade real (E3) pode devolver múltiplas contas
  por jogador (main + smurfs); a porta hoje resolve 1:1 (`resolve` devolve no
  máx 1 `RiotIdentity`). Se isso importar, vira `list[RiotIdentity]` — não
  quebra a forma da porta, só o retorno.

## 11. Testes

| Alvo | Marker | Cobre |
|---|---|---|
| `RateLimiter` | — | espaça chamadas no intervalo mínimo; não dorme se já passou tempo suficiente |
| `RiotApiClient` | — | `httpx.MockTransport`: roteamento platform/regional correto, retry em 429 respeitando `Retry-After`, propaga 401/403, trata 404 como "não encontrado" |
| `build_snapshot` / `build_pool` | — | puro: mapeia resposta da liga/mastery pros drafts; unranked → `rank_tier=None`; campeão fora do `champion_map` ainda gera entrada (nome bruto) |
| `champion_map.ensure_champion_map` | — | usa cache se existe; baixa e grava se não (mock do transporte HTTP) |
| `RiotSoloQService.sync_player` | `db` | identidade ausente → skip; PUUID cacheado não chama Account-v1 de novo; 404 → skip; 401 propaga |
| `loader.upsert` | `db` | insere; roda de novo no mesmo dia → mesma linha atualizada, sem duplicata (prova a `UniqueConstraint`) |
| `scripts.etl_riot_soloq` | `db` | `--all` sobre fixture; sem flag → erro; `--player-id` sincroniza só o pedido |
| `test_migrations` | `db` | constraint nova presente (via inspeção de `UniqueConstraint`) |

Meta: +~20 testes.

## 12. Global Constraints (pro plano)

- Python 3.12, SQLAlchemy 2.0. `RateLimiter` e `build_snapshot`/`build_pool`
  não importam `httpx` nem SQLAlchemy.
- `httpx` como dependência real (não só dev) em `pyproject.toml`.
- `RiotApiClient` nunca lança em 404 (retorna `None`/vazio); lança em
  401/403 (propositalmente, pra abortar rápido); retry só em 429.
- `RiotSoloQService`/`loader` nunca commitam — o entrypoint commita.
- `external_identity` reusado pro cache de PUUID — nenhuma tabela de mapeamento
  nova.
- `RIOT_API_KEY` só via `Settings`/env — nunca hardcoded, nunca logado.
- Sem alterar nada de E1/M1/M2/M3.
- Testes com rede: sempre mockados (`httpx.MockTransport`). Nenhum teste faz
  chamada real à Riot API ou à Data Dragon.

## 13. Passos manuais do usuário

1. `cd backend && alembic upgrade head` (aplica 0010).
2. Gerar uma dev key em developer.riotgames.com (expira 24h — repetir quando
   for usar de novo) e setar `RIOT_API_KEY` no `.env`.
3. Editar `fixture_identity.py` com os `player_id`s + Riot ID que quiser
   testar (precisa bater com um `players.id` já existente no banco — do seed
   ou de E1).
4. `python -m scripts.etl_riot_soloq --all`.
