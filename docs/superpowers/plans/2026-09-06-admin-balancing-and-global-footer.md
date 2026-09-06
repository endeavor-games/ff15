# Implementation Plan: Portal Administrativo (Shell & Balanceamento) e Footer Global

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implementar o Sub-projeto 1 da área administrativa (Shell com abas Hextech, autenticação por token, tela de balanceamento interativa com cálculo de % ao vivo, persistência no banco e triggers de recomputação) e o Footer Global com métricas do acervo e as 5 páginas institucionais (`/como-jogar`, `/sobre`, `/faq`, `/termos`, `/privacidade`).

**Architecture:** 
- Backend: Migração Alembic criando `rating_v2_configs` com seed padrão; métodos de persistência nos repositórios SQLAlchemy; roteador `interfaces/api/routers/admin.py` protegido por dependência de token `X-Admin-Token` com endpoints de configuração e triggers operacionais de recomputação.
- Frontend: Componente global `Footer.tsx` exibindo métricas do acervo, links institucionais e link para `/admin`; 5 páginas informativas estáticas; página `/admin` com modal de autenticação, abas temáticas LoL Client, painel de raridades de draft com distribuição visual, painel de constantes de rating e ações de recomputação com feedback imediato.

**Tech Stack:** FastAPI, SQLAlchemy 2.0, Alembic, PostgreSQL, Pytest, Next.js 15 (App Router), React 19, TypeScript, Tailwind CSS.

---

### Task 1: Migration e Persistência de Configurações do Rating V2 e Raridade

**Files:**
- Create: `backend/alembic/versions/0014_rating_v2_configs.py`
- Modify: `backend/src/rating/domain/entities.py`
- Modify: `backend/src/rating/domain/calculator_v2.py`
- Modify: `backend/src/rating/infrastructure/sqlalchemy/rating_repo.py`
- Modify: `backend/src/manager/infrastructure/sqlalchemy/card_pool_repo.py`
- Test: `backend/tests/test_migrations.py`
- Test: `backend/tests/rating/infrastructure/test_rating_repo.py`

- [ ] **Step 1: Criar teste para a persistência de Rating V2 e Raridade**

Criar `backend/tests/rating/infrastructure/test_rating_repo.py`:
```python
from __future__ import annotations

import pytest

from src.manager.domain.draft import DraftRarityConfig
from src.manager.infrastructure.sqlalchemy.card_pool_repo import SqlAlchemyCardPoolRepo
from src.rating.domain.calculator_v2 import RatingV2Config
from src.rating.infrastructure.sqlalchemy.rating_repo import SqlAlchemyRatingConfigRepo

pytestmark = pytest.mark.db


def test_rating_config_repo_get_and_save(db_session):
    repo = SqlAlchemyRatingConfigRepo(db_session)
    cfg = repo.get_config()
    assert cfg.anchor_ovr == 70.0
    assert cfg.lck_multiplier == 1.05

    new_cfg = RatingV2Config(
        anchor_ovr=72.0,
        spread_scale=65.0,
        lck_multiplier=1.08,
        lpl_multiplier=0.99,
        lec_multiplier=1.00,
        lcs_multiplier=1.00,
        cblol_multiplier=1.00,
        max_accolade_bonus=3.0,
    )
    repo.save_config(new_cfg)

    loaded = repo.get_config()
    assert loaded.anchor_ovr == 72.0
    assert loaded.lck_multiplier == 1.08
    assert loaded.max_accolade_bonus == 3.0


def test_card_pool_repo_save_rarity_config(db_session):
    repo = SqlAlchemyCardPoolRepo(db_session)
    custom_cfg = DraftRarityConfig(
        weight_horrivel=1.0,
        weight_ruim=5.0,
        weight_mediano=20.0,
        weight_bom=50.0,
        weight_muito_bom=30.0,
        weight_lendario=15.0,
    )
    repo.save_rarity_config("normal", custom_cfg)

    loaded = repo.get_rarity_config("normal")
    assert loaded.weight_horrivel == 1.0
    assert loaded.weight_bom == 50.0
    assert loaded.weight_lendario == 15.0
```

- [ ] **Step 2: Rodar teste para verificar falha**

Run: `rtk python -m pytest tests/rating/infrastructure/test_rating_repo.py` (em `backend/`)  
Expected: FAIL (módulo ou tabela não encontrada)

- [ ] **Step 3: Criar migration Alembic `0014_rating_v2_configs.py`**

Criar `backend/alembic/versions/0014_rating_v2_configs.py`:
```python
"""rating_v2_configs table

Revision ID: 0014
Revises: 0013
Create Date: 2026-09-06
"""
from alembic import op
import sqlalchemy as sa

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None


def upgrade() -> None:
    table = op.create_table(
        "rating_v2_configs",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("anchor_ovr", sa.Numeric(5, 2), nullable=False, server_default="70.00"),
        sa.Column("spread_scale", sa.Numeric(5, 2), nullable=False, server_default="60.00"),
        sa.Column("lck_multiplier", sa.Numeric(4, 2), nullable=False, server_default="1.05"),
        sa.Column("lpl_multiplier", sa.Numeric(4, 2), nullable=False, server_default="0.98"),
        sa.Column("lec_multiplier", sa.Numeric(4, 2), nullable=False, server_default="1.00"),
        sa.Column("lcs_multiplier", sa.Numeric(4, 2), nullable=False, server_default="1.00"),
        sa.Column("cblol_multiplier", sa.Numeric(4, 2), nullable=False, server_default="1.00"),
        sa.Column("max_accolade_bonus", sa.Numeric(4, 2), nullable=False, server_default="2.50"),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )

    op.bulk_insert(
        table,
        [
            {
                "id": 1,
                "anchor_ovr": 70.0,
                "spread_scale": 60.0,
                "lck_multiplier": 1.05,
                "lpl_multiplier": 0.98,
                "lec_multiplier": 1.00,
                "lcs_multiplier": 1.00,
                "cblol_multiplier": 1.00,
                "max_accolade_bonus": 2.5,
            }
        ],
    )


def downgrade() -> None:
    op.drop_table("rating_v2_configs")
```

- [ ] **Step 4: Mapear entidade SQLAlchemy e Dataclass de Rating V2**

Em `backend/src/rating/domain/entities.py`, adicionar:
```python
class RatingV2ConfigModel(Base):
    __tablename__ = "rating_v2_configs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    anchor_ovr: Mapped[float] = mapped_column(Numeric(5, 2, asdecimal=False), default=70.0)
    spread_scale: Mapped[float] = mapped_column(Numeric(5, 2, asdecimal=False), default=60.0)
    lck_multiplier: Mapped[float] = mapped_column(Numeric(4, 2, asdecimal=False), default=1.05)
    lpl_multiplier: Mapped[float] = mapped_column(Numeric(4, 2, asdecimal=False), default=0.98)
    lec_multiplier: Mapped[float] = mapped_column(Numeric(4, 2, asdecimal=False), default=1.00)
    lcs_multiplier: Mapped[float] = mapped_column(Numeric(4, 2, asdecimal=False), default=1.00)
    cblol_multiplier: Mapped[float] = mapped_column(Numeric(4, 2, asdecimal=False), default=1.00)
    max_accolade_bonus: Mapped[float] = mapped_column(Numeric(4, 2, asdecimal=False), default=2.5)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
```

Em `backend/src/rating/domain/calculator_v2.py`, adicionar o dataclass:
```python
@dataclass(frozen=True)
class RatingV2Config:
    anchor_ovr: float = 70.0
    spread_scale: float = 60.0
    lck_multiplier: float = 1.05
    lpl_multiplier: float = 0.98
    lec_multiplier: float = 1.00
    lcs_multiplier: float = 1.00
    cblol_multiplier: float = 1.00
    max_accolade_bonus: float = 2.5


DEFAULT_RATING_V2_CONFIG = RatingV2Config()
```

- [ ] **Step 5: Implementar repositórios de persistência**

Criar `backend/src/rating/infrastructure/sqlalchemy/rating_repo.py`:
```python
from __future__ import annotations

from sqlalchemy.orm import Session

from src.rating.domain.calculator_v2 import DEFAULT_RATING_V2_CONFIG, RatingV2Config
from src.rating.domain.entities import RatingV2ConfigModel


class SqlAlchemyRatingConfigRepo:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_config(self) -> RatingV2Config:
        try:
            row = self._session.get(RatingV2ConfigModel, 1)
            if row is not None:
                return RatingV2Config(
                    anchor_ovr=float(row.anchor_ovr),
                    spread_scale=float(row.spread_scale),
                    lck_multiplier=float(row.lck_multiplier),
                    lpl_multiplier=float(row.lpl_multiplier),
                    lec_multiplier=float(row.lec_multiplier),
                    lcs_multiplier=float(row.lcs_multiplier),
                    cblol_multiplier=float(row.cblol_multiplier),
                    max_accolade_bonus=float(row.max_accolade_bonus),
                )
        except Exception:
            pass
        return DEFAULT_RATING_V2_CONFIG

    def save_config(self, config: RatingV2Config) -> None:
        row = self._session.get(RatingV2ConfigModel, 1)
        if row is None:
            row = RatingV2ConfigModel(id=1)
            self._session.add(row)

        row.anchor_ovr = config.anchor_ovr
        row.spread_scale = config.spread_scale
        row.lck_multiplier = config.lck_multiplier
        row.lpl_multiplier = config.lpl_multiplier
        row.lec_multiplier = config.lec_multiplier
        row.lcs_multiplier = config.lcs_multiplier
        row.cblol_multiplier = config.cblol_multiplier
        row.max_accolade_bonus = config.max_accolade_bonus
        self._session.flush()
```

Em `backend/src/manager/infrastructure/sqlalchemy/card_pool_repo.py`, adicionar:
```python
    def save_rarity_config(self, difficulty: str, config: DraftRarityConfig) -> None:
        row = self._session.get(DraftRarityConfigModel, difficulty)
        if row is None:
            row = DraftRarityConfigModel(difficulty=difficulty)
            self._session.add(row)

        row.weight_horrivel = config.weight_horrivel
        row.weight_ruim = config.weight_ruim
        row.weight_mediano = config.weight_mediano
        row.weight_bom = config.weight_bom
        row.weight_muito_bom = config.weight_muito_bom
        row.weight_lendario = config.weight_lendario
        self._session.flush()
```

- [ ] **Step 6: Executar migração e rodar os testes**

Run:
```bash
rtk python -m alembic upgrade head
rtk python -m pytest tests/test_migrations.py tests/rating/infrastructure/test_rating_repo.py
```
(em `backend/`)  
Expected: PASS

- [ ] **Step 7: Commit**

```bash
rtk git add backend/alembic/versions/0014_rating_v2_configs.py backend/src/rating/domain/entities.py backend/src/rating/domain/calculator_v2.py backend/src/rating/infrastructure/sqlalchemy/rating_repo.py backend/src/manager/infrastructure/sqlalchemy/card_pool_repo.py backend/tests/rating/infrastructure/test_rating_repo.py
rtk git commit -m "feat(rating): adicionar persistencia de configuracoes do rating v2 e escrita de raridade"
```

---

### Task 2: API Administrativa — Roteador, Segurança e Endpoints de Balanceamento

**Files:**
- Create: `backend/interfaces/api/routers/admin.py`
- Modify: `backend/interfaces/api/main.py`
- Test: `backend/tests/interfaces/test_admin_api.py`

- [ ] **Step 1: Escrever testes para os endpoints administrativos**

Criar `backend/tests/interfaces/test_admin_api.py`:
```python
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from interfaces.api.main import app

pytestmark = pytest.mark.db
client = TestClient(app)
AUTH_HEADER = {"X-Admin-Token": "ff15-admin-dev"}


def test_admin_endpoints_require_token():
    res = client.get("/admin/config/rarity")
    assert res.status_code == 401
    assert "inválida" in res.json()["detail"].lower()


def test_admin_rarity_get_and_put():
    res = client.get("/admin/config/rarity", headers=AUTH_HEADER)
    assert res.status_code == 200
    data = res.json()
    assert "normal" in data
    assert "challenger" in data
    assert data["normal"]["weight_bom"] == 65.0

    put_res = client.put(
        "/admin/config/rarity/normal",
        json={
            "weight_horrivel": 1.0,
            "weight_ruim": 10.0,
            "weight_mediano": 30.0,
            "weight_bom": 60.0,
            "weight_muito_bom": 40.0,
            "weight_lendario": 20.0,
        },
        headers=AUTH_HEADER,
    )
    assert put_res.status_code == 200
    updated = put_res.json()
    assert updated["weight_bom"] == 60.0


def test_admin_rating_get_and_put():
    res = client.get("/admin/config/rating", headers=AUTH_HEADER)
    assert res.status_code == 200
    data = res.json()
    assert data["anchor_ovr"] == 70.0
    assert data["lck_multiplier"] == 1.05

    put_res = client.put(
        "/admin/config/rating",
        json={
            "anchor_ovr": 72.5,
            "spread_scale": 60.0,
            "lck_multiplier": 1.10,
            "lpl_multiplier": 0.98,
            "lec_multiplier": 1.00,
            "lcs_multiplier": 1.00,
            "cblol_multiplier": 1.00,
            "max_accolade_bonus": 2.0,
        },
        headers=AUTH_HEADER,
    )
    assert put_res.status_code == 200
    assert put_res.json()["anchor_ovr"] == 72.5


def test_admin_reset_config():
    res = client.post("/admin/config/reset", headers=AUTH_HEADER)
    assert res.status_code == 200
    rating = client.get("/admin/config/rating", headers=AUTH_HEADER).json()
    assert rating["anchor_ovr"] == 70.0


def test_admin_recompute_triggers():
    res_cards = client.post("/admin/recompute/cards", headers=AUTH_HEADER)
    assert res_cards.status_code == 200
    assert res_cards.json()["status"] == "success"
    assert "recomputed" in res_cards.json()

    res_ratings = client.post("/admin/recompute/ratings", headers=AUTH_HEADER)
    assert res_ratings.status_code == 200
    assert res_ratings.json()["status"] == "success"
    assert "recomputed" in res_ratings.json()
```

- [ ] **Step 2: Rodar teste para verificar falha**

Run: `rtk python -m pytest tests/interfaces/test_admin_api.py` (em `backend/`)  
Expected: FAIL (404 Not Found)

- [ ] **Step 3: Implementar `backend/interfaces/api/routers/admin.py`**

Criar `backend/interfaces/api/routers/admin.py`:
```python
from __future__ import annotations

import os
import time
from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from interfaces.api.deps import get_session
from scripts.recompute_card_overalls.__main__ import run as recompute_card_overalls
from scripts.recompute_ratings.__main__ import run as recompute_ratings
from src.manager.domain.draft import (
    CHALLENGER_DRAFT_RARITY,
    DEFAULT_DRAFT_RARITY,
    DraftRarityConfig,
)
from src.manager.infrastructure.sqlalchemy.card_pool_repo import SqlAlchemyCardPoolRepo
from src.rating.domain.calculator_v2 import DEFAULT_RATING_V2_CONFIG, RatingV2Config
from src.rating.infrastructure.sqlalchemy.rating_repo import SqlAlchemyRatingConfigRepo

router = APIRouter(prefix="/admin", tags=["admin"])

ADMIN_TOKEN_ENV = os.environ.get("ADMIN_TOKEN", "ff15-admin-dev")


def require_admin_token(
    x_admin_token: str | None = Header(None),
    authorization: str | None = Header(None),
) -> str:
    token = x_admin_token
    if not token and authorization:
        parts = authorization.split()
        if len(parts) == 2 and parts[0].lower() == "bearer":
            token = parts[1]
    if not token or token != ADMIN_TOKEN_ENV:
        raise HTTPException(
            status_code=401,
            detail="Credencial administrativa inválida ou ausente.",
        )
    return token


class RarityTierWeightsIn(BaseModel):
    weight_horrivel: float = Field(..., ge=0.0, le=100.0)
    weight_ruim: float = Field(..., ge=0.0, le=100.0)
    weight_mediano: float = Field(..., ge=0.0, le=100.0)
    weight_bom: float = Field(..., ge=0.0, le=100.0)
    weight_muito_bom: float = Field(..., ge=0.0, le=100.0)
    weight_lendario: float = Field(..., ge=0.0, le=100.0)


class RatingV2ConfigIn(BaseModel):
    anchor_ovr: float = Field(..., ge=50.0, le=90.0)
    spread_scale: float = Field(..., ge=20.0, le=120.0)
    lck_multiplier: float = Field(..., ge=0.5, le=2.0)
    lpl_multiplier: float = Field(..., ge=0.5, le=2.0)
    lec_multiplier: float = Field(..., ge=0.5, le=2.0)
    lcs_multiplier: float = Field(..., ge=0.5, le=2.0)
    cblol_multiplier: float = Field(..., ge=0.5, le=2.0)
    max_accolade_bonus: float = Field(..., ge=0.0, le=10.0)


@router.get("/config/rarity", dependencies=[Depends(require_admin_token)])
def get_rarities(session: Session = Depends(get_session)) -> dict[str, Any]:
    repo = SqlAlchemyCardPoolRepo(session)
    norm = repo.get_rarity_config("normal")
    chal = repo.get_rarity_config("challenger")
    return {
        "normal": {
            "weight_horrivel": norm.weight_horrivel,
            "weight_ruim": norm.weight_ruim,
            "weight_mediano": norm.weight_mediano,
            "weight_bom": norm.weight_bom,
            "weight_muito_bom": norm.weight_muito_bom,
            "weight_lendario": norm.weight_lendario,
        },
        "challenger": {
            "weight_horrivel": chal.weight_horrivel,
            "weight_ruim": chal.weight_ruim,
            "weight_mediano": chal.weight_mediano,
            "weight_bom": chal.weight_bom,
            "weight_muito_bom": chal.weight_muito_bom,
            "weight_lendario": chal.weight_lendario,
        },
    }


@router.put("/config/rarity/{difficulty}", dependencies=[Depends(require_admin_token)])
def update_rarity(
    difficulty: str,
    payload: RarityTierWeightsIn,
    session: Session = Depends(get_session),
) -> dict[str, Any]:
    if difficulty not in ("normal", "challenger"):
        raise HTTPException(status_code=400, detail="Dificuldade inválida")
    repo = SqlAlchemyCardPoolRepo(session)
    cfg = DraftRarityConfig(
        weight_horrivel=payload.weight_horrivel,
        weight_ruim=payload.weight_ruim,
        weight_mediano=payload.weight_mediano,
        weight_bom=payload.weight_bom,
        weight_muito_bom=payload.weight_muito_bom,
        weight_lendario=payload.weight_lendario,
    )
    repo.save_rarity_config(difficulty, cfg)
    session.commit()
    return {
        "difficulty": difficulty,
        "weight_horrivel": cfg.weight_horrivel,
        "weight_ruim": cfg.weight_ruim,
        "weight_mediano": cfg.weight_mediano,
        "weight_bom": cfg.weight_bom,
        "weight_muito_bom": cfg.weight_muito_bom,
        "weight_lendario": cfg.weight_lendario,
    }


@router.get("/config/rating", dependencies=[Depends(require_admin_token)])
def get_rating_config(session: Session = Depends(get_session)) -> dict[str, Any]:
    repo = SqlAlchemyRatingConfigRepo(session)
    cfg = repo.get_config()
    return {
        "anchor_ovr": cfg.anchor_ovr,
        "spread_scale": cfg.spread_scale,
        "lck_multiplier": cfg.lck_multiplier,
        "lpl_multiplier": cfg.lpl_multiplier,
        "lec_multiplier": cfg.lec_multiplier,
        "lcs_multiplier": cfg.lcs_multiplier,
        "cblol_multiplier": cfg.cblol_multiplier,
        "max_accolade_bonus": cfg.max_accolade_bonus,
    }


@router.put("/config/rating", dependencies=[Depends(require_admin_token)])
def update_rating_config(
    payload: RatingV2ConfigIn,
    session: Session = Depends(get_session),
) -> dict[str, Any]:
    repo = SqlAlchemyRatingConfigRepo(session)
    cfg = RatingV2Config(
        anchor_ovr=payload.anchor_ovr,
        spread_scale=payload.spread_scale,
        lck_multiplier=payload.lck_multiplier,
        lpl_multiplier=payload.lpl_multiplier,
        lec_multiplier=payload.lec_multiplier,
        lcs_multiplier=payload.lcs_multiplier,
        cblol_multiplier=payload.cblol_multiplier,
        max_accolade_bonus=payload.max_accolade_bonus,
    )
    repo.save_config(cfg)
    session.commit()
    return {
        "anchor_ovr": cfg.anchor_ovr,
        "spread_scale": cfg.spread_scale,
        "lck_multiplier": cfg.lck_multiplier,
        "lpl_multiplier": cfg.lpl_multiplier,
        "lec_multiplier": cfg.lec_multiplier,
        "lcs_multiplier": cfg.lcs_multiplier,
        "cblol_multiplier": cfg.cblol_multiplier,
        "max_accolade_bonus": cfg.max_accolade_bonus,
    }


@router.post("/config/reset", dependencies=[Depends(require_admin_token)])
def reset_config(session: Session = Depends(get_session)) -> dict[str, str]:
    pool_repo = SqlAlchemyCardPoolRepo(session)
    pool_repo.save_rarity_config("normal", DEFAULT_DRAFT_RARITY)
    pool_repo.save_rarity_config("challenger", CHALLENGER_DRAFT_RARITY)

    rating_repo = SqlAlchemyRatingConfigRepo(session)
    rating_repo.save_config(DEFAULT_RATING_V2_CONFIG)
    session.commit()
    return {"status": "success", "message": "Configurações restauradas para os padrões calibrados"}


@router.post("/recompute/cards", dependencies=[Depends(require_admin_token)])
def trigger_recompute_cards(session: Session = Depends(get_session)) -> dict[str, Any]:
    t0 = time.perf_counter()
    count = recompute_card_overalls(session, version=2)
    session.commit()
    duration_ms = round((time.perf_counter() - t0) * 1000)
    return {"status": "success", "entity": "cards", "recomputed": count, "duration_ms": duration_ms}


@router.post("/recompute/ratings", dependencies=[Depends(require_admin_token)])
def trigger_recompute_ratings(session: Session = Depends(get_session)) -> dict[str, Any]:
    t0 = time.perf_counter()
    count = recompute_ratings(session, version=2)
    session.commit()
    duration_ms = round((time.perf_counter() - t0) * 1000)
    return {"status": "success", "entity": "teams", "recomputed": count, "duration_ms": duration_ms}
```

- [ ] **Step 4: Registrar o router em `backend/interfaces/api/main.py`**

Em `backend/interfaces/api/main.py`:
Importar `admin_router` de `interfaces.api.routers.admin import router as admin_router` e registrar `app.include_router(admin_router)`.

- [ ] **Step 5: Rodar testes da API administrativa**

Run: `rtk python -m pytest tests/interfaces/test_admin_api.py` (em `backend/`)  
Expected: PASS (5/5)

- [ ] **Step 6: Commit**

```bash
rtk git add backend/interfaces/api/routers/admin.py backend/interfaces/api/main.py backend/tests/interfaces/test_admin_api.py
rtk git commit -m "feat(api): adicionar endpoints administrativos de balanceamento e recomputacao protegidos por token"
```

---

### Task 3: Componente Global `Footer.tsx` com Métricas e Links

**Files:**
- Create: `frontend/components/Footer.tsx`
- Modify: `frontend/app/layout.tsx`
- Test: `frontend/tests/components/footer.test.mjs`

- [ ] **Step 1: Criar teste de renderização do Footer**

Criar `frontend/tests/components/footer.test.mjs`:
```javascript
import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";

test("Footer.tsx contém métricas do acervo e links institucionais", () => {
  const content = fs.readFileSync("components/Footer.tsx", "utf-8");
  assert.match(content, /5 Ligas Oficiais/i);
  assert.match(content, /50 Equipes Reais/i);
  assert.match(content, /261\+ Pro-Players/i);
  assert.match(content, /173 Campeões/i);
  assert.match(content, /\/como-jogar/);
  assert.match(content, /\/sobre/);
  assert.match(content, /\/faq/);
  assert.match(content, /\/termos/);
  assert.match(content, /\/privacidade/);
  assert.match(content, /\/admin/);
  assert.match(content, /Riot Games/);
});
```

- [ ] **Step 2: Rodar teste para verificar falha**

Run: `node --test tests/components/footer.test.mjs` (em `frontend/`)  
Expected: FAIL (arquivo não existe)

- [ ] **Step 3: Implementar `frontend/components/Footer.tsx`**

Criar `frontend/components/Footer.tsx`:
```tsx
import Link from "next/link";

export function Footer() {
  return (
    <footer className="w-full mt-auto bg-lol-stone-900/95 border-t border-lol-gold-500/30 text-lol-gold-100">
      {/* Barra de Métricas do Acervo */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 py-6 border-b border-lol-gold-500/20">
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-center">
          <div className="p-3 bg-lol-stone-800/40 rounded border border-lol-gold-500/10">
            <div className="text-2xl font-cinzel font-bold text-lol-gold-300">5</div>
            <div className="text-xs uppercase tracking-wider text-lol-stone-300 mt-1">Ligas Oficiais</div>
          </div>
          <div className="p-3 bg-lol-stone-800/40 rounded border border-lol-gold-500/10">
            <div className="text-2xl font-cinzel font-bold text-lol-gold-300">50</div>
            <div className="text-xs uppercase tracking-wider text-lol-stone-300 mt-1">Equipes Reais</div>
          </div>
          <div className="p-3 bg-lol-stone-800/40 rounded border border-lol-gold-500/10">
            <div className="text-2xl font-cinzel font-bold text-lol-gold-300">261+</div>
            <div className="text-xs uppercase tracking-wider text-lol-stone-300 mt-1">Pro-Players Autênticos</div>
          </div>
          <div className="p-3 bg-lol-stone-800/40 rounded border border-lol-gold-500/10">
            <div className="text-2xl font-cinzel font-bold text-lol-gold-300">173</div>
            <div className="text-xs uppercase tracking-wider text-lol-stone-300 mt-1">Campeões Canônicos</div>
          </div>
        </div>
      </div>

      {/* Grid Principal de Informações */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 py-10 grid grid-cols-1 md:grid-cols-4 gap-8">
        {/* Coluna 1: Missão & Disclaimer */}
        <div className="space-y-4">
          <div className="flex items-center gap-2">
            <span className="font-cinzel text-xl font-bold tracking-wider text-lol-gold-200">FF15</span>
            <span className="px-1.5 py-0.5 text-xs font-mono font-semibold rounded bg-lol-gold-500/20 text-lol-gold-300 border border-lol-gold-500/40">
              v2.0
            </span>
          </div>
          <p className="text-xs text-lol-stone-300 leading-relaxed">
            Simulador competitivo e draft do League of Legends. Cruzando eras competitivas com 100% de elencos, jogadores e estatísticas reais.
          </p>
          <p className="text-[11px] text-lol-stone-400 leading-tight">
            FF15 não é endossado pela Riot Games e não reflete as opiniões da Riot Games ou de qualquer pessoa oficialmente envolvida na gestão de suas propriedades. League of Legends e todas as marcas associadas são marcas registradas da Riot Games, Inc.
          </p>
        </div>

        {/* Coluna 2: Guia do Jogo */}
        <div>
          <h4 className="font-cinzel text-sm font-bold tracking-wider text-lol-gold-200 border-l-2 border-lol-gold-400 pl-2 mb-4">
            Guia do Jogo
          </h4>
          <ul className="space-y-2 text-xs">
            <li>
              <Link href="/como-jogar" className="text-lol-stone-300 hover:text-lol-gold-200 transition-colors">
                Como Jogar
              </Link>
            </li>
            <li>
              <Link href="/como-jogar#draft" className="text-lol-stone-300 hover:text-lol-gold-200 transition-colors">
                Regras do Draft & Rerolls
              </Link>
            </li>
            <li>
              <Link href="/como-jogar#elos" className="text-lol-stone-300 hover:text-lol-gold-200 transition-colors">
                Guia dos 9 Elos de Overall
              </Link>
            </li>
            <li>
              <Link href="/como-jogar#desafiante" className="text-lol-stone-300 hover:text-lol-gold-200 transition-colors">
                Modo Desafiante às Cegas
              </Link>
            </li>
          </ul>
        </div>

        {/* Coluna 3: Institucional */}
        <div>
          <h4 className="font-cinzel text-sm font-bold tracking-wider text-lol-gold-200 border-l-2 border-lol-gold-400 pl-2 mb-4">
            Institucional
          </h4>
          <ul className="space-y-2 text-xs">
            <li>
              <Link href="/sobre" className="text-lol-stone-300 hover:text-lol-gold-200 transition-colors">
                Sobre o Projeto
              </Link>
            </li>
            <li>
              <Link href="/faq" className="text-lol-stone-300 hover:text-lol-gold-200 transition-colors">
                Perguntas Frequentes (FAQ)
              </Link>
            </li>
            <li>
              <Link href="/termos" className="text-lol-stone-300 hover:text-lol-gold-200 transition-colors">
                Termos de Uso
              </Link>
            </li>
            <li>
              <Link href="/privacidade" className="text-lol-stone-300 hover:text-lol-gold-200 transition-colors">
                Privacidade & Dados
              </Link>
            </li>
          </ul>
        </div>

        {/* Coluna 4: Fontes & Admin */}
        <div>
          <h4 className="font-cinzel text-sm font-bold tracking-wider text-lol-gold-200 border-l-2 border-lol-gold-400 pl-2 mb-4">
            Fontes & Sistema
          </h4>
          <ul className="space-y-2 text-xs">
            <li>
              <a
                href="https://lol.fandom.com"
                target="_blank"
                rel="noreferrer"
                className="text-lol-stone-300 hover:text-lol-gold-200 transition-colors"
              >
                Leaguepedia Cargo API
              </a>
            </li>
            <li>
              <a
                href="https://oracleselixir.com"
                target="_blank"
                rel="noreferrer"
                className="text-lol-stone-300 hover:text-lol-gold-200 transition-colors"
              >
                Oracle&apos;s Elixir
              </a>
            </li>
            <li className="pt-2">
              <Link
                href="/admin"
                className="inline-flex items-center gap-1.5 px-3 py-1 rounded border border-lol-gold-500/40 bg-lol-gold-500/10 text-lol-gold-300 hover:bg-lol-gold-500/20 hover:text-lol-gold-100 text-xs font-semibold transition-all"
              >
                ⚙️ Painel Admin
              </Link>
            </li>
          </ul>
        </div>
      </div>

      {/* Barra Inferior */}
      <div className="border-t border-lol-stone-800 bg-lol-stone-950/80 py-4 px-4 sm:px-6 text-center text-xs text-lol-stone-400 flex flex-col sm:flex-row justify-between items-center max-w-7xl mx-auto gap-2">
        <div>© 2026 FF15. Dados competitivos da temporada 2024.</div>
        <div className="flex items-center gap-3 text-lol-stone-400">
          <span>100% Open Source</span>
          <span>•</span>
          <span className="text-lol-cyan-400 font-mono">Hextech Engine v2</span>
        </div>
      </div>
    </footer>
  );
}
```

- [ ] **Step 4: Integrar o Footer no layout raiz (`frontend/app/layout.tsx`)**

Em `frontend/app/layout.tsx`:
```tsx
import "./globals.css";
import type { Metadata } from "next";
import { NavBar } from "@/components/NavBar";
import { Footer } from "@/components/Footer";

export const metadata: Metadata = {
  title: "FF15 - LoL Manager & Simulator",
  description: "Simulador de elencos, drafts e temporadas competitivas de League of Legends",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="pt-BR" className="dark">
      <body className="min-h-screen bg-lol-bg text-lol-gold-100 flex flex-col font-sans selection:bg-lol-gold-500/30 selection:text-lol-gold-100">
        <NavBar />
        <main className="flex-1 flex flex-col">{children}</main>
        <Footer />
      </body>
    </html>
  );
}
```

- [ ] **Step 5: Rodar testes e verificações**

Run:
```bash
node --test tests/components/footer.test.mjs
rtk npx tsc --noEmit
```
(em `frontend/`)  
Expected: PASS

- [ ] **Step 6: Commit**

```bash
rtk git add frontend/components/Footer.tsx frontend/app/layout.tsx frontend/tests/components/footer.test.mjs
rtk git commit -m "feat(ui): implementar footer global com metricas do acervo e links institucionais"
```

---

### Task 4: Páginas Institucionais (`/como-jogar`, `/sobre`, `/faq`, `/termos`, `/privacidade`)

**Files:**
- Create: `frontend/app/como-jogar/page.tsx`
- Create: `frontend/app/sobre/page.tsx`
- Create: `frontend/app/faq/page.tsx`
- Create: `frontend/app/termos/page.tsx`
- Create: `frontend/app/privacidade/page.tsx`

- [ ] **Step 1: Criar página `frontend/app/como-jogar/page.tsx`**

Implementar visualização do ciclo em 3 passos (*Drafte*, *Entrose*, *Conquiste*), detalhando as 5 rotas, o funcionamento do Modo Desafiante às Cegas, os critérios de entrosamento regional e a tabela completa dos 9 elos de Overall (Ferro até Desafiante com as faixas de rating calibradas).

- [ ] **Step 2: Criar página `frontend/app/sobre/page.tsx`**

Implementar manifesto histórico do FF15 (o "7a0 do LoL"), explicando o objetivo de permitir simulações puristas com dados reais de 2024 de todas as ligas mundiais (LCK, LPL, LEC, LCS, CBLOL), stack técnica e motivação.

- [ ] **Step 3: Criar página `frontend/app/faq/page.tsx`**

Implementar perguntas e respostas estruturadas:
- Como o Overall V2 é calculado?
- Como o entrosamento influencia na probabilidade das partidas?
- Como as zebras/upsets funcionam nas séries MD1/MD3/MD5?
- O FF15 é gratuito?

- [ ] **Step 4: Criar páginas `termos/page.tsx` e `privacidade/page.tsx`**

- `termos/page.tsx`: Termos de uso recreativo, respeito aos direitos autorais da Riot Games sob a política *Legal Jibber Jabber*.
- `privacidade/page.tsx`: Compromisso de privacidade (sem coleta de dados pessoais, sem publicidade, armazenamento exclusivamente local do progresso do draft).

- [ ] **Step 5: Validar compilação TypeScript e lint**

Run:
```bash
rtk npx tsc --noEmit
rtk npm run lint
```
(em `frontend/`)  
Expected: 0 errors, 0 warnings

- [ ] **Step 6: Commit**

```bash
rtk git add frontend/app/como-jogar/page.tsx frontend/app/sobre/page.tsx frontend/app/faq/page.tsx frontend/app/termos/page.tsx frontend/app/privacidade/page.tsx
rtk git commit -m "feat(ui): criar paginas institucionais de guia, sobre, faq, termos e privacidade"
```

---

### Task 5: Interface do Painel Administrativo (`/admin`)

**Files:**
- Create: `frontend/components/admin/AdminAuthModal.tsx`
- Create: `frontend/components/admin/BalancingPanel.tsx`
- Create: `frontend/components/admin/DistributionBar.tsx`
- Create: `frontend/app/admin/page.tsx`
- Modify: `frontend/lib/api.ts` (se necessário para chamadas admin)

- [ ] **Step 1: Criar modal de autenticação `frontend/components/admin/AdminAuthModal.tsx`**

Implementar modal Hextech com input de senha/token administrativo, botão "Acessar Console", persistindo o token validado em `localStorage.getItem("ff15_admin_token")`.

- [ ] **Step 2: Criar `frontend/components/admin/DistributionBar.tsx`**

Componente que recebe os 6 pesos numéricos e renderiza uma barra horizontal segmentada com as cores e percentuais exatos de probabilidade estimada para cada tier de elo na mão de 5 cartas do draft.

- [ ] **Step 3: Criar `frontend/components/admin/BalancingPanel.tsx`**

Implementar:
- Alternador de dificuldade: `Normal` vs `Desafiante (Blind)`.
- Cards com inputs numéricos para os 6 tiers de elo (`Horrível`, `Ruim`, `Mediano`, `Bom`, `Muito Bom`, `Lendário`), atualizando em tempo real a probabilidade percentual.
- Bloco de edição dos parâmetros do Rating V2 (âncora, escala, multiplicadores de ligas e bônus de prêmios).
- Botões de ação com feedback de spinner e mensagem de sucesso:
  - *"Salvar Alterações"*
  - *"Restaurar Padrões"*
  - *"Recomputar Overalls das Cartas (750)"*
  - *"Recomputar Ratings dos Times (150)"*

- [ ] **Step 4: Montar o Shell em `frontend/app/admin/page.tsx`**

Montar o cabeçalho Hextech do Admin com:
- Indicador de status ("● Autenticado") e botão "Desconectar".
- Abas horizontais superiores:
  - `⚖️ Balanceamento & Draft` (renderiza `BalancingPanel`)
  - `👥 Jogadores & Times` (renderiza placeholder com badge "Em breve • Sub-projeto 2")
  - `⚙️ Operações ETL & Seed` (renderiza placeholder com badge "Em breve • Sub-projeto 3")

- [ ] **Step 5: Validar TypeScript, Lint e Testes**

Run:
```bash
rtk npx tsc --noEmit
rtk npm run lint
```
(em `frontend/`)  
Expected: PASS

- [ ] **Step 6: Commit**

```bash
rtk git add frontend/components/admin/ frontend/app/admin/page.tsx
rtk git commit -m "feat(admin): implementar shell administrativo com modal de autenticacao e tela de balanceamento"
```

---

### Task 6: Verificação Completa e Validação End-to-End

**Files:**
- Test: toda a suíte de backend e frontend
- Executar scripts de sincronização de banco se necessário

- [ ] **Step 1: Executar suite completa do backend**

Run: `rtk python -m pytest` (em `backend/`)  
Expected: 468+ PASS, 0 FAIL

- [ ] **Step 2: Executar testes e build de produção do frontend**

Run:
```bash
node --test tests/lib/tiers.test.mjs tests/lib/flags.test.mjs tests/components/footer.test.mjs
rtk npx tsc --noEmit
rtk npm run lint
rtk npm run build
```
(em `frontend/`)  
Expected: 0 erros, build gerado com sucesso

- [ ] **Step 3: Commit e Push**

```bash
rtk git status
rtk git push origin main
```
