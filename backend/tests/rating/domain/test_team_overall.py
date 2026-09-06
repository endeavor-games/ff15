from src.rating.domain.value_objects import Overall, TeamOverall
from src.shared_kernel.value_objects import Role

_ROLE_OVERALLS = {
    Role.TOP: Overall(80.0),
    Role.JUNGLE: Overall(70.0),
    Role.MID: Overall(60.0),
    Role.ADC: Overall(50.0),
    Role.SUPPORT: Overall(40.0),
}


def test_geral_is_protagonism_weighted_average():
    to = TeamOverall.from_role_overalls(7, _ROLE_OVERALLS)
    assert to.team_season_id == 7
    # Com 80, 70, 60, 50, 40:
    # 80*0.25 + 70*0.25 + (60+50+40)*(0.5/3) = 20.0 + 17.5 + 25.0 = 62.5
    assert to.geral.value == 62.5


def test_geral_highlights_superstars():
    # 2 estrelas (95, 92) e 3 medianos (65, 65, 65)
    roles = {
        Role.TOP: Overall(65.0),
        Role.JUNGLE: Overall(92.0),
        Role.MID: Overall(95.0),
        Role.ADC: Overall(65.0),
        Role.SUPPORT: Overall(65.0),
    }
    to = TeamOverall.from_role_overalls(10, roles)
    # 95*0.25 + 92*0.25 + (65+65+65)*(0.5/3) = 23.75 + 23.0 + 32.5 = 79.25 -> 79.2 (round half-to-even)
    assert to.geral.value == 79.2


def test_geral_identical_ratings_stays_identical():
    roles = {r: Overall(75.0) for r in Role}
    to = TeamOverall.from_role_overalls(1, roles)
    assert to.geral.value == 75.0


def test_fallback_when_fewer_than_five_roles():
    roles = {
        Role.TOP: Overall(80.0),
        Role.MID: Overall(70.0),
        Role.ADC: Overall(60.0),
    }
    to = TeamOverall.from_role_overalls(1, roles)
    assert to.geral.value == 70.0  # Média simples quando < 5


def test_role_overalls_preserved():
    to = TeamOverall.from_role_overalls(7, _ROLE_OVERALLS)
    assert to.role_overalls[Role.MID].value == 60.0
    assert set(to.role_overalls) == set(_ROLE_OVERALLS)
