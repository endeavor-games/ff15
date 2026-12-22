"""Router do bounded context 'manager' — o loop de draft da run."""
from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException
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
from src.manager.application.tournament_service import (
    NotEnoughOpponents,
    RunNotFound as TournamentRunNotFound,
    TournamentAlreadyCompleted,
    TournamentAlreadyExists,
    TournamentNotFound,
    TournamentService,
    TournamentStartInvalidStatus,
)
from src.manager.domain.entities import ManagerRunTournament
from src.manager.domain.tournament import TournamentMatch
from src.manager.infrastructure.sqlalchemy.card_pool_repo import SqlAlchemyCardPoolRepo
from src.manager.infrastructure.sqlalchemy.run_repo import SqlAlchemyRunRepo
from src.manager.infrastructure.sqlalchemy.tournament_repo import SqlAlchemyTournamentRepo
from src.shared_kernel.value_objects import Role
from src.simulation.infrastructure.sqlalchemy.chemistry_roster_source import (
    SqlAlchemyChemistryRosterSource,
)
from src.simulation.infrastructure.sqlalchemy.team_strength_source import (
    SqlAlchemyTeamStrengthSource,
)

router = APIRouter(prefix="/runs", tags=["manager"])

# Id anônimo gerado no navegador. Quem o conhece joga as runs dele, então nunca volta na resposta.
PlayerId = Annotated[UUID, Header(alias="X-Player-Id")]


class StartRunIn(BaseModel):
    seed: int | None = Field(default=None, ge=0, lt=2**63)
    difficulty: Literal["normal", "challenger"] = Field(default="normal")


class PickIn(BaseModel):
    player_season_id: int


class CardOut(BaseModel):
    player_season_id: int
    handle: str
    role: str
    overall: float | None = None
    cohort_size: int = 0
    team_name: str
    season_year: int
    season_split: str
    region_code: str
    country: str | None = None
    league: str


class SlotOut(BaseModel):
    role: str
    picked: CardOut | None


class TeamSummaryOut(BaseModel):
    overall: float
    chemistry: float


class RunOut(BaseModel):
    id: int
    seed: int
    status: str
    difficulty: str = "normal"
    round: int
    rerolls_remaining: int
    slots: list[SlotOut]
    hand: list[CardOut] | None
    team: TeamSummaryOut | None = None


class RunSummaryOut(BaseModel):
    id: int
    seed: int
    status: str
    difficulty: str = "normal"
    created_at: datetime


class TournamentTeamOut(BaseModel):
    id: int
    name: str
    is_user: bool
    overall: float
    chemistry: float
    team_season_id: int | None = None


class TournamentMatchOut(BaseModel):
    id: str
    phase: str
    round_num: int
    group_name: str | None = None
    team_a_id: int
    team_b_id: int
    match_format: str
    played: bool
    winner_id: int | None = None
    score_a: int = 0
    score_b: int = 0
    narrative_log: list[str] | None = None
    games_narrative: list[dict] | None = None
    rosters: dict | None = None


class GroupStandingOut(BaseModel):
    team_id: int
    team_name: str
    is_user: bool
    wins: int
    losses: int
    game_diff: int
    rank: int


class TournamentStateOut(BaseModel):
    phase: str
    current_round: int
    teams: list[TournamentTeamOut]
    matches: list[TournamentMatchOut]
    standings: dict[str, list[GroupStandingOut]]
    champion_id: int | None = None
    user_final_rank: str | None = None


class TournamentOut(BaseModel):
    id: int
    run_id: int
    current_phase: str
    current_round: int
    state_data: TournamentStateOut
    created_at: datetime
    updated_at: datetime


class PlayRoundOut(BaseModel):
    tournament: TournamentOut
    last_user_match: TournamentMatchOut | None


def _service(session: Session, player_id: UUID) -> RunService:
    return RunService(SqlAlchemyRunRepo(session, player_id), SqlAlchemyCardPoolRepo(session))


def _card_out(c: Card | None, hide_overall: bool = False) -> CardOut | None:
    if c is None:
        return None
    return CardOut(
        player_season_id=c.player_season_id,
        handle=c.handle,
        role=c.role.value,
        overall=None if hide_overall else c.overall,
        cohort_size=0 if hide_overall else c.cohort_size,
        team_name=c.team_name,
        season_year=c.season_year,
        season_split=c.season_split,
        region_code=c.region_code,
        country=c.country,
        league=c.league,
    )


def _run_out(session: Session, player_id: UUID, v: RunView) -> RunOut:
    is_blind = (v.difficulty == "challenger" and v.status == "DRAFTING")
    picked_ids = [s.picked.player_season_id for s in v.slots if s.picked is not None]
    team = None
    if len(picked_ids) == len(v.slots):
        summary = _tournament_service(session, player_id).team_summary(picked_ids)
        team = TeamSummaryOut(overall=summary.overall, chemistry=summary.chemistry)
    return RunOut(
        id=v.id,
        seed=v.seed,
        status=v.status,
        difficulty=v.difficulty,
        round=v.round,
        rerolls_remaining=v.rerolls_remaining,
        slots=[
            SlotOut(
                role=s.role.value,
                picked=_card_out(s.picked, hide_overall=is_blind),
            )
            for s in v.slots
        ],
        hand=None if v.hand is None else [_card_out(c, hide_overall=is_blind) for c in v.hand],
        team=team,
    )


@router.post("", response_model=RunOut)
def start_run(
    player_id: PlayerId,
    body: StartRunIn | None = None,
    session: Session = Depends(get_session),
) -> RunOut:
    seed = body.seed if body else None
    difficulty = body.difficulty if body and body.difficulty else "normal"
    out = _run_out(session, player_id, _service(session, player_id).start_run(seed, difficulty=difficulty))
    session.commit()
    return out


@router.get("", response_model=list[RunSummaryOut])
def list_runs(
    player_id: PlayerId, session: Session = Depends(get_session)
) -> list[RunSummaryOut]:
    return [
        RunSummaryOut(
            id=r.id,
            seed=r.seed,
            status=r.status,
            difficulty=r.difficulty,
            created_at=r.created_at,
        )
        for r in _service(session, player_id).list_runs()
    ]


@router.get("/{run_id}", response_model=RunOut)
def get_run(
    run_id: int, player_id: PlayerId, session: Session = Depends(get_session)
) -> RunOut:
    try:
        return _run_out(session, player_id, _service(session, player_id).get_run(run_id))
    except RunNotFound:
        raise HTTPException(status_code=404, detail="run não existe") from None


@router.post("/{run_id}/pick", response_model=RunOut)
def pick(
    run_id: int, body: PickIn, player_id: PlayerId, session: Session = Depends(get_session)
) -> RunOut:
    try:
        out = _run_out(session, player_id, _service(session, player_id).pick(run_id, body.player_season_id))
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
    run_id: int,
    role: Role,
    body: PickIn,
    player_id: PlayerId,
    session: Session = Depends(get_session),
) -> RunOut:
    try:
        out = _run_out(session, player_id, _service(session, player_id).pick(run_id, body.player_season_id, role))
        session.commit()
        return out
    except RunNotFound:
        raise HTTPException(status_code=404, detail="run não existe") from None
    except (RunNotDrafting, SlotAlreadyPicked) as e:
        raise HTTPException(status_code=409, detail=str(e)) from None
    except (CardNotInPack, CardNotInHand) as e:
        raise HTTPException(status_code=422, detail=str(e)) from None


@router.post("/{run_id}/reroll", response_model=RunOut)
def reroll(
    run_id: int, player_id: PlayerId, session: Session = Depends(get_session)
) -> RunOut:
    try:
        out = _run_out(session, player_id, _service(session, player_id).reroll(run_id))
        session.commit()
        return out
    except RunNotFound:
        raise HTTPException(status_code=404, detail="run não existe") from None
    except (RunNotDrafting, SlotAlreadyPicked, NoRerollsLeft) as e:
        raise HTTPException(status_code=409, detail=str(e)) from None


@router.post("/{run_id}/slots/{role}/reroll", response_model=RunOut, deprecated=True)
def reroll_slot_deprecated(
    run_id: int, role: Role, player_id: PlayerId, session: Session = Depends(get_session)
) -> RunOut:
    try:
        out = _run_out(session, player_id, _service(session, player_id).reroll(run_id, role))
        session.commit()
        return out
    except RunNotFound:
        raise HTTPException(status_code=404, detail="run não existe") from None
    except (RunNotDrafting, SlotAlreadyPicked, NoRerollsLeft) as e:
        raise HTTPException(status_code=409, detail=str(e)) from None


def _tournament_service(session: Session, player_id: UUID) -> TournamentService:
    return TournamentService(
        runs=SqlAlchemyRunRepo(session, player_id),
        tournaments=SqlAlchemyTournamentRepo(session),
        cards=SqlAlchemyCardPoolRepo(session),
        strength_source=SqlAlchemyTeamStrengthSource(session),
        chemistry_source=SqlAlchemyChemistryRosterSource(session),
    )


def _tournament_out(t: ManagerRunTournament) -> TournamentOut:
    return TournamentOut(
        id=t.id,
        run_id=t.run_id,
        current_phase=t.current_phase,
        current_round=t.current_round,
        state_data=TournamentStateOut(**t.state_data),
        created_at=t.created_at,
        updated_at=t.updated_at,
    )


def _match_out(m: TournamentMatch | None) -> TournamentMatchOut | None:
    if m is None:
        return None
    return TournamentMatchOut(
        id=m.id,
        phase=m.phase,
        round_num=m.round_num,
        group_name=m.group_name,
        team_a_id=m.team_a_id,
        team_b_id=m.team_b_id,
        match_format=m.match_format,
        played=m.played,
        winner_id=m.winner_id,
        score_a=m.score_a,
        score_b=m.score_b,
        narrative_log=m.narrative_log,
        games_narrative=m.games_narrative,
        rosters=m.rosters,
    )


@router.post("/{run_id}/tournament/start", response_model=TournamentOut)
def start_tournament(
    run_id: int, player_id: PlayerId, session: Session = Depends(get_session)
) -> TournamentOut:
    try:
        out = _tournament_out(_tournament_service(session, player_id).start_tournament(run_id))
        session.commit()
        return out
    except (RunNotFound, TournamentRunNotFound):
        raise HTTPException(status_code=404, detail="run não existe") from None
    except (TournamentStartInvalidStatus, TournamentAlreadyExists) as e:
        raise HTTPException(status_code=409, detail=str(e)) from None
    except NotEnoughOpponents as e:
        raise HTTPException(status_code=422, detail=str(e)) from None


@router.get("/{run_id}/tournament", response_model=TournamentOut)
def get_tournament(
    run_id: int, player_id: PlayerId, session: Session = Depends(get_session)
) -> TournamentOut:
    try:
        return _tournament_out(_tournament_service(session, player_id).get_tournament(run_id))
    except (TournamentNotFound, RunNotFound, TournamentRunNotFound):
        raise HTTPException(status_code=404, detail="torneio não existe") from None


@router.post("/{run_id}/tournament/play-round", response_model=PlayRoundOut)
def play_tournament_round(
    run_id: int, player_id: PlayerId, session: Session = Depends(get_session)
) -> PlayRoundOut:
    try:
        res = _tournament_service(session, player_id).play_next_round(run_id)
        session.commit()
        return PlayRoundOut(
            tournament=_tournament_out(res.tournament),
            last_user_match=_match_out(res.last_user_match),
        )
    except (RunNotFound, TournamentRunNotFound, TournamentNotFound):
        raise HTTPException(status_code=404, detail="run ou torneio não existe") from None
    except TournamentAlreadyCompleted as e:
        raise HTTPException(status_code=409, detail=str(e)) from None

