"""Router do bounded context 'simulation'."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from interfaces.api.deps import get_session
from src.rating.application.rating_service import (
    EmptyCohort,
    SeasonHasNoData,
    TeamSeasonNotFound,
)
from src.rating.domain.services import IncompleteRoster
from src.shared_kernel.value_objects import MatchFormat
from src.simulation.application.match_simulator import MatchSimulator
from src.simulation.application.ports import lineup
from src.simulation.domain.entities import GameNarrative
from src.simulation.infrastructure.sqlalchemy.chemistry_roster_source import (
    SqlAlchemyChemistryRosterSource,
)
from src.simulation.infrastructure.sqlalchemy.simulated_match_writer import (
    SqlAlchemySimulatedMatchWriter,
)
from src.simulation.infrastructure.sqlalchemy.team_strength_source import (
    SqlAlchemyTeamStrengthSource,
)

router = APIRouter(prefix="/simulation", tags=["simulation"])


class SimulateIn(BaseModel):
    team_season_a_id: int
    team_season_b_id: int
    match_format: MatchFormat = MatchFormat.BO3
    seed: int | None = Field(default=None, ge=0, lt=2**63)


class GameOut(BaseModel):
    game_number: int
    blue_side_team_season_id: int
    winner_team_season_id: int


class SimulateOut(BaseModel):
    match_id: int
    seed: int
    winner_team_season_id: int
    wins_a: int
    wins_b: int
    chemistry_modifier_a: float
    chemistry_modifier_b: float
    games: list[GameOut]
    narrative_log: list[str]
    games_narrative: list[GameNarrative]
    rosters: dict[str, list[dict]]


@router.post("/matches", response_model=SimulateOut)
def simulate_match(
    body: SimulateIn, session: Session = Depends(get_session)
) -> SimulateOut:
    a, b = body.team_season_a_id, body.team_season_b_id
    if a == b:
        raise HTTPException(status_code=422, detail="team_season A e B são o mesmo")

    strength = SqlAlchemyTeamStrengthSource(session)
    chem = SqlAlchemyChemistryRosterSource(session)
    writer = SqlAlchemySimulatedMatchWriter(session, strength)

    try:
        sim = MatchSimulator(strength, chem).simulate(a, b, body.match_format, body.seed)
        rosters = {"a": lineup(chem.roster(a)), "b": lineup(chem.roster(b))}
        match_id = writer.persist(sim)
    except TeamSeasonNotFound:
        raise HTTPException(status_code=404, detail="team_season não existe")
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

    return SimulateOut(
        match_id=match_id,
        seed=sim.seed,
        winner_team_season_id=(a if sim.winner_is_a else b),
        wins_a=sim.wins_a,
        wins_b=sim.wins_b,
        chemistry_modifier_a=sim.chemistry_modifier_a,
        chemistry_modifier_b=sim.chemistry_modifier_b,
        games=[
            GameOut(
                game_number=g.game_number,
                blue_side_team_season_id=(a if g.blue_side_is_a else b),
                winner_team_season_id=(a if g.winner_is_a else b),
            )
            for g in sim.games
        ],
        narrative_log=sim.narrative_log,
        games_narrative=sim.games_narrative,
        rosters=rosters,
    )
