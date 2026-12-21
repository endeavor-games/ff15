from __future__ import annotations

import pytest

from src.manager.infrastructure.sqlalchemy.run_repo import SqlAlchemyRunRepo
from src.manager.infrastructure.sqlalchemy.tournament_repo import SqlAlchemyTournamentRepo

pytestmark = pytest.mark.db


def test_tournament_repo_create_and_get(db_session):
    run_repo = SqlAlchemyRunRepo(db_session)
    run = run_repo.create(seed=42)
    db_session.flush()

    tourney_repo = SqlAlchemyTournamentRepo(db_session)
    assert tourney_repo.get_by_run_id(run.id) is None

    created = tourney_repo.create(
        run_id=run.id,
        current_phase="GROUPS",
        current_round=1,
        state_data={"teams": [], "matches": []},
    )
    db_session.flush()

    assert created.id is not None
    assert created.run_id == run.id
    assert created.current_phase == "GROUPS"
    assert created.current_round == 1

    fetched = tourney_repo.get_by_run_id(run.id)
    assert fetched is not None
    assert fetched.id == created.id
    assert fetched.state_data == {"teams": [], "matches": []}


def test_tournament_repo_save_update(db_session):
    run_repo = SqlAlchemyRunRepo(db_session)
    run = run_repo.create(seed=42)
    db_session.flush()

    tourney_repo = SqlAlchemyTournamentRepo(db_session)
    tourney = tourney_repo.create(
        run_id=run.id,
        current_phase="GROUPS",
        current_round=1,
        state_data={"phase": "GROUPS"},
    )
    db_session.flush()

    tourney.current_phase = "QUARTERS"
    tourney.current_round = 1
    tourney.state_data = {"phase": "QUARTERS"}
    tourney_repo.save(tourney)
    db_session.flush()

    reloaded = tourney_repo.get_by_run_id(run.id)
    assert reloaded.current_phase == "QUARTERS"
    assert reloaded.state_data == {"phase": "QUARTERS"}


def test_tournament_repo_sample_opponent_fallback(db_session):
    tourney_repo = SqlAlchemyTournamentRepo(db_session)
    # If no team_seasons exist in db_session, fallback returns synthetic IDs
    opponents = tourney_repo.sample_opponent_team_seasons(count=7, seed=42)
    assert len(opponents) == 7


def test_tournament_repo_get_player_roster_data_empty_or_missing(db_session):
    tourney_repo = SqlAlchemyTournamentRepo(db_session)
    assert tourney_repo.get_player_roster_data([]) == []

    # Non-existent player_season_id returns fallback roster dict
    roster = tourney_repo.get_player_roster_data([999999])
    assert len(roster) == 1
    assert roster[0]["team_id"] == 0
    assert roster[0]["country"] == "BR"


def test_tournament_repo_sample_opponents_unique_franchises(db_session):
    from datetime import date

    from src.performance.domain.entities import PlayerSeasonProfile
    from src.rating.domain.entities import TeamSeasonOverall
    from src.roster.domain.entities import League, Player, Region, Season, Team, TeamSeason
    from src.shared_kernel.value_objects import Role

    # Setup region, league, seasons
    reg = Region(id=901, code="KR", name="Korea")
    league = League(id=901, name="LCK", region_id=901)
    s1 = Season(id=901, league_id=901, year=2023, split_name="Spring", patch_start="13.1", patch_end="13.10", start_date=date(2023, 1, 1), end_date=date(2023, 4, 30))
    s2 = Season(id=902, league_id=901, year=2024, split_name="Spring", patch_start="14.1", patch_end="14.10", start_date=date(2024, 1, 1), end_date=date(2024, 4, 30))
    db_session.add_all([reg, league, s1, s2])
    db_session.flush()

    # Create 8 distinct teams, but team 1 has TWO seasons (e.g. LOUD 2023 and LOUD 2024)
    teams = [Team(id=910 + i, name=f"Team {i}", short_code=f"T{i}", region_id=901) for i in range(8)]
    db_session.add_all(teams)
    db_session.flush()

    # Team 0 has two seasons: ts 950 and ts 951
    # Teams 1..7 have one season: ts 952..958
    team_seasons = [
        TeamSeason(id=950, team_id=910, season_id=901),
        TeamSeason(id=951, team_id=910, season_id=902),
    ] + [TeamSeason(id=952 + i, team_id=911 + i, season_id=901) for i in range(7)]
    db_session.add_all(team_seasons)
    db_session.flush()

    # Add 5 players with real_name for each team_season
    roles = [Role.TOP, Role.JUNGLE, Role.MID, Role.ADC, Role.SUPPORT]
    p_id = 9000
    ps_id = 9000
    players = []
    for _ in range(len(team_seasons) * len(roles)):
        players.append(Player(id=p_id, handle=f"P_{p_id}", real_name=f"Real {p_id}", country="KR"))
        p_id += 1
    db_session.add_all(players)
    db_session.flush()

    p_idx = 0
    for ts in team_seasons:
        # Give Team 0 season 951 higher overall than 950
        ov_val = 85.0 if ts.id == 951 else 80.0
        tso = TeamSeasonOverall(team_season_id=ts.id, geral=ov_val, role_overalls={}, source_watermark="2024-01-01T00:00:00Z")
        db_session.add(tso)
        for role in roles:
            ps = PlayerSeasonProfile(
                id=ps_id,
                player_id=players[p_idx].id,
                team_season_id=ts.id,
                role=role,
                kda=3.0,
                cs_per_min=8.0,
                gold_share=0.2,
                kill_participation=0.6,
                damage_share=0.2,
                vision_score_per_min=1.0,
                consistency_score=0.8,
            )
            db_session.add(ps)
            ps_id += 1
            p_idx += 1
    db_session.flush()

    tourney_repo = SqlAlchemyTournamentRepo(db_session)
    sampled = tourney_repo.sample_opponent_team_seasons(count=7, seed=42)
    assert len(sampled) == 7

    # Verify that Team 0 is only sampled AT MOST ONCE
    sampled_ts = db_session.query(TeamSeason).filter(TeamSeason.id.in_(sampled)).all()
    sampled_team_ids = [ts.team_id for ts in sampled_ts]
    assert len(sampled_team_ids) == len(set(sampled_team_ids)), "Duplicate franchise sampled!"
    # And specifically for Team 0, it should pick season 951 (the higher overall one)
    if 910 in sampled_team_ids:
        assert 951 in sampled
        assert 950 not in sampled


def test_tournament_repo_sample_opponents_unique_team_names_and_codes(db_session):
    from datetime import date

    from src.performance.domain.entities import PlayerSeasonProfile
    from src.rating.domain.entities import TeamSeasonOverall
    from src.roster.domain.entities import League, Player, Region, Season, Team, TeamSeason
    from src.shared_kernel.value_objects import Role

    reg1 = Region(id=981, code="SA", name="South America")
    reg2 = Region(id=982, code="LLA", name="LLA")
    league = League(id=981, name="CBLOL", region_id=981)
    s1 = Season(id=981, league_id=981, year=2024, split_name="Split 1", patch_start="14.1", patch_end="14.10", start_date=date(2024, 1, 1), end_date=date(2024, 4, 30))
    db_session.add_all([reg1, reg2, league, s1])
    db_session.flush()

    # Create 8 teams across regions, but two share the same name ("LOUD")
    t_loud_1 = Team(id=9810, name="LOUD", short_code="LOUD", region_id=981)
    t_loud_2 = Team(id=9811, name="LOUD", short_code="LOU", region_id=982)
    other_teams = [Team(id=9812 + i, name=f"Team {i}", short_code=f"T{i}", region_id=981) for i in range(6)]
    db_session.add_all([t_loud_1, t_loud_2] + other_teams)
    db_session.flush()

    team_seasons = [TeamSeason(id=9850 + i, team_id=t.id, season_id=981) for i, t in enumerate([t_loud_1, t_loud_2] + other_teams)]
    db_session.add_all(team_seasons)
    db_session.flush()

    roles = [Role.TOP, Role.JUNGLE, Role.MID, Role.ADC, Role.SUPPORT]
    p_id = 98000
    players = []
    for _ in range(len(team_seasons) * len(roles)):
        players.append(Player(id=p_id, handle=f"P_{p_id}", real_name=f"Real {p_id}", country="BR"))
        p_id += 1
    db_session.add_all(players)
    db_session.flush()

    p_idx = 0
    ps_id = 98000
    for ts in team_seasons:
        tso = TeamSeasonOverall(team_season_id=ts.id, geral=75.0, role_overalls={}, source_watermark="2024-01-01T00:00:00Z")
        db_session.add(tso)
        for role in roles:
            ps = PlayerSeasonProfile(
                id=ps_id,
                player_id=players[p_idx].id,
                team_season_id=ts.id,
                role=role,
                kda=3.0,
                cs_per_min=8.0,
                gold_share=0.2,
                kill_participation=0.6,
                damage_share=0.2,
                vision_score_per_min=1.0,
                consistency_score=0.8,
            )
            db_session.add(ps)
            ps_id += 1
            p_idx += 1
    db_session.flush()

    tourney_repo = SqlAlchemyTournamentRepo(db_session)
    sampled = tourney_repo.sample_opponent_team_seasons(count=7, seed=42)

    # Assert that between t_loud_1 and t_loud_2, only one could possibly be sampled
    sampled_ts = db_session.query(TeamSeason).filter(TeamSeason.id.in_(sampled)).all()
    sampled_names = [ts.team.name for ts in sampled_ts]
    assert sampled_names.count("LOUD") <= 1


def test_roster_data_keeps_unknown_origin_as_none(db_session):
    """País/região desconhecidos não podem virar um valor comum: dois jogadores
    sem bio contariam como compatriotas no ChemistryCalculator."""
    from datetime import date

    from src.performance.domain.entities import PlayerSeasonProfile
    from src.roster.domain.entities import League, Player, Region, Season, Team, TeamSeason
    from src.shared_kernel.value_objects import Role

    region = Region(name="Korea", code="KR")
    db_session.add(region)
    db_session.flush()
    league = League(region_id=region.id, name="LCK", tier=1)
    team = Team(name="T1", short_code="T1", region_id=region.id)
    db_session.add_all([league, team])
    db_session.flush()
    season = Season(league_id=league.id, year=2024, split_name="Spring",
                    patch_start="14.1", patch_end="14.5",
                    start_date=date(2024, 1, 1), end_date=date(2024, 4, 30))
    db_session.add(season)
    db_session.flush()
    ts = TeamSeason(team_id=team.id, season_id=season.id)
    player = Player(handle="SemBio", country=None, home_region_id=None)
    db_session.add_all([ts, player])
    db_session.flush()
    ps = PlayerSeasonProfile(
        player_id=player.id, team_season_id=ts.id, role=Role.TOP, kda=3.0, cs_per_min=8.0,
        gold_share=0.2, kill_participation=0.6, damage_share=0.2,
        vision_score_per_min=1.0, consistency_score=0.8,
    )
    db_session.add(ps)
    db_session.flush()

    [data] = SqlAlchemyTournamentRepo(db_session).get_player_roster_data([ps.id])
    assert data["country"] is None
    assert data["home_region_id"] is None
