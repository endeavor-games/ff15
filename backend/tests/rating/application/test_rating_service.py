from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from src.rating.application.ports import TeamSeasonRef
from src.rating.application.rating_service import (
    EmptyCohort,
    RatingService,
    SeasonHasNoData,
    TeamSeasonNotFound,
)
from src.rating.domain.services import GLOBAL_BASELINE, METRICS
from src.shared_kernel.value_objects import Role

_ROLES = (Role.TOP, Role.JUNGLE, Role.MID, Role.ADC, Role.SUPPORT)
_T0 = datetime(2024, 1, 1, tzinfo=timezone.utc)


def _profile(pid, role, games_played=18, offset=0.0):
    """PlayerSeasonProfile-like: só precisa de .id, .role, .games_played, .as_metrics_dict()."""
    metrics = {m: GLOBAL_BASELINE[m][0] + offset * GLOBAL_BASELINE[m][1] for m in METRICS}
    return SimpleNamespace(
        id=pid, role=role, games_played=games_played,
        as_metrics_dict=lambda metrics=metrics: dict(metrics),
    )


class FakeDirectory:
    def __init__(self, refs, watermarks, ids):
        self._refs = refs           # {ts_id: TeamSeasonRef}
        self._watermarks = watermarks  # {season_id: datetime | None}
        self._ids = ids             # {season_id | None: [ts_id]}

    def resolve(self, ts_id):
        return self._refs.get(ts_id)

    def source_watermark(self, season_id):
        return self._watermarks.get(season_id)

    def team_season_ids(self, season_id):
        return list(self._ids.get(season_id, self._ids.get(None, [])))


class SpyPlayerSeasons:
    def __init__(self, by_team, by_cohort):
        self._by_team = by_team       # {ts_id: [profiles]}
        self._by_cohort = by_cohort   # {(role, season_id, region_id): [profiles]}
        self.cohort_calls = 0

    def list_for_team_season(self, ts_id):
        return list(self._by_team.get(ts_id, []))

    def list_for_cohort(self, role, season_id, region_id):
        self.cohort_calls += 1
        return list(self._by_cohort[(role, season_id, region_id)])


class FakeCache:
    def __init__(self):
        self.rows = {}

    def get(self, ts_id):
        return self.rows.get(ts_id)

    def upsert(self, ts_id, geral, role_overalls, source_watermark, computed_at):
        self.rows[ts_id] = SimpleNamespace(
            team_season_id=ts_id, geral=geral, role_overalls=role_overalls,
            source_watermark=source_watermark, computed_at=computed_at,
        )


def _one_team_setup(watermark=_T0):
    """1 team_season (id 1) na season 10, região 5; roster completo; cohort = 3 por role."""
    starters = [_profile(i + 1, role, offset=1.0) for i, role in enumerate(_ROLES)]
    by_cohort = {
        (role, 10, 5): [_profile(100 + j, role, offset=o) for j, o in enumerate((1.0, 0.0, -1.0))]
        for role in _ROLES
    }
    directory = FakeDirectory(
        refs={1: TeamSeasonRef(season_id=10, region_id=5)},
        watermarks={10: watermark},
        ids={None: [1], 10: [1]},
    )
    spy = SpyPlayerSeasons(by_team={1: starters}, by_cohort=by_cohort)
    return spy, directory, FakeCache()


def test_compute_returns_five_role_overalls_in_range():
    spy, directory, cache = _one_team_setup()
    result = RatingService(spy, directory, cache).compute(1)
    assert set(result.role_overalls) == set(_ROLES)
    assert all(0.0 <= o.value <= 100.0 for o in result.role_overalls.values())
    assert 0.0 <= result.geral.value <= 100.0
    assert spy.cohort_calls == 5


def test_compute_raises_team_season_not_found():
    spy, directory, cache = _one_team_setup()
    with pytest.raises(TeamSeasonNotFound):
        RatingService(spy, directory, cache).compute(999)


def test_get_computes_and_caches_when_cache_empty():
    spy, directory, cache = _one_team_setup()
    rated = RatingService(spy, directory, cache).get(1)
    assert rated.from_cache is False
    assert 1 in cache.rows
    assert cache.rows[1].source_watermark == _T0
    assert set(cache.rows[1].role_overalls) == {r.value for r in _ROLES}


def test_get_serves_cache_when_fresh_no_cohort_queries():
    spy, directory, cache = _one_team_setup()
    RatingService(spy, directory, cache).get(1)          # popula
    calls_after_first = spy.cohort_calls
    rated = RatingService(spy, directory, cache).get(1)  # segundo get
    assert rated.from_cache is True
    assert spy.cohort_calls == calls_after_first          # zero query nova


def test_get_recomputes_when_cache_stale():
    spy, directory, cache = _one_team_setup(watermark=_T0)
    RatingService(spy, directory, cache).get(1)
    calls_after_first = spy.cohort_calls
    directory._watermarks[10] = _T0 + timedelta(days=1)   # dado novo na season
    rated = RatingService(spy, directory, cache).get(1)
    assert rated.from_cache is False
    assert spy.cohort_calls == calls_after_first + 5


def test_get_raises_season_has_no_data():
    spy, directory, cache = _one_team_setup(watermark=None)
    with pytest.raises(SeasonHasNoData):
        RatingService(spy, directory, cache).get(1)


def test_recompute_skips_incomplete_roster_without_aborting():
    spy, directory, cache = _one_team_setup()
    # adiciona ts 2 na mesma season com só 4 roles
    directory._refs[2] = TeamSeasonRef(season_id=10, region_id=5)
    directory._ids[None] = [1, 2]
    directory._ids[10] = [1, 2]
    spy._by_team[2] = [_profile(200 + i, role) for i, role in enumerate(_ROLES[:4])]
    report = RatingService(spy, directory, cache).recompute(None)
    assert report.recomputed == 1
    assert [s.team_season_id for s in report.skipped] == [2]
    assert "roster incompleto" in report.skipped[0].reason


def test_compute_raises_empty_cohort():
    spy, directory, cache = _one_team_setup()
    spy._by_cohort[(Role.MID, 10, 5)] = []
    with pytest.raises(EmptyCohort) as exc:
        RatingService(spy, directory, cache).compute(1)
    assert exc.value.role == Role.MID
    assert exc.value.team_season_id == 1


def test_recompute_skips_empty_cohort_without_aborting():
    spy, directory, cache = _one_team_setup()
    # time 2 em outra season/região; cohort vazio só na role MID
    directory._refs[2] = TeamSeasonRef(season_id=11, region_id=6)
    directory._watermarks[11] = _T0
    directory._ids[None] = [1, 2]
    directory._ids[10] = [1]
    spy._by_team[2] = [_profile(300 + i, role, offset=1.0) for i, role in enumerate(_ROLES)]
    for role in _ROLES:
        spy._by_cohort[(role, 11, 6)] = [
            _profile(400 + j, role, offset=o) for j, o in enumerate((1.0, 0.0, -1.0))
        ]
    spy._by_cohort[(Role.MID, 11, 6)] = []
    report = RatingService(spy, directory, cache).recompute(None)
    assert report.recomputed >= 1
    skipped = {s.team_season_id: s.reason for s in report.skipped}
    assert 2 in skipped
    assert "cohort vazio" in skipped[2]
    assert 1 not in skipped


def test_recompute_skips_season_without_data():
    spy, directory, cache = _one_team_setup()
    directory._refs[2] = TeamSeasonRef(season_id=12, region_id=7)
    directory._watermarks[12] = None
    directory._ids[None] = [1, 2]
    directory._ids[10] = [1]
    report = RatingService(spy, directory, cache).recompute(None)
    assert report.recomputed >= 1
    skipped = {s.team_season_id: s.reason for s in report.skipped}
    assert 2 in skipped
    assert "season sem player_seasons" in skipped[2]


def test_recompute_by_season_vs_all():
    spy, directory, cache = _one_team_setup()
    directory._ids[10] = [1]
    directory._ids[None] = [1]
    assert RatingService(spy, directory, cache).recompute(10).recomputed == 1
    assert RatingService(spy, directory, cache).recompute(None).recomputed == 1
