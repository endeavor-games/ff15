from datetime import date

import pytest
from sqlalchemy import select

from scripts.seed.config import SeedConfig
from scripts.seed.generate import generate
from scripts.seed.load import load
from src.competition.application.league_orchestrator import (
    LeagueAlreadySimulated,
    LeagueNotReady,
    LeagueOrchestrator,
    _derive,
)
from src.competition.domain.entities import Match, MatchStage
from src.competition.infrastructure.sqlalchemy.league_repository import (
    SqlAlchemyLeagueRepository,
)
from src.performance.domain.entities import PlayerSeasonProfile
from src.performance.infrastructure.sqlalchemy.player_season_repository import (
    SqlAlchemyPlayerSeasonRepository,
)
from src.rating.application.rating_service import RatingService
from src.rating.infrastructure.sqlalchemy.overall_cache_repo import (
    SqlAlchemyOverallCacheRepo,
)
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

pytestmark = pytest.mark.db


def _orchestrator(session):
    rating = RatingService(
        SqlAlchemyPlayerSeasonRepository(session),
        SqlAlchemyTeamSeasonDirectory(session),
        SqlAlchemyOverallCacheRepo(session),
    )
    strength = SqlAlchemyTeamStrengthSource(session)
    chem = SqlAlchemyChemistryRosterSource(session)
    simulator = MatchSimulator(strength, chem)
    writer = SqlAlchemySimulatedMatchWriter(session, strength)
    repo = SqlAlchemyLeagueRepository(session)
    return LeagueOrchestrator(rating, simulator, writer, repo)


@pytest.fixture
def seeded(db_session):
    # 1 liga, 1 season, 10 times, rosters completos.
    # import_rate=0.0: com uma única região o gerador não consegue sortear
    # uma região de origem distinta para imports (rng.choice sobre lista vazia).
    cfg = SeedConfig(
        regions=("KR",),
        seasons_per_league=1,
        teams_per_season=10,
        import_rate=0.0,
    )
    load(db_session, generate(cfg))
    db_session.flush()
    season_id = db_session.scalar(select(TeamSeason.season_id).limit(1))
    return {"season_id": season_id}


def test_derive_is_deterministic_and_distinct():
    assert _derive(42, "G", 0) == _derive(42, "G", 0)
    assert _derive(42, "G", 0) != _derive(42, "G", 1)
    assert _derive(42, "G", 0) != _derive(42, "P", "QF1")


def test_simulate_full_league(db_session, seeded):
    sid = seeded["season_id"]
    result = _orchestrator(db_session).simulate(sid, seed=42)

    assert result.seed == 42
    assert len(result.groups["A"]) == 5 and len(result.groups["B"]) == 5
    assert len(result.playoff) == 5
    assert sorted(result.final_standings.values()) == list(range(1, 11))
    assert result.final_standings[result.champion_team_season_id] == 1

    matches = list(db_session.scalars(
        select(Match).where(Match.season_id == sid, Match.stage.is_not(None))
    ))
    group_matches = [m for m in matches if m.stage == MatchStage.GROUP]
    playoff_matches = [m for m in matches if m.stage == MatchStage.PLAYOFF]
    assert len(group_matches) == 20 and all(m.round == 0 for m in group_matches)
    assert sorted(m.round for m in playoff_matches) == [1, 1, 2, 2, 3]

    fs = {ts.id: ts.final_standing
          for ts in db_session.query(TeamSeason).filter_by(season_id=sid)}
    assert sorted(fs.values()) == list(range(1, 11))


def test_simulate_is_deterministic(db_session, seeded):
    sid = seeded["season_id"]
    r1 = _orchestrator(db_session).simulate(sid, seed=7)
    _orchestrator(db_session).simulate(sid, seed=7, force=True)
    r2 = _orchestrator(db_session).simulate(sid, seed=7, force=True)
    assert r1.champion_team_season_id == r2.champion_team_season_id
    assert r1.final_standings == r2.final_standings


def test_idempotency_without_force(db_session, seeded):
    sid = seeded["season_id"]
    _orchestrator(db_session).simulate(sid, seed=1)
    with pytest.raises(LeagueAlreadySimulated):
        _orchestrator(db_session).simulate(sid, seed=1)


def test_league_not_ready_when_roster_incomplete(db_session, seeded):
    sid = seeded["season_id"]
    victim_ts = db_session.scalars(
        select(TeamSeason.id)
        .where(TeamSeason.season_id == sid)
        .order_by(TeamSeason.id)
    ).first()
    profs = db_session.scalars(
        select(PlayerSeasonProfile)
        .where(PlayerSeasonProfile.team_season_id == victim_ts)
        .order_by(PlayerSeasonProfile.role)
    ).all()
    # colide a role de um titular com a de outro → uma das 5 roles fica sem
    # ninguém → IncompleteRoster (sem mexer nas FKs de player_champion_pool_pro).
    profs[0].role = profs[1].role
    db_session.flush()

    orch = _orchestrator(db_session)
    with pytest.raises(LeagueNotReady) as ei:
        orch.simulate(sid, seed=1)

    assert isinstance(ei.value.skipped, list)
    assert all(isinstance(t, tuple) and len(t) == 2 for t in ei.value.skipped)
    assert victim_ts in [tid for tid, _ in ei.value.skipped]
    # nada persistido: nenhuma linha em league_runs
    assert SqlAlchemyLeagueRepository(db_session).run_exists(sid) is False


def test_force_preserves_exhibition(db_session, seeded):
    sid = seeded["season_id"]
    orch = _orchestrator(db_session)
    # team_seasons_ranked() só devolve times já ratados (join com o cache);
    # a exhibition é criada antes do simulate/recompute, então buscamos os
    # ids direto da tabela.
    ts_ids = list(db_session.scalars(
        select(TeamSeason.id).where(TeamSeason.season_id == sid).order_by(TeamSeason.id)
    ))
    exhib = Match(season_id=sid, team_season_home_id=ts_ids[0],
                  team_season_away_id=ts_ids[1], match_date=date.today(),
                  winner_team_season_id=ts_ids[0], is_simulated=True)
    db_session.add(exhib)
    db_session.flush()
    exhib_id = exhib.id
    orch.simulate(sid, seed=1)
    _orchestrator(db_session).simulate(sid, seed=2, force=True)
    assert db_session.get(Match, exhib_id) is not None


def test_simulate_and_force_resimulate_keep_real_final_standing_and_card_overalls(
    db_session, seeded
):
    from scripts.recompute_card_overalls.__main__ import run as recompute_cards
    from src.rating.infrastructure.sqlalchemy.card_overall_cache_repo import (
        SqlAlchemyCardOverallCacheRepo,
    )

    sid = seeded["season_id"]

    def real_standings():
        return {ts.id: ts.final_standing
                for ts in db_session.query(TeamSeason).filter_by(season_id=sid)}

    def card_overalls():
        recompute_cards(db_session, sid)
        db_session.flush()
        cache = SqlAlchemyCardOverallCacheRepo(db_session)
        ids = db_session.scalars(select(PlayerSeasonProfile.id)).all()
        return {i: float(cache.get(i).overall) for i in ids}

    real_before = real_standings()
    assert all(v is not None for v in real_before.values())
    cards_before = card_overalls()

    result = _orchestrator(db_session).simulate(sid, seed=1)
    run = SqlAlchemyLeagueRepository(db_session).load_run(sid)
    assert run.final_standings == result.final_standings
    _orchestrator(db_session).simulate(sid, seed=2, force=True)

    assert real_standings() == real_before
    assert card_overalls() == cards_before
