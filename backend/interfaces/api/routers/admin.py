from __future__ import annotations

import hmac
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
from src.shared_kernel.config import get_settings


def require_admin_token(
    x_admin_token: str | None = Header(None),
    authorization: str | None = Header(None),
) -> str:
    expected_token = get_settings().admin_token
    if not expected_token:
        # Fail closed: sem ADMIN_TOKEN configurado, nenhuma rota admin responde.
        raise HTTPException(
            status_code=503,
            detail="ADMIN_TOKEN não configurada — painel administrativo desabilitado.",
        )
    token = x_admin_token
    if not token and authorization:
        parts = authorization.split()
        if len(parts) == 2 and parts[0].lower() == "bearer":
            token = parts[1]
    if not token or not hmac.compare_digest(token, expected_token):
        raise HTTPException(
            status_code=401,
            detail="Credencial administrativa inválida ou ausente.",
        )
    return token


router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(require_admin_token)],
)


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


@router.get("/config/rarity")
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


@router.put("/config/rarity/{difficulty}")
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


@router.get("/config/rating")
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


@router.put("/config/rating")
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


@router.post("/config/reset")
def reset_config(session: Session = Depends(get_session)) -> dict[str, str]:
    pool_repo = SqlAlchemyCardPoolRepo(session)
    pool_repo.save_rarity_config("normal", DEFAULT_DRAFT_RARITY)
    pool_repo.save_rarity_config("challenger", CHALLENGER_DRAFT_RARITY)

    rating_repo = SqlAlchemyRatingConfigRepo(session)
    rating_repo.save_config(DEFAULT_RATING_V2_CONFIG)
    session.commit()
    return {"status": "success", "message": "Configurações restauradas para os padrões calibrados"}


@router.post("/recompute/cards")
def trigger_recompute_cards(session: Session = Depends(get_session)) -> dict[str, Any]:
    t0 = time.perf_counter()
    report = recompute_card_overalls(session, season_id=None, version=2)
    session.commit()
    duration_ms = round((time.perf_counter() - t0) * 1000)
    count = getattr(report, "recomputed", 0)
    return {"status": "success", "entity": "cards", "recomputed": count, "duration_ms": duration_ms}


@router.post("/recompute/ratings")
def trigger_recompute_ratings(session: Session = Depends(get_session)) -> dict[str, Any]:
    t0 = time.perf_counter()
    report = recompute_ratings(session, season_id=None, version=2)
    session.commit()
    duration_ms = round((time.perf_counter() - t0) * 1000)
    count = getattr(report, "recomputed", 0)
    return {"status": "success", "entity": "teams", "recomputed": count, "duration_ms": duration_ms}

