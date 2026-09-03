"""Router do bounded context 'roster'."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from interfaces.api.deps import get_session
from src.roster.infrastructure.sqlalchemy.season_repository import (
    SqlAlchemySeasonRepository,
)

router = APIRouter(prefix="/roster", tags=["roster"])


class SeasonOut(BaseModel):
    id: int
    year: int
    split_name: str
    league: str
    region: str


@router.get("/seasons", response_model=list[SeasonOut])
def list_seasons(session: Session = Depends(get_session)) -> list[SeasonOut]:
    repo = SqlAlchemySeasonRepository(session)
    return [
        SeasonOut(
            id=s.id,
            year=s.year,
            split_name=s.split_name,
            league=s.league.name,
            region=s.league.region.code,
        )
        for s in repo.list_all()
    ]
