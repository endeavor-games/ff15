# Sub-projeto M2 — Run + Draft (Modo Manager)

**Status:** design aprovado, pronto pro plano.
**Data:** 2026-09-04.
**Épico:** Modo Manager (M1 overall por carta ✅ → **M2 run + draft** → M3 liga da run → M4 frontend).

## 1. Objetivo

O jogador começa uma "run", monta um elenco de 5 cartas (uma por role) abrindo
pacotes e escolhendo, com 3 re-rolls de orçamento. A run e o elenco ficam
persistidos. Não simula liga nenhuma (isso é M3) — M2 entrega o loop de draft
inteiro e o estado persistido que M3 vai consumir.

Entregável: `POST /runs` cria uma run pronta pra draftar; `GET /runs/{id}`
mostra os 5 pacotes / picks; `POST /runs/{id}/slots/{role}/pick` e `.../reroll`
tocam o draft; quando os 5 slots têm pick, a run vira `ROSTER_LOCKED`.

**Fora de escopo M2:** sorteio de adversários, simulação de liga, materializar o
elenco num `team_season` (tudo M3); login / multi-usuário; undo de pick.

## 2. Decisões de design (travadas no brainstorm)

1. **Novo bounded context `manager`.** O "run" é um agregado novo. Depende de
   `rating` (o overall congelado da carta, M1), `roster`/`performance` (dados de
   jogador pra hidratar as cartas). `src/manager/{domain,application,infrastructure}`.
2. **1 carta por `player_season`.** Faker-2023, Faker-2024, Faker-2025 são
   cartas distintas (stats do ano). Pool = só `player_seasons` **com** linha em
   `player_season_overall`.
3. **Pacote por role, pick 1, ordem livre.** O jogador vê os 5 pacotes e escolhe
   qual role draftar quando quiser (sem ponteiro `current_role`). Cada pacote =
   3 cartas daquele role.
4. **3 re-rolls, orçamento global.** `manager_runs.rerolls_remaining` começa 3.
   Um re-roll gasta 1 do orçamento e troca o pacote de **um** role aberto
   (incrementa `manager_run_slots.reroll_count` daquele role).
5. **Pacote determinístico, não persistido.** O pacote de um role é função pura
   de `(run.seed, role, slot.reroll_count)`. `GET /runs/{id}` regenera os pacotes
   dos slots abertos toda vez. Nenhuma tabela de "pacote".
6. **Dedup por role (opção 3).** Dentro da sequência de pacotes de um role
   (pacote 0, depois re-rolls 1, 2, …), um `Player.id` já oferecido não reaparece
   — nem entre pacotes, nem dentro do mesmo pacote (duas `player_seasons` do mesmo
   jogador nunca saem juntas).
   Roles diferentes são independentes (um mesmo jogador *poderia* sair no pacote
   de MID e no de ADC se tiver `player_seasons` nas duas roles — raro, permitido).
7. **`POST /runs` abandona a run ativa.** Se existe uma run `DRAFTING`, ela vira
   `ABANDONED` e uma nova é criada. Sem 409, sem `DELETE` obrigatório. Runs
   passadas ficam no banco (`GET /runs` lista).
8. **Sorteio uniforme.** As 3 cartas do pacote são uniformes sobre o pool do role
   (menos as já-vistas). Faixas de raridade por overall ficam pra depois
   (**TD-M2-1**).

## 3. Schema — migration 0007

### `manager_runs`
| Coluna | Tipo | Nota |
|---|---|---|
| `id` | Integer PK | |
| `seed` | BigInteger, NOT NULL | dado pelo cliente ou gerado |
| `status` | String(16), NOT NULL | `DRAFTING` \| `ROSTER_LOCKED` \| `ABANDONED` (String, não enum — poucos estados, evolui sem migration) |
| `rerolls_remaining` | SmallInteger, NOT NULL | começa 3 |
| `created_at` | DateTime(tz), server_default now | |

### `manager_run_slots`
| Coluna | Tipo | Nota |
|---|---|---|
| `run_id` | Integer, FK `manager_runs.id` `ON DELETE CASCADE` | |
| `role` | `role_enum` (compartilhado, `src.shared_kernel.sql_types.role_enum`) | |
| `reroll_count` | SmallInteger, NOT NULL, server_default `0` | quantas vezes o pacote deste role foi re-rolado |
| `picked_player_season_id` | Integer, FK `player_seasons.id`, nullable | NULL = slot aberto |

PK composta `(run_id, role)`. 5 linhas criadas junto com a run (uma por `Role`).

- Migration `0007_manager_run.py`: rev `0007`, `down_revision = '0006'`. 2 `create_table`, sem enum novo (reusa `role_enum` já materializado pela 0001 — declarar `postgresql.ENUM(..., name='role_type', create_type=False)` e **não** chamar `.create()`). Autogerada de `Base.metadata`, revisada à mão. `alembic check` limpo depois. `downgrade` dropa as 2 tabelas (slots primeiro).
- Constraints nomeadas via `op.f(...)` (segue a `NAMING_CONVENTION`).
- Bumps: `conftest.py::_ALL_TABLES` (+`manager_run_slots`, +`manager_runs` — slots antes por FK, mas `CASCADE` cobre); `test_migrations.py::EXPECTED_TABLES`; `README.md` (20 → 22 tabelas); `CLAUDE.md`.

## 4. `DraftMachine` — domínio puro

```python
# src/manager/domain/draft.py
from __future__ import annotations
from dataclasses import dataclass

import numpy as np
from src.shared_kernel.value_objects import Role


@dataclass(frozen=True)
class PoolCard:
    player_season_id: int
    player_id: int
    overall: float


def draft_pack(
    seed: int, role: Role, reroll_count: int, pool: list[PoolCard]
) -> list[int]:
    """As 3 (ou menos) player_season_ids do pacote atual de `role`.

    Determinístico: regenera os pacotes 0..reroll_count em sequência, cada um
    sorteando 3 cartas uniformes de `pool` MENOS os player_id já oferecidos nos
    pacotes anteriores deste role. Dedup por player_id **dentro do pacote e
    entre pacotes** — sorteia uma carta por vez e filtra as demais player_seasons
    do mesmo jogador. Retorna o pacote reroll_count. Pool com < 3 cartas
    não-vistas -> devolve o que sobrou.
    """
    rng = np.random.default_rng(_seed_for(seed, role))
    ordered = sorted(pool, key=lambda c: c.player_season_id)   # ordem estável
    seen_players: set[int] = set()
    pack: list[PoolCard] = []
    for _ in range(reroll_count + 1):
        available = [c for c in ordered if c.player_id not in seen_players]
        pack = []
        picked_players: set[int] = set()
        while available and len(pack) < 3:
            chosen = available[int(rng.choice(len(available)))]
            pack.append(chosen)
            picked_players.add(chosen.player_id)
            available = [c for c in available if c.player_id not in picked_players]
        seen_players.update(picked_players)
    return [c.player_season_id for c in pack]


def _seed_for(seed: int, role: Role) -> int:
    # hash estável (não o hash() do Python, que é salgado por processo)
    import hashlib
    h = hashlib.sha256(f"{seed}:{role.value}".encode()).digest()
    return int.from_bytes(h[:8], "big")
```

- Sem I/O, sem SQLAlchemy. `pool` vem do `CardPoolRepo` (application).
- Determinismo é a propriedade que os testes travam: `draft_pack(s, r, k, pool)` idêntico entre chamadas/processos.
- `reroll_count` alto com pool pequeno pode esvaziar `available` — devolve `[]` ou lista curta; o service lida (pacote pode ter < 3 cartas).

## 5. `Card` — payload hidratado

```python
@dataclass(frozen=True)
class Card:
    player_season_id: int
    handle: str
    role: Role
    overall: float
    cohort_size: int
    team_name: str
    season_year: int
    season_split: str
    region_code: str
```

Join (no `SqlAlchemyCardPoolRepo`): `player_seasons` → `players` (handle) ·
`player_seasons` → `team_seasons` → `teams` (team_name) · `teams` → `regions`
(region_code) · `team_seasons` → `seasons` (year, split_name) · `player_seasons`
→ `player_season_overall` (overall, cohort_size) — **INNER JOIN** nessa última
(sem overall, não é carta).

## 6. `manager/application`

### `ports.py`
```python
@runtime_checkable
class CardPoolRepo(Protocol):
    def pool_for_role(self, role: Role) -> list[PoolCard]: ...
    def cards_by_ids(self, player_season_ids: list[int]) -> dict[int, Card]: ...

@runtime_checkable
class RunRepo(Protocol):
    def active_drafting(self) -> ManagerRun | None: ...
    def create(self, seed: int) -> ManagerRun: ...           # cria run + 5 slots, retorna a run com slots
    def get(self, run_id: int) -> ManagerRun | None: ...     # com slots
    def list_all(self) -> list[ManagerRun]: ...
    def save(self, run: ManagerRun) -> None: ...             # flush das mudanças (status, rerolls, slots)
```

### `run_service.py`
```python
class RunNotFound(Exception): ...
class RunNotDrafting(Exception): ...          # 409
class SlotAlreadyPicked(Exception): ...       # 409
class NoRerollsLeft(Exception): ...           # 409
class CardNotInPack(Exception): ...           # 422

@dataclass(frozen=True)
class SlotView:
    role: Role
    picked: Card | None
    pack: list[Card] | None      # preenchido só quando picked is None

@dataclass(frozen=True)
class RunView:
    id: int
    seed: int
    status: str
    rerolls_remaining: int
    slots: list[SlotView]        # sempre 5, ordem ROLES (TOP,JGL,MID,ADC,SUP)

@dataclass(frozen=True)
class RunSummary:
    id: int
    seed: int
    status: str
    created_at: datetime

class RunService:
    def __init__(self, runs: RunRepo, pool: CardPoolRepo) -> None: ...

    def start_run(self, seed: int | None) -> RunView
        # active = runs.active_drafting(); if active: active.status = "ABANDONED"; runs.save(active)
        # _MASK63 = 0x7FFFFFFFFFFFFFFF  (seed cabe num BIGINT com sinal)
        # seed = seed if seed is not None else int.from_bytes(os.urandom(8), "big") & _MASK63
        # run = runs.create(seed); return self._view(run)

    def get_run(self, run_id) -> RunView            # RunNotFound
    def pick(self, run_id, role, player_season_id) -> RunView
        # run = get; status == DRAFTING senão RunNotDrafting
        # slot = run.slot(role); slot.picked_player_season_id is None senão SlotAlreadyPicked
        # pack_ids = draft_pack(run.seed, role, slot.reroll_count, pool.pool_for_role(role))
        # player_season_id in pack_ids senão CardNotInPack
        # slot.picked_player_season_id = player_season_id
        # if all(s.picked_player_season_id for s in run.slots): run.status = "ROSTER_LOCKED"
        # runs.save(run); return view
    def reroll(self, run_id, role) -> RunView
        # run DRAFTING; slot aberto senão SlotAlreadyPicked; run.rerolls_remaining > 0 senão NoRerollsLeft
        # slot.reroll_count += 1; run.rerolls_remaining -= 1; runs.save(run); return view
    def list_runs(self) -> list[RunSummary]

    def _view(self, run) -> RunView
        # pra cada slot: se picked -> Card via pool.cards_by_ids([picked]); senão
        #   draft_pack(...) -> ids -> pool.cards_by_ids(ids) -> pack
        # (batch: junta todos os ids necessários, 1 chamada cards_by_ids)
```

`_view` monta o pacote de cada slot aberto na hora — nada de pacote persistido.
Batch: colher todos os `player_season_id` (picks + packs) e chamar
`cards_by_ids` uma vez.

## 7. Endpoints — `interfaces/api/routers/manager.py`

| Método | Rota | Body | Retorna | Erros |
|---|---|---|---|---|
| `POST` | `/runs` | `{seed?: int}` (int ≥ 0, `< 2**63`) | `RunView` | — |
| `GET` | `/runs/{run_id}` | — | `RunView` | 404 |
| `GET` | `/runs` | — | `list[RunSummary]` | — |
| `POST` | `/runs/{run_id}/slots/{role}/pick` | `{player_season_id: int}` | `RunView` | 404, 409, 422 |
| `POST` | `/runs/{run_id}/slots/{role}/reroll` | — | `RunView` | 404, 409 |

- `role` no path é o valor do enum (`TOP|JUNGLE|MID|ADC|SUPPORT`); FastAPI valida via `Role` type ou um `Enum` path param → valor inválido = 422 automático.
- `RunNotFound` → 404; `RunNotDrafting`/`SlotAlreadyPicked`/`NoRerollsLeft` → 409; `CardNotInPack` → 422. `raise HTTPException(...) from None`.
- `seed` no body: `Field(default=None, ge=0, lt=2**63)` (mesmo contrato de `/leagues`).
- Registrar o router em `interfaces/api/main.py` (`app.include_router(manager.router)`).
- DTOs pydantic espelham `RunView`/`SlotView`/`Card`/`RunSummary` (`role` e `status` como `str`).

## 8. Débito técnico

- **TD-13** (`naming_convention` `uq` `column_0_name`): M2 **não força** — `manager_run_slots` tem PK composta (`pk_` convention cobre), zero `uq_` composto. Nomear constraints via `op.f(...)` na 0007 e seguir. TD-13 continua aberto pro primeiro `uq_` composto (talvez M3).
- **TD-M2-1** (novo, ⚪ cosmético/futuro): `DraftMachine.draft_pack` sorteia uniforme sobre o pool do role. Melhorar pra faixas de raridade (comum <75 / raro 75-85 / lendário >85, com pesos) pra dar progressão de "abrir pacote". **Onde:** `src/manager/domain/draft.py`. **Origem:** M2, brainstorm.
- Nenhum outro TD novo esperado (sem fonte externa, sem HTTP no domínio, matemática nova só no `DraftMachine` testado).

## 9. Global Constraints (pro plano)

- Python 3.12, SQLAlchemy 2.0 declarativo (`Mapped[...]`, `mapped_column`, `from __future__ import annotations`).
- `manager/domain/draft.py` **não importa** SQLAlchemy nem FastAPI — só stdlib + numpy + `Role`.
- Models são a fonte de verdade; migration `0007` autogerada e revisada; `alembic check` limpo depois.
- `role_enum` reusado, nunca re-criado (`create_type=False`, sem `.create()`).
- `status` como `String(16)`, não enum PG.
- `seed` gerado é mascarado a 63 bits (`& 0x7FFFFFFFFFFFFFFF`) pra caber no BIGINT com sinal; `seed` do cliente é `Field(ge=0, lt=2**63)`.
- `DraftMachine.draft_pack` é **puro e determinístico** — mesma `(seed, role, reroll_count, pool)` → mesma saída, entre processos (hash estável, não `hash()`).
- Pacote nunca é persistido — `get_run` regenera.
- `RunService` nunca commita — o `get_session`/router commita (padrão do projeto). `RunRepo.save` faz `flush`, não `commit`.
- `POST /runs` abandona a run `DRAFTING` ativa antes de criar.
- Endpoints novos: `raise HTTPException(...) from None`.
- `env.py` ganha `import src.manager.domain.entities`.
- Não quebrar nada existente. Testes com Postgres: `@pytest.mark.db`.

## 10. Testes (resumo — detalhe no plano)

`DraftMachine` (puro): determinismo entre chamadas; 3 distintas; dedup por role
(carta de pacote `k-1` fora do pacote `k`); pool < 3 não-vistas; roles
independentes. `RunService` (`db`): `start_run` cria run+5 slots e abandona a
anterior; `get_run` hidrata pacotes/picks + 404; `pick` válido/ inválido/ 5º→lock;
`reroll` decrementa orçamento + troca pacote + erros. Router (`db`): smoke dos 5
endpoints + 404/409/422. `test_migrations`: 2 tabelas novas. Meta +~20.

## 11. Passos manuais do usuário

1. `cd backend && alembic upgrade head` (aplica 0007).
2. Draft precisa de cartas avaliadas — garantir `python -m scripts.seed && python -m scripts.recompute_ratings && python -m scripts.recompute_card_overalls` antes.
3. `POST /runs` → draftar via os endpoints.
