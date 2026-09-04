"""Router do bounded context 'roster'."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from interfaces.api.deps import get_session
from src.roster.domain.entities import Season, Team, TeamSeason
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


class TeamSeasonOut(BaseModel):
    id: int
    team_id: int
    team_name: str
    team_acronym: str
    season_id: int
    season_name: str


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


@router.get("/team-seasons", response_model=list[TeamSeasonOut])
def list_team_seasons(session: Session = Depends(get_session)) -> list[TeamSeasonOut]:
    stmt = (
        select(TeamSeason)
        .join(TeamSeason.team)
        .join(TeamSeason.season)
        .options(
            joinedload(TeamSeason.team),
            joinedload(TeamSeason.season).joinedload(Season.league),
        )
        .order_by(Team.name)
    )
    rows = session.scalars(stmt).all()
    return [
        TeamSeasonOut(
            id=ts.id,
            team_id=ts.team_id,
            team_name=ts.team.name,
            team_acronym=ts.team.short_code,
            season_id=ts.season_id,
            season_name=(
                f"{ts.season.league.name} {ts.season.year} {ts.season.split_name}"
                if ts.season and ts.season.league
                else f"{ts.season.year} {ts.season.split_name}"
            ),
        )
        for ts in rows
    ]

