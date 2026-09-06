from collections import Counter

from scripts.seed.config import DEFAULT_CONFIG, SeedConfig
from scripts.seed.generate import generate


def test_structural_counts_match_config():
    cfg = DEFAULT_CONFIG
    data = generate(cfg)
    n_regions = len(cfg.regions)
    n_seasons = n_regions * cfg.seasons_per_league
    n_team_seasons = n_seasons * cfg.teams_per_season
    assert len(data.regions) == n_regions
    assert len(data.leagues) == n_regions
    assert len(data.seasons) == n_seasons
    assert len(data.teams) == n_regions * cfg.teams_per_season
    assert len(data.team_seasons) == n_team_seasons
    assert len(data.player_seasons) == n_team_seasons * 5
    assert len(data.champions) == cfg.champions


def test_every_cohort_has_teams_per_season_players():
    cfg = DEFAULT_CONFIG
    data = generate(cfg)
    # cohort = (role, season_id, region_id via team)
    team_region = {t["id"]: t["region_id"] for t in data.teams}
    ts_region = {ts["id"]: team_region[ts["team_id"]] for ts in data.team_seasons}
    ts_season = {ts["id"]: ts["season_id"] for ts in data.team_seasons}
    cohorts = Counter(
        (ps["role"], ts_season[ps["team_season_id"]], ts_region[ps["team_season_id"]])
        for ps in data.player_seasons
    )
    assert set(cohorts.values()) == {cfg.teams_per_season}


def test_deterministic():
    cfg = SeedConfig(rng_seed=99)
    # igualdade de dataclass cobre todas as listas do SeedData
    assert generate(cfg) == generate(cfg)


def test_seasons_per_league_above_years_has_no_unique_collision():
    cfg = SeedConfig(regions=("KR", "EU"), seasons_per_league=5, teams_per_season=3,
                     champions=6, pro_pool_size=3, rng_seed=3)
    data = generate(cfg)
    keys = [(s["league_id"], s["year"], s["split_name"]) for s in data.seasons]
    assert len(keys) == len(set(keys))
    assert len(data.seasons) == len(cfg.regions) * cfg.seasons_per_league


def test_different_seed_changes_data():
    a = generate(SeedConfig(rng_seed=1))
    b = generate(SeedConfig(rng_seed=2))
    assert a.player_seasons != b.player_seasons


def test_fk_order_has_parents_before_children():
    data = generate(DEFAULT_CONFIG)
    seen_tables = [name for name, _ in data.tables_in_fk_order()]
    assert seen_tables.index("regions") < seen_tables.index("leagues")
    assert seen_tables.index("seasons") < seen_tables.index("team_seasons")
    assert seen_tables.index("players") < seen_tables.index("player_seasons")
    assert seen_tables.index("champions") < seen_tables.index("player_champion_pool_pro")
    assert seen_tables.index("player_soloq_snapshots") < seen_tables.index(
        "player_champion_pool_soloq"
    )


def test_pool_pro_unique_per_player_season():
    data = generate(DEFAULT_CONFIG)
    pairs = [(r["player_season_id"], r["champion_id"]) for r in data.player_champion_pool_pro]
    assert len(pairs) == len(set(pairs))


def test_pool_soloq_unique_per_snapshot():
    data = generate(DEFAULT_CONFIG)
    pairs = [
        (r["player_soloq_snapshot_id"], r["champion_id"])
        for r in data.player_champion_pool_soloq
    ]
    assert len(pairs) == len(set(pairs))


def test_some_players_are_imports():
    data = generate(DEFAULT_CONFIG)
    region_of_league = {}
    for lg in data.leagues:
        region_of_league[lg["id"]] = lg["region_id"]
    # pelo menos um jogador tem home_region_id != região onde compete
    ts_by_id = {ts["id"]: ts for ts in data.team_seasons}
    season_region = {}
    for s in data.seasons:
        season_region[s["id"]] = region_of_league[s["league_id"]]
    imports = 0
    for ps in data.player_seasons:
        comp_region = season_region[ts_by_id[ps["team_season_id"]]["season_id"]]
        player = next(p for p in data.players if p["id"] == ps["player_id"])
        if player["home_region_id"] != comp_region:
            imports += 1
    assert imports > 0


def test_zero_synthetic_entities_in_generated_seed():
    import re
    data = generate(DEFAULT_CONFIG)
    synth_pattern = re.compile(r"^[A-Z0-9_]+-(TOP|JUNGLE|MID|ADC|SUPPORT)-\d+$")

    synthetic_players = [p for p in data.players if synth_pattern.match(p["handle"])]
    assert len(synthetic_players) == 0, f"Jogadores sintéticos gerados: {[p['handle'] for p in synthetic_players]}"

    synthetic_champs = [c for c in data.champions if c["name"].startswith("Champion")]
    assert len(synthetic_champs) == 0, f"Campeões sintéticos gerados: {synthetic_champs}"

    synthetic_teams = [t for t in data.teams if re.match(r"^[A-Z0-9_]+ Team \d+$", t["name"])]
    assert len(synthetic_teams) == 0, f"Times sintéticos gerados: {synthetic_teams}"
