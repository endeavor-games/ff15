"""Router do bounded context 'competition' — liga: simula e lê standings/bracket."""
from __future__ import annotations

from fastapi import APIRouter, Body, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from interfaces.api.deps import get_session
from interfaces.api.routers.admin import require_admin_token
from src.competition.application.league_orchestrator import (
    LeagueAlreadySimulated,
    LeagueNotReady,
    LeagueOrchestrator,
    SeasonHasNoTeams,
)
from src.competition.application.ports import PersistedSeries
from src.competition.domain.league import (
    InvalidLeagueSize,
    SeriesResult,
    StandingsCalculator,
    split_groups_from_pairs,
)
from src.competition.infrastructure.sqlalchemy.league_repository import (
    SqlAlchemyLeagueRepository,
)
from src.performance.infrastructure.sqlalchemy.player_season_repository import (
    SqlAlchemyPlayerSeasonRepository,
)
from src.rating.application.rating_service import RatingService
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
from src.roster.domain.entities import TeamSeason
from src.simulation.application.match_simulator import MatchSimulator
from src.simulation.infrastructure.sqlalchemy.chemistry_roster_source import (
    SqlAlchemyChemistryRosterSource,
)
from src.simulation.infrastructure.sqlalchemy.simulated_match_writer import (
    SqlAlchemySimulatedMatchWriter,
)
from src.simulation.infrastructure.sqlalchemy.team_strength_source import (
    SqlAlchemyTeamStrengthSource,
)

router = APIRouter(prefix="/leagues", tags=["competition"])


class SimulateIn(BaseModel):
    # spec §9: o root pode vir do usuário (qualquer int ≥ 0). Limite superior =
    # league_runs.seed é BIGINT; ≥ 2^63 estoura. Fora do range → 422 (Pydantic),
    # consistente com os outros contratos de erro.
    seed: int | None = Field(default=None, ge=0, lt=2**63)


class StandingOut(BaseModel):
    team_season_id: int
    wins: int
    losses: int
    games_won: int
    games_lost: int
    rank: int


class FinalStandingOut(BaseModel):
    team_season_id: int
    standing: int


class TieOut(BaseModel):
    slot: str
    round: int
    team_a_id: int
    team_b_id: int
    winner_id: int
    match_id: int | None = None
    games_a: int | None = None
    games_b: int | None = None


class LeagueResultOut(BaseModel):
    season_id: int
    seed: int
    champion_team_season_id: int
    groups: dict[str, list[StandingOut]]
    playoff: list[TieOut]
    final_standings: list[FinalStandingOut]


def _orchestrator(session: Session) -> LeagueOrchestrator:
    rating = RatingService(
        SqlAlchemyPlayerSeasonRepository(session),
        SqlAlchemyTeamSeasonDirectory(session),
        SqlAlchemyOverallCacheRepo(session),
        card_cache=SqlAlchemyCardOverallCacheRepo(session),
        rating_config=SqlAlchemyRatingConfigRepo(session).get_config(),
    )
    strength = SqlAlchemyTeamStrengthSource(session)
    return LeagueOrchestrator(
        rating,
        MatchSimulator(strength, SqlAlchemyChemistryRosterSource(session)),
        SqlAlchemySimulatedMatchWriter(session, strength),
        SqlAlchemyLeagueRepository(session),
    )


def _standings_out(rows) -> list[StandingOut]:
    return [
        StandingOut(
            team_season_id=s.team_season_id, wins=s.wins, losses=s.losses,
            games_won=s.games_won, games_lost=s.games_lost, rank=s.rank,
        )
        for s in rows
    ]


@router.post("/{season_id}/simulate", response_model=LeagueResultOut)
def simulate_league(
    season_id: int,
    force: bool = False,
    body: SimulateIn = Body(default_factory=SimulateIn),
    session: Session = Depends(get_session),
    x_admin_token: str | None = Header(None),
) -> LeagueResultOut:
    if force:
        # Refazer apaga a liga já simulada, que é a mesma para todo mundo.
        require_admin_token(x_admin_token, None)
    exists = session.scalar(
        select(TeamSeason.id).where(TeamSeason.season_id == season_id).limit(1)
    )
    if exists is None:
        raise HTTPException(status_code=404, detail=f"season {season_id} não existe")
    try:
        result = _orchestrator(session).simulate(season_id, body.seed, force)
        session.commit()
    except IntegrityError as exc:
        # Outra chamada gravou a mesma liga entre a checagem e a gravação.
        session.rollback()
        if "uq_league_runs_season_id" not in str(exc.orig):
            raise
        raise HTTPException(
            status_code=409, detail="season já simulada — refazer exige o token de admin e ?force=true"
        )
    except LeagueAlreadySimulated:
        raise HTTPException(
            status_code=409, detail="season já simulada — refazer exige o token de admin e ?force=true"
        )
    except SeasonHasNoTeams:
        raise HTTPException(status_code=404, detail="season sem times com rating")
    except LeagueNotReady as exc:
        raise HTTPException(
            status_code=422,
            detail={"skipped": [
                {"team_season_id": tid, "reason": r} for tid, r in exc.skipped
            ]},
        )
    except InvalidLeagueSize as exc:
        raise HTTPException(
            status_code=422,
            detail={"n_teams": exc.n_teams, "reason": exc.reason},
        )
    # Relabela os grupos da RESPOSTA pela mesma regra que GET /standings usa
    # (split_groups_from_pairs: o grupo com o menor team_season_id é "A"), pra
    # que a letra bata entre POST e GET. O bracket já foi montado dentro do
    # orquestrador a partir das chaves internas — mexer só no dict de resposta
    # não altera simulação, playoff nem final_standings.
    smallest = min(
        s.team_season_id for rows in result.groups.values() for s in rows
    )
    a_key = next(
        g for g, rows in result.groups.items()
        if any(s.team_season_id == smallest for s in rows)
    )
    resp_groups = (
        result.groups
        if a_key == "A"
        else {"A": result.groups["B"], "B": result.groups["A"]}
    )
    return LeagueResultOut(
        season_id=result.season_id,
        seed=result.seed,
        champion_team_season_id=result.champion_team_season_id,
        groups={g: _standings_out(rows) for g, rows in resp_groups.items()},
        playoff=[
            TieOut(
                slot=t.slot, round=t.round, team_a_id=t.team_a_id,
                team_b_id=t.team_b_id, winner_id=t.winner_id, match_id=t.match_id,
            )
            for t in result.playoff
        ],
        final_standings=[
            FinalStandingOut(team_season_id=tid, standing=st)
            for tid, st in sorted(result.final_standings.items(), key=lambda kv: kv[1])
        ],
    )


def _series_from_persisted(ps: PersistedSeries) -> SeriesResult:
    return SeriesResult(
        team_a_id=ps.team_a_id, team_b_id=ps.team_b_id, winner_id=ps.winner_id,
        games_a=ps.games_a, games_b=ps.games_b,
    )


@router.get("/{season_id}/standings")
def get_standings(
    season_id: int, session: Session = Depends(get_session)
) -> dict:
    repo = SqlAlchemyLeagueRepository(session)
    run = repo.load_run(season_id)
    if run is None:
        raise HTTPException(status_code=404, detail="season não simulada")
    series = repo.load_league_series(season_id)
    group_series = [s for s in series if s.stage == "GROUP"]
    groups = split_groups_from_pairs(
        [(s.team_a_id, s.team_b_id) for s in group_series]
    )
    out_groups: dict[str, list[StandingOut]] = {}
    for label, ids in groups.items():
        results = [
            _series_from_persisted(s)
            for s in group_series
            if s.team_a_id in ids and s.team_b_id in ids
        ]
        out_groups[label] = _standings_out(
            StandingsCalculator.rank(ids, results, run.seed)
        )
    final = sorted(run.final_standings.items(), key=lambda kv: kv[1])
    return {
        "groups": {g: [s.model_dump() for s in rows] for g, rows in out_groups.items()},
        "final_standings": [
            {"team_season_id": tid, "standing": st} for tid, st in final
        ],
    }


@router.get("/{season_id}/bracket")
def get_bracket(
    season_id: int, session: Session = Depends(get_session)
) -> dict:
    repo = SqlAlchemyLeagueRepository(session)
    run = repo.load_run(season_id)
    if run is None:
        raise HTTPException(status_code=404, detail="season não simulada")
    series = [s for s in repo.load_league_series(season_id) if s.stage == "PLAYOFF"]
    slot_by_round: dict[int, list] = {}
    for s in series:
        slot_by_round.setdefault(s.round, []).append(s)
    labels = {1: ["QF1", "QF2"], 2: ["SF1", "SF2"], 3: ["F"]}
    ties = []
    for rnd in sorted(slot_by_round):
        for i, s in enumerate(sorted(slot_by_round[rnd], key=lambda x: x.match_id)):
            ties.append({
                "slot": labels.get(rnd, [f"R{rnd}"])[i] if i < len(labels.get(rnd, [])) else f"R{rnd}-{i}",
                "round": rnd,
                "team_a_id": s.team_a_id,
                "team_b_id": s.team_b_id,
                "winner_id": s.winner_id,
                "match_id": s.match_id,
                "games_a": s.games_a,
                "games_b": s.games_b,
            })
    return {"ties": ties, "champion_team_season_id": run.champion_team_season_id}
