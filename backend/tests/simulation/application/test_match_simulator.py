from src.shared_kernel.value_objects import MatchFormat, Role
from src.simulation.application.match_simulator import MatchSimulator

_ROLES = (Role.TOP, Role.JUNGLE, Role.MID, Role.ADC, Role.SUPPORT)


class FakeStrength:
    def __init__(self, overalls: dict[int, dict], labels: dict[int, str]):
        self._o, self._l = overalls, labels

    def role_overalls(self, ts_id):
        return dict(self._o[ts_id])

    def label(self, ts_id):
        return self._l[ts_id]

    def season_id(self, ts_id):
        return 1


class FakeChemistryRoster:
    def __init__(self, rosters: dict[int, list[dict]]):
        self._r = rosters

    def roster(self, ts_id):
        return list(self._r[ts_id])


def _flat_overalls(v: float) -> dict[Role, float]:
    return {r: v for r in _ROLES}


def _roster(team_id: int, *, splits: int, country: str) -> list[dict]:
    return [
        {"team_id": team_id, "splits_together": splits, "country": country,
         "home_region_id": 1}
        for _ in range(5)
    ]


def _sim(overalls_a, overalls_b, roster_a, roster_b, labels=("A", "B")):
    strength = FakeStrength({1: overalls_a, 2: overalls_b}, {1: labels[0], 2: labels[1]})
    chem = FakeChemistryRoster({1: roster_a, 2: roster_b})
    return MatchSimulator(strength, chem)


def test_deterministic_same_seed():
    sim = _sim(_flat_overalls(70), _flat_overalls(70),
               _roster(1, splits=0, country="KR"), _roster(2, splits=0, country="KR"))
    a = sim.simulate(1, 2, MatchFormat.BO5, seed=42)
    b = sim.simulate(1, 2, MatchFormat.BO5, seed=42)
    assert [g.winner_is_a for g in a.games] == [g.winner_is_a for g in b.games]
    assert a.winner_is_a == b.winner_is_a


def test_seed_none_is_reproducible_via_returned_seed():
    sim = _sim(_flat_overalls(70), _flat_overalls(70),
               _roster(1, splits=0, country="KR"), _roster(2, splits=0, country="KR"))
    first = sim.simulate(1, 2, MatchFormat.BO3, seed=None)
    assert isinstance(first.seed, int)
    again = sim.simulate(1, 2, MatchFormat.BO3, seed=first.seed)
    assert [g.winner_is_a for g in first.games] == [g.winner_is_a for g in again.games]


def test_bo_formats_stop_at_wins_needed():
    sim = _sim(_flat_overalls(70), _flat_overalls(70),
               _roster(1, splits=0, country="KR"), _roster(2, splits=0, country="KR"))
    for fmt, needed, cap in [(MatchFormat.BO1, 1, 1), (MatchFormat.BO3, 2, 3), (MatchFormat.BO5, 3, 5)]:
        m = sim.simulate(1, 2, fmt, seed=7)
        assert len(m.games) <= cap
        assert max(m.wins_a, m.wins_b) == needed
        assert min(m.wins_a, m.wins_b) < needed


def test_chemistry_scales_overalls():
    # overalls iguais; A com chemistry cheia (3 splits + mesma nacionalidade),
    # B com chemistry mínima -> A fica mais forte -> teamfight prob de A > 0.5
    sim = _sim(_flat_overalls(70), _flat_overalls(70),
               _roster(1, splits=3, country="KR"),
               [{"team_id": 2, "splits_together": 0, "country": c, "home_region_id": rid}
                for c, rid in zip(["KR", "DK", "CN", "US", "BR"], [1, 2, 3, 4, 4])])
    m = sim.simulate(1, 2, MatchFormat.BO1, seed=1)
    assert m.chemistry_modifier_a > m.chemistry_modifier_b
    assert m.games[0].phase_results[-1].win_probability_a > 0.5


def test_stronger_team_wins_most_seeds():
    strong = _flat_overalls(90)
    weak = _flat_overalls(70)
    sim = _sim(strong, weak, _roster(1, splits=0, country="KR"), _roster(2, splits=0, country="KR"))
    a_series_wins = sum(sim.simulate(1, 2, MatchFormat.BO5, seed=s).winner_is_a for s in range(10))
    assert a_series_wins >= 8


def test_narrative_log_length():
    sim = _sim(_flat_overalls(80), _flat_overalls(70),
               _roster(1, splits=0, country="KR"), _roster(2, splits=0, country="KR"))
    m = sim.simulate(1, 2, MatchFormat.BO5, seed=3)
    assert len(m.narrative_log) == len(m.games) + 1


def test_winners_for_known_seeds_never_change():
    sim = _sim(_flat_overalls(72), _flat_overalls(70),
               _roster(1, splits=0, country="KR"), _roster(2, splits=0, country="KR"))
    got = ["".join("A" if g.winner_is_a else "B"
                   for g in sim.simulate(1, 2, MatchFormat.BO5, seed=s).games)
           for s in range(12)]
    assert got == ["AAA", "ABABA", "AABA", "AABA", "BABAA", "BBAAA",
                   "AAA", "ABBAA", "ABABB", "BAABB", "BABAA", "AAA"]


def test_every_game_has_its_own_repeatable_events():
    sim = _sim(_flat_overalls(70), _flat_overalls(70),
               _roster(1, splits=0, country="KR"), _roster(2, splits=0, country="KR"))
    m = sim.simulate(1, 2, MatchFormat.BO5, seed=42)
    again = sim.simulate(1, 2, MatchFormat.BO5, seed=42)
    assert [g.timeline for g in m.games] == [g.timeline for g in again.games]
    assert m.games[0].timeline != m.games[1].timeline
    assert [g.timeline[-1].side == "a" for g in m.games] == [g.winner_is_a for g in m.games]


def test_same_team_from_two_years_gets_the_year_in_the_texts():
    def roster(year):
        return [dict(r, year=year) for r in _roster(1, splits=0, country="KR")]

    sim = _sim(_flat_overalls(70), _flat_overalls(70), roster(2023), roster(2024), labels=("T1", "T1"))
    m = sim.simulate(1, 2, MatchFormat.BO1, seed=3)
    text = " ".join(m.narrative_log)
    assert "T1 2023" in text or "T1 2024" in text
    assert {g.winner_name for g in m.games_narrative} <= {"T1 2023", "T1 2024"}
