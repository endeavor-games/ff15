"""Router do bounded context 'manager' — o loop de draft da run."""
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from interfaces.api.deps import get_session
from src.manager.application.ports import Card
from src.manager.application.run_service import (
    CardNotInHand,
    CardNotInPack,
    NoRerollsLeft,
    RunNotDrafting,
    RunNotFound,
    RunService,
    RunView,
    SlotAlreadyPicked,
)
from src.manager.infrastructure.sqlalchemy.card_pool_repo import SqlAlchemyCardPoolRepo
from src.manager.infrastructure.sqlalchemy.run_repo import SqlAlchemyRunRepo
from src.shared_kernel.value_objects import Role

router = APIRouter(prefix="/runs", tags=["manager"])


class StartRunIn(BaseModel):
    seed: int | None = Field(default=None, ge=0, lt=2**63)


class PickIn(BaseModel):
    player_season_id: int


class CardOut(BaseModel):
    player_season_id: int
    handle: str
    role: str
    overall: float
    cohort_size: int
    team_name: str
    season_year: int
    season_split: str
    region_code: str


class SlotOut(BaseModel):
    role: str
    picked: CardOut | None


class RunOut(BaseModel):
    id: int
    seed: int
    status: str
    round: int
    rerolls_remaining: int
    slots: list[SlotOut]
    hand: list[CardOut] | None


class RunSummaryOut(BaseModel):
    id: int
    seed: int
    status: str
    created_at: datetime


def _service(session: Session) -> RunService:
    return RunService(SqlAlchemyRunRepo(session), SqlAlchemyCardPoolRepo(session))


def _card_out(c: Card | None) -> CardOut | None:
    if c is None:
        return None
    return CardOut(
        player_season_id=c.player_season_id, handle=c.handle, role=c.role.value,
        overall=c.overall, cohort_size=c.cohort_size, team_name=c.team_name,
        season_year=c.season_year, season_split=c.season_split,
        region_code=c.region_code,
    )


def _run_out(v: RunView) -> RunOut:
    return RunOut(
        id=v.id,
        seed=v.seed,
        status=v.status,
        round=v.round,
        rerolls_remaining=v.rerolls_remaining,
        slots=[
            SlotOut(
                role=s.role.value,
                picked=_card_out(s.picked),
            )
            for s in v.slots
        ],
        hand=None if v.hand is None else [_card_out(c) for c in v.hand],
    )


@router.post("", response_model=RunOut)
def start_run(body: StartRunIn, session: Session = Depends(get_session)) -> RunOut:
    out = _run_out(_service(session).start_run(body.seed))
    session.commit()
    return out


@router.get("", response_model=list[RunSummaryOut])
def list_runs(session: Session = Depends(get_session)) -> list[RunSummaryOut]:
    return [
        RunSummaryOut(id=r.id, seed=r.seed, status=r.status, created_at=r.created_at)
        for r in _service(session).list_runs()
    ]


@router.get("/{run_id}", response_model=RunOut)
def get_run(run_id: int, session: Session = Depends(get_session)) -> RunOut:
    try:
        return _run_out(_service(session).get_run(run_id))
    except RunNotFound:
        raise HTTPException(status_code=404, detail="run não existe") from None


@router.post("/{run_id}/pick", response_model=RunOut)
def pick(run_id: int, body: PickIn, session: Session = Depends(get_session)) -> RunOut:
    try:
        out = _run_out(_service(session).pick(run_id, body.player_season_id))
        session.commit()
        return out
    except RunNotFound:
        raise HTTPException(status_code=404, detail="run não existe") from None
    except (RunNotDrafting, SlotAlreadyPicked) as e:
        raise HTTPException(status_code=409, detail=str(e)) from None
    except (CardNotInPack, CardNotInHand) as e:
        raise HTTPException(status_code=422, detail=str(e)) from None


@router.post("/{run_id}/slots/{role}/pick", response_model=RunOut, deprecated=True)
def pick_slot_deprecated(
    run_id: int, role: Role, body: PickIn, session: Session = Depends(get_session)
) -> RunOut:
    try:
        out = _run_out(_service(session).pick(run_id, body.player_season_id, role))
        session.commit()
        return out
    except RunNotFound:
        raise HTTPException(status_code=404, detail="run não existe") from None
    except (RunNotDrafting, SlotAlreadyPicked) as e:
        raise HTTPException(status_code=409, detail=str(e)) from None
    except (CardNotInPack, CardNotInHand) as e:
        raise HTTPException(status_code=422, detail=str(e)) from None


@router.post("/{run_id}/reroll", response_model=RunOut)
def reroll(run_id: int, session: Session = Depends(get_session)) -> RunOut:
    try:
        out = _run_out(_service(session).reroll(run_id))
        session.commit()
        return out
    except RunNotFound:
        raise HTTPException(status_code=404, detail="run não existe") from None
    except (RunNotDrafting, SlotAlreadyPicked, NoRerollsLeft) as e:
        raise HTTPException(status_code=409, detail=str(e)) from None


@router.post("/{run_id}/slots/{role}/reroll", response_model=RunOut, deprecated=True)
def reroll_slot_deprecated(
    run_id: int, role: Role, session: Session = Depends(get_session)
) -> RunOut:
    try:
        out = _run_out(_service(session).reroll(run_id, role))
        session.commit()
        return out
    except RunNotFound:
        raise HTTPException(status_code=404, detail="run não existe") from None
    except (RunNotDrafting, SlotAlreadyPicked, NoRerollsLeft) as e:
        raise HTTPException(status_code=409, detail=str(e)) from None
