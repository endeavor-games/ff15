from src.rating.domain.value_objects import Overall, TeamOverall
from src.shared_kernel.value_objects import Role

_ROLE_OVERALLS = {
    Role.TOP: Overall(80.0),
    Role.JUNGLE: Overall(70.0),
    Role.MID: Overall(60.0),
    Role.ADC: Overall(50.0),
    Role.SUPPORT: Overall(40.0),
}


def test_geral_is_mean_rounded_to_one_decimal():
    to = TeamOverall.from_role_overalls(7, _ROLE_OVERALLS)
    assert to.team_season_id == 7
    assert to.geral.value == 60.0  # média de 80,70,60,50,40


def test_geral_rounds():
    role_overalls = dict(_ROLE_OVERALLS)
    role_overalls[Role.TOP] = Overall(80.3)
    to = TeamOverall.from_role_overalls(7, role_overalls)
    assert to.geral.value == 60.1  # (80.3+70+60+50+40)/5 = 60.06 -> 60.1


def test_role_overalls_preserved():
    to = TeamOverall.from_role_overalls(7, _ROLE_OVERALLS)
    assert to.role_overalls[Role.MID].value == 60.0
    assert set(to.role_overalls) == set(_ROLE_OVERALLS)
