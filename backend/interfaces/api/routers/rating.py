"""Router do bounded context 'rating'."""
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Body, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from interfaces.api.deps import get_session
from src.performance.infrastructure.sqlalchemy.player_season_repository import (
    SqlAlchemyPlayerSeasonRepository,
)
from src.rating.application.card_rating_service import (
    CardNotRated,
    CardRatingService,
    PlayerSeasonNotFound,
)
from src.rating.application.rating_service import (
    EmptyCohort,
    RatingService,
    SeasonHasNoData,
    TeamSeasonNotFound,
)
from src.rating.domain.services import IncompleteRoster
from src.rating.infrastructure.sqlalchemy.card_directory import SqlAlchemyCardDirectory
from src.rating.infrastructure.sqlalchemy.card_overall_cache_repo import (
    SqlAlchemyCardOverallCacheRepo,
)
from src.rating.infrastructure.sqlalchemy.overall_cache_repo import (
    SqlAlchemyOverallCacheRepo,
)
from src.rating.infrastructure.sqlalchemy.rating_repo import SqlAlchemyRatingConfigRepo
from src.rating.infrastructure.sqlalchemy.team_season_directory import (
    SqlAlchemyTeamSeasonDirectory,
)

router = APIRouter(prefix="/rating", tags=["rating"])


class TeamOverallOut(BaseModel):
    team_season_id: int
    geral: float
    role_overalls: dict[str, float]
    from_cache: bool


class CardOverallOut(BaseModel):
    player_season_id: int
    overall: float
    cohort_size: int
    role: str
    computed_at: datetime


class RecomputeIn(BaseModel):
    season_id: int | None = None


class SkippedOut(BaseModel):
    team_season_id: int
    reason: str


class RecomputeOut(BaseModel):
    recomputed: int
    skipped: list[SkippedOut]


def _service(session: Session) -> RatingService:
    return RatingService(
        SqlAlchemyPlayerSeasonRepository(session),
        SqlAlchemyTeamSeasonDirectory(session),
        SqlAlchemyOverallCacheRepo(session),
        card_cache=SqlAlchemyCardOverallCacheRepo(session),
        rating_config=SqlAlchemyRatingConfigRepo(session).get_config(),
    )


@router.get("/team-seasons/{team_season_id}", response_model=TeamOverallOut)
def get_team_season_overall(
    team_season_id: int, session: Session = Depends(get_session)
) -> TeamOverallOut:
    try:
        rated = _service(session).get(team_season_id)
    except TeamSeasonNotFound:
        raise HTTPException(
            status_code=404, detail=f"team_season {team_season_id} não existe"
        )
    except SeasonHasNoData:
        raise HTTPException(status_code=404, detail="season sem player_seasons")
    except IncompleteRoster as e:
        raise HTTPException(
            status_code=422, detail={"missing_roles": [r.value for r in e.missing_roles]}
        )
    except EmptyCohort as e:
        raise HTTPException(
            status_code=422, detail={"empty_cohort_role": e.role.value}
        )
    session.commit()
    return TeamOverallOut(
        team_season_id=rated.overall.team_season_id,
        geral=rated.overall.geral.value,
        role_overalls={r.value: o.value for r, o in rated.overall.role_overalls.items()},
        from_cache=rated.from_cache,
    )


@router.get("/cards/{player_season_id}", response_model=CardOverallOut)
def get_card_overall(
    player_season_id: int, session: Session = Depends(get_session)
) -> CardOverallOut:
    service = CardRatingService(
        SqlAlchemyPlayerSeasonRepository(session),
        SqlAlchemyCardDirectory(session),
        SqlAlchemyCardOverallCacheRepo(session),
    )
    try:
        card = service.get(player_season_id)
    except PlayerSeasonNotFound:
        raise HTTPException(
            status_code=404, detail=f"player_season {player_season_id} não existe"
        ) from None
    except CardNotRated:
        raise HTTPException(
            status_code=409,
            detail="carta ainda não avaliada — rode python -m scripts.recompute_card_overalls",
        ) from None
    return CardOverallOut(
        player_season_id=card.player_season_id,
        overall=card.overall,
        cohort_size=card.cohort_size,
        role=card.role.value,
        computed_at=card.computed_at,
    )


@router.post("/recompute", response_model=RecomputeOut)
def recompute(
    body: RecomputeIn = Body(default_factory=RecomputeIn),
    session: Session = Depends(get_session),
) -> RecomputeOut:
    report = _service(session).recompute(body.season_id)
    session.commit()
    return RecomputeOut(
        recomputed=report.recomputed,
        skipped=[
            SkippedOut(team_season_id=s.team_season_id, reason=s.reason)
            for s in report.skipped
        ],
    )
