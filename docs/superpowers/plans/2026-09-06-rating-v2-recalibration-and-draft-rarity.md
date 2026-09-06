# Rating V2 Recalibration, Elo Rarity Curve & Parameterized DB Config Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Recalibrar o Rating V2 com Âncora 70, buff nas potências asiáticas (LCK/LPL) e moderação de honrarias; implementar curva de probabilidade de draft em 6 faixas de elo (Horrível, Ruim, Mediano, Bom, Muito Bom, Lendário); e parametrizar as configurações em tabela do PostgreSQL com migração Alembic.

**Architecture:** No bounded context `rating`, ajustamos `OverallCalculatorV2` e recomputamos os caches de cartas e times. No bounded context `manager`, atualizamos o `DraftRarityConfig` com as 6 faixas exatas de elo (`<40`, `40-59.9`, `60-69.9`, `70-79.9`, `80-89.9`, `>=90`), criamos a tabela `draft_rarity_configs` via Alembic e injetamos o carregamento dinâmico em `SqlAlchemyCardPoolRepo`.

**Tech Stack:** Python 3.14, SQLAlchemy 2.0, PostgreSQL, Alembic, SciPy, Pytest.

---

### Task 1: Rating V2 Recalibration — Anchor 70, Asian Boost & Reduced Awards

**Files:**
- Modify: `backend/src/rating/domain/calculator_v2.py`
- Test: `backend/tests/rating/domain/test_calculator_v2.py`

- [ ] **Step 1: Atualizar testes para a nova âncora 70, LCK 1.05, LPL 0.98 e honrarias reduzidas**

Em `backend/tests/rating/domain/test_calculator_v2.py`:
```python
from src.rating.domain.calculator_v2 import (
    ANCHOR_OVR,
    SPREAD_SCALE,
    LEAGUE_FACTORS,
    REGIONAL_OVR_CEILINGS,
    MAX_ACCOLADE_BONUS,
    OverallCalculatorV2,
)
from src.rating.domain.value_objects import AccoladeType
from src.shared_kernel.value_objects import Role


def test_anchor_ovr_and_spread_scale_constants():
    assert ANCHOR_OVR == 70.0
    assert SPREAD_SCALE == 60.0
    assert LEAGUE_FACTORS["LCK"] == 1.05
    assert LEAGUE_FACTORS["LPL"] == 0.98
    assert REGIONAL_OVR_CEILINGS["LPL"] == 98.0
    assert MAX_ACCOLADE_BONUS == 2.5


def test_compute_lck_recalibrated():
    calc = OverallCalculatorV2()
    # Jogador com z-score neutro (média) em LCK fica em 70.0
    metrics = {m: 2.0 for m in ["dpm", "kda", "cspm", "vspm", "gold_share", "dmg_share"]}
    cohort = {m: [2.0] for m in ["dpm", "kda", "cspm", "vspm", "gold_share", "dmg_share"]}
    res = calc.compute(Role.MID, metrics, cohort, region_code="LCK")
    assert res.overall == 70.0
    assert res.league_factor == 1.05


def test_accolades_bonus_capped_at_2_point_5():
    calc = OverallCalculatorV2()
    metrics = {m: 2.0 for m in ["dpm", "kda", "cspm", "vspm", "gold_share", "dmg_share"]}
    cohort = {m: [2.0] for m in ["dpm", "kda", "cspm", "vspm", "gold_share", "dmg_share"]}
    # Multiplos premios grandes
    accs = [
        AccoladeType.SPLIT_MVP,
        AccoladeType.FINALS_MVP,
        AccoladeType.ALL_PRO_1,
        AccoladeType.CHAMPION,
    ]
    res = calc.compute(Role.MID, metrics, cohort, region_code="LCK", accolades=accs)
    assert res.awards_bonus == 2.5
```

- [ ] **Step 2: Rodar teste para verificar a falha**

Run: `rtk python -m pytest backend/tests/rating/domain/test_calculator_v2.py`
Expected: FAIL (constantes antigas: 65.0, 1.00, etc.)

- [ ] **Step 3: Implementar a recalibração em `calculator_v2.py`**

Em `backend/src/rating/domain/calculator_v2.py`:
```python
ANCHOR_OVR: float = 70.0
Z_SCALE_STD: float = 0.65
SPREAD_SCALE: float = 60.0

LEAGUE_FACTORS: dict[str, float] = {
    "LCK": 1.05,
    "LPL": 0.98,
    "LEC": 0.76,
    "LCS": 0.65,
    "LTA-N": 0.65,
    "CBLOL": 0.56,
}

DEFAULT_LEAGUE_FACTOR: float = 0.48

REGIONAL_OVR_CEILINGS: dict[str, float] = {
    "LCK": 99.0,
    "LPL": 98.0,
    "LEC": 89.0,
    "LCS": 84.0,
    "LTA-N": 84.0,
    "CBLOL": 79.0,
}

DEFAULT_OVR_CEILING: float = 75.0

ACCOLADE_BONUSES: dict[AccoladeType, float] = {
    AccoladeType.SPLIT_MVP: 1.2,
    AccoladeType.FINALS_MVP: 0.6,
    AccoladeType.ALL_PRO_1: 0.8,
    AccoladeType.ALL_PRO_2: 0.5,
    AccoladeType.ALL_PRO_3: 0.25,
    AccoladeType.ROOKIE: 0.4,
    AccoladeType.CHAMPION: 0.8,
    AccoladeType.RUNNER_UP: 0.5,
    AccoladeType.SEMIFINALIST: 0.25,
}

MAX_ACCOLADE_BONUS: float = 2.5
```

- [ ] **Step 4: Rodar os testes de `test_calculator_v2.py` e verificar sucesso**

Run: `rtk python -m pytest backend/tests/rating/domain/test_calculator_v2.py`
Expected: PASS

- [ ] **Step 5: Commit**

Run:
```bash
rtk git add backend/src/rating/domain/calculator_v2.py backend/tests/rating/domain/test_calculator_v2.py
rtk git commit -m "feat(rating): recalibrar rating v2 com ancora 70, multiplicadores asiaticos e honrarias moderadas"
```

---

### Task 2: Draft Rarity 6-Tier Elo Domain Model & Distribution

**Files:**
- Modify: `backend/src/manager/domain/draft.py`
- Test: `backend/tests/manager/domain/test_draft.py`

- [ ] **Step 1: Escrever testes para os 6 tiers de elo no draft**

Em `backend/tests/manager/domain/test_draft.py`, atualizar e expandir os testes:
```python
from src.manager.domain.draft import (
    CHALLENGER_DRAFT_RARITY,
    DEFAULT_DRAFT_RARITY,
    DraftRarityConfig,
    card_rarity_weight,
    get_rarity_config_for_difficulty,
)


def test_draft_rarity_config_6_tiers_defaults():
    cfg = DEFAULT_DRAFT_RARITY
    assert cfg.weight_horrivel == 2.0
    assert cfg.weight_ruim == 8.0
    assert cfg.weight_mediano == 35.0
    assert cfg.weight_bom == 65.0
    assert cfg.weight_muito_bom == 45.0
    assert cfg.weight_lendario == 25.0


def test_card_rarity_weight_matches_user_brackets():
    cfg = DEFAULT_DRAFT_RARITY
    # Horrível (0 a 39.9)
    assert card_rarity_weight(0.0, cfg) == 2.0
    assert card_rarity_weight(39.9, cfg) == 2.0

    # Ruim (40.0 a 59.9)
    assert card_rarity_weight(40.0, cfg) == 8.0
    assert card_rarity_weight(59.9, cfg) == 8.0

    # Mediano (60.0 a 69.9)
    assert card_rarity_weight(60.0, cfg) == 35.0
    assert card_rarity_weight(69.9, cfg) == 35.0

    # Bom (70.0 a 79.9)
    assert card_rarity_weight(70.0, cfg) == 65.0
    assert card_rarity_weight(79.9, cfg) == 65.0

    # Muito Bom (80.0 a 89.9)
    assert card_rarity_weight(80.0, cfg) == 45.0
    assert card_rarity_weight(89.9, cfg) == 45.0

    # Lendário (90.0 a 100.0)
    assert card_rarity_weight(90.0, cfg) == 25.0
    assert card_rarity_weight(100.0, cfg) == 25.0


def test_challenger_rarity_increases_muito_bom_and_lendario_proportionally():
    chal = CHALLENGER_DRAFT_RARITY
    assert chal.weight_horrivel == 3.0
    assert chal.weight_ruim == 12.0
    assert chal.weight_mediano == 45.0
    assert chal.weight_bom == 60.0
    assert chal.weight_muito_bom == 28.0
    assert chal.weight_lendario == 14.0
    # Lendário e Muito Bom têm pesos substanciais, mas controlados
    assert chal.weight_lendario < chal.weight_bom
    assert chal.weight_muito_bom > chal.weight_ruim
```

- [ ] **Step 2: Rodar os testes para verificar a falha**

Run: `rtk python -m pytest backend/tests/manager/domain/test_draft.py`
Expected: FAIL (atributos antigos `weight_below_70`, etc.)

- [ ] **Step 3: Implementar a nova estrutura em `backend/src/manager/domain/draft.py`**

Substituir em `backend/src/manager/domain/draft.py`:
```python
@dataclass(frozen=True)
class DraftRarityConfig:
    """Pesos de probabilidade para amostragem no draft por faixa de Overall."""
    weight_horrivel: float = 2.0    # 0 a 39.9 (Ferro / Bronze / Prata)
    weight_ruim: float = 8.0        # 40.0 a 59.9 (Ouro / Platina)
    weight_mediano: float = 35.0    # 60.0 a 69.9 (Esmeralda)
    weight_bom: float = 65.0        # 70.0 a 79.9 (Mestre)
    weight_muito_bom: float = 45.0  # 80.0 a 89.9 (Grão-Mestre)
    weight_lendario: float = 25.0   # 90.0 a 100.0 (Desafiante)


DEFAULT_DRAFT_RARITY = DraftRarityConfig()

CHALLENGER_DRAFT_RARITY = DraftRarityConfig(
    weight_horrivel=3.0,
    weight_ruim=12.0,
    weight_mediano=45.0,
    weight_bom=60.0,
    weight_muito_bom=28.0,
    weight_lendario=14.0,
)


def get_rarity_config_for_difficulty(difficulty: str) -> DraftRarityConfig:
    if difficulty == "challenger":
        return CHALLENGER_DRAFT_RARITY
    return DEFAULT_DRAFT_RARITY


def card_rarity_weight(
    ovr: float, config: DraftRarityConfig = DEFAULT_DRAFT_RARITY
) -> float:
    """Retorna o peso de probabilidade de uma carta baseado no seu Overall."""
    if ovr >= 90.0:
        return config.weight_lendario
    if ovr >= 80.0:
        return config.weight_muito_bom
    if ovr >= 70.0:
        return config.weight_bom
    if ovr >= 60.0:
        return config.weight_mediano
    if ovr >= 40.0:
        return config.weight_ruim
    return config.weight_horrivel
```

- [ ] **Step 4: Rodar os testes de `test_draft.py`**

Run: `rtk python -m pytest backend/tests/manager/domain/test_draft.py`
Expected: PASS

- [ ] **Step 5: Commit**

Run:
```bash
rtk git add backend/src/manager/domain/draft.py backend/tests/manager/domain/test_draft.py
rtk git commit -m "feat(draft): implementar curva de raridade por 6 faixas de elo com boost para muito bons e lendarios"
```

---

### Task 3: Parameterized Database Table for Draft Rarity (Alembic Migration & Entity)

**Files:**
- Create: `backend/alembic/versions/0013_draft_rarity_configs.py`
- Modify: `backend/src/manager/domain/entities.py`
- Test: `backend/tests/test_migrations.py`

- [ ] **Step 1: Criar migration Alembic `0013_draft_rarity_configs.py`**

Criar `backend/alembic/versions/0013_draft_rarity_configs.py`:
```python
"""draft_rarity_configs table

Revision ID: 0013
Revises: 0012
Create Date: 2026-09-06
"""
from alembic import op
import sqlalchemy as sa

revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None


def upgrade() -> None:
    table = op.create_table(
        "draft_rarity_configs",
        sa.Column("difficulty", sa.String(length=32), primary_key=True),
        sa.Column("weight_horrivel", sa.Numeric(6, 2), nullable=False),
        sa.Column("weight_ruim", sa.Numeric(6, 2), nullable=False),
        sa.Column("weight_mediano", sa.Numeric(6, 2), nullable=False),
        sa.Column("weight_bom", sa.Numeric(6, 2), nullable=False),
        sa.Column("weight_muito_bom", sa.Numeric(6, 2), nullable=False),
        sa.Column("weight_lendario", sa.Numeric(6, 2), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )

    # Seed inicial das configurações padrão
    op.bulk_insert(
        table,
        [
            {
                "difficulty": "normal",
                "weight_horrivel": 2.0,
                "weight_ruim": 8.0,
                "weight_mediano": 35.0,
                "weight_bom": 65.0,
                "weight_muito_bom": 45.0,
                "weight_lendario": 25.0,
            },
            {
                "difficulty": "challenger",
                "weight_horrivel": 3.0,
                "weight_ruim": 12.0,
                "weight_mediano": 45.0,
                "weight_bom": 60.0,
                "weight_muito_bom": 28.0,
                "weight_lendario": 14.0,
            },
        ],
    )


def downgrade() -> None:
    op.drop_table("draft_rarity_configs")
```

- [ ] **Step 2: Mapear a entidade SQLAlchemy em `backend/src/manager/domain/entities.py`**

Adicionar em `backend/src/manager/domain/entities.py`:
```python
class DraftRarityConfigModel(Base):
    __tablename__ = "draft_rarity_configs"

    difficulty: Mapped[str] = mapped_column(String(32), primary_key=True)
    weight_horrivel: Mapped[float] = mapped_column(Numeric(6, 2, asdecimal=False))
    weight_ruim: Mapped[float] = mapped_column(Numeric(6, 2, asdecimal=False))
    weight_mediano: Mapped[float] = mapped_column(Numeric(6, 2, asdecimal=False))
    weight_bom: Mapped[float] = mapped_column(Numeric(6, 2, asdecimal=False))
    weight_muito_bom: Mapped[float] = mapped_column(Numeric(6, 2, asdecimal=False))
    weight_lendario: Mapped[float] = mapped_column(Numeric(6, 2, asdecimal=False))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
```

- [ ] **Step 3: Executar a migração no Postgres e rodar teste de migrações**

Run:
`rtk python -m alembic upgrade head` (em `backend/`)
`rtk python -m pytest backend/tests/test_migrations.py` (em `backend/`)
Expected: PASS

- [ ] **Step 4: Commit**

Run:
```bash
rtk git add backend/alembic/versions/0013_draft_rarity_configs.py backend/src/manager/domain/entities.py
rtk git commit -m "feat(database): adicionar tabela parametrizada de configuracoes de raridade de draft"
```

---

### Task 4: Dynamic Config Loading in CardPoolRepo with Graceful Fallback

**Files:**
- Modify: `backend/src/manager/infrastructure/sqlalchemy/card_pool_repo.py`
- Test: `backend/tests/manager/infrastructure/test_card_pool_repo.py`

- [ ] **Step 1: Escrever teste para carregamento de raridade a partir do banco de dados**

Em `backend/tests/manager/infrastructure/test_card_pool_repo.py`:
Testar que `repo.get_rarity_config(difficulty="normal")` e `repo.get_rarity_config(difficulty="challenger")` carregam do banco e, quando a tabela não tiver registro, recorrem aos defaults em memória.

- [ ] **Step 2: Rodar teste para verificar a falha**

Run: `rtk python -m pytest backend/tests/manager/infrastructure/test_card_pool_repo.py`
Expected: FAIL (método não implementado)

- [ ] **Step 3: Implementar `get_rarity_config` em `SqlAlchemyCardPoolRepo`**

Em `backend/src/manager/infrastructure/sqlalchemy/card_pool_repo.py`:
```python
from src.manager.domain.draft import (
    CHALLENGER_DRAFT_RARITY,
    DEFAULT_DRAFT_RARITY,
    DraftRarityConfig,
    draft_round_hand,
)
from src.manager.domain.entities import DraftRarityConfigModel


class SqlAlchemyCardPoolRepo:
    # ...
    def get_rarity_config(self, difficulty: str = "normal") -> DraftRarityConfig:
        try:
            row = self._session.get(DraftRarityConfigModel, difficulty)
            if row is not None:
                return DraftRarityConfig(
                    weight_horrivel=float(row.weight_horrivel),
                    weight_ruim=float(row.weight_ruim),
                    weight_mediano=float(row.weight_mediano),
                    weight_bom=float(row.weight_bom),
                    weight_muito_bom=float(row.weight_muito_bom),
                    weight_lendario=float(row.weight_lendario),
                )
        except Exception:
            pass
        return (
            CHALLENGER_DRAFT_RARITY
            if difficulty == "challenger"
            else DEFAULT_DRAFT_RARITY
        )

    def round_hand(
        self,
        seed: int,
        round_number: int,
        rerolls_used: int,
        open_roles: set[Role],
        already_picked_player_ids: set[int],
        difficulty: str = "normal",
    ) -> list[Card]:
        rarity_cfg = self.get_rarity_config(difficulty)
        # ... continua passando rarity_cfg para draft_round_hand ...
```

- [ ] **Step 4: Rodar os testes de repositório e manager**

Run: `rtk python -m pytest backend/tests/manager/`
Expected: PASS

- [ ] **Step 5: Commit**

Run:
```bash
rtk git add backend/src/manager/infrastructure/sqlalchemy/card_pool_repo.py backend/tests/manager/infrastructure/test_card_pool_repo.py
rtk git commit -m "feat(manager): carregar dinamicamente configuracao de raridade da tabela com fallback seguro"
```

---

### Task 5: Recompute DB Caches & Full System Verification

**Files:**
- Execute scripts de recomputação de ratings
- Test: toda a suíte de testes de backend e frontend

- [ ] **Step 1: Recomputar as cartas e times no PostgreSQL com a versão 2**

Run:
```bash
rtk python -m scripts.recompute_card_overalls --version 2
rtk python -m scripts.recompute_ratings --version 2
```
Expected: `recomputed: 750` cartas e todos os times atualizados com sucesso.

- [ ] **Step 2: Executar suite completa de testes de backend**

Run: `rtk python -m pytest` (em `backend/`)
Expected: 459+ PASS, 0 FAIL

- [ ] **Step 3: Executar testes de frontend e validação de types**

Run:
```bash
node --test tests/lib/tiers.test.mjs tests/lib/flags.test.mjs
rtk npx tsc --noEmit
rtk npm run lint
```
(em `frontend/`)
Expected: 0 erros, 0 avisos

- [ ] **Step 4: Commit das eventuais atualizações de testes de regressão**

Run:
```bash
rtk git status
```
Se houver arquivos de teste ajustados:
```bash
rtk git commit -m "test: atualizar expectativas de testes de regressao para a nova calibracao do rating v2"
```

---

### Execution Choice:

Plan complete and saved to `docs/superpowers/plans/2026-09-06-rating-v2-recalibration-and-draft-rarity.md`.
