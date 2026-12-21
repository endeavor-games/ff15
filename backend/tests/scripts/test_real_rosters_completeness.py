from scripts.seed.real_data import REAL_ROSTERS, REAL_TEAMS
from src.shared_kernel.value_objects import Role


def test_all_regions_and_teams_have_complete_starting_five():
    """Garante que todos os 50 times das 5 ligas possuem os 5 titulares reais mapeados."""
    roles = set(Role)
    for code, teams in REAL_TEAMS.items():
        for team in teams:
            short = team["short_code"]
            roster = REAL_ROSTERS.get(code, {}).get(short, {})
            assert roster, f"Time {short} da região {code} sem elenco em REAL_ROSTERS"
            missing_roles = roles - set(roster.keys())
            assert not missing_roles, f"Time {short} ({code}) sem titulares nas roles: {missing_roles}"
            for role, player in roster.items():
                assert player.get("handle"), f"Player sem handle em {short} {role}"
                assert player.get("country"), f"Player {player.get('handle')} sem país"
                assert player.get("real_name"), f"Player {player.get('handle')} sem nome real"
                assert player.get("birth_year"), f"Player {player.get('handle')} sem ano de nascimento"


def test_historical_rosters_by_year_covers_three_years():
    """Garante que REAL_ROSTERS_BY_YEAR cobre os anos 2023, 2024 e 2025."""
    from scripts.seed.real_data import REAL_ROSTERS_BY_YEAR
    assert 2023 in REAL_ROSTERS_BY_YEAR
    assert 2024 in REAL_ROSTERS_BY_YEAR
    assert 2025 in REAL_ROSTERS_BY_YEAR
    for year in (2023, 2024, 2025):
        assert "KR" in REAL_ROSTERS_BY_YEAR[year]
        assert "SA" in REAL_ROSTERS_BY_YEAR[year]
        assert "T1" in REAL_ROSTERS_BY_YEAR[year]["KR"]
        assert "PNG" in REAL_ROSTERS_BY_YEAR[year]["SA"]


def test_seed_region_codes_match_etl_and_rating_vocabulary():
    """Seed, ETL e Rating V2 falam o mesmo `regions.code`; divergir faz o overall
    cair em silêncio no fator/teto default."""
    from scripts.seed.config import DEFAULT_CONFIG
    from src.performance.infrastructure.etl.oracles_elixir.league_map import REGION_BY_LEAGUE
    from src.rating.domain.calculator_v2 import LEAGUE_FACTORS, REGIONAL_OVR_CEILINGS

    seed_codes = set(DEFAULT_CONFIG.regions)
    assert seed_codes == set(REAL_TEAMS) == set(LEAGUE_FACTORS) == set(REGIONAL_OVR_CEILINGS)
    assert seed_codes <= {code for code, _ in REGION_BY_LEAGUE.values()}
