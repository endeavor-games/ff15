from __future__ import annotations

from src.performance.infrastructure.etl.leaguepedia.bio import BioUpdate
from src.performance.infrastructure.etl.leaguepedia.service import LeaguepediaBioService


class _FakeClient:
    def __init__(self, players_rows: list[dict]) -> None:
        self._rows = players_rows
        self.where_seen: list[str] = []

    def query(self, tables, fields, *, where=None, order_by=None):
        self.where_seen.append(where or "")
        return self._rows


class _FakeLoader:
    def __init__(self, region_ids: dict[str, int] | None = None) -> None:
        self._region_ids = region_ids or {"KR": 1, "EU": 2}
        self.applied: list[tuple[int, BioUpdate, str]] = []

    def region_id_for(self, code: str) -> int:
        # mesmo contrato do LeaguepediaBioLoader: região ausente -> ValueError
        if code not in self._region_ids:
            raise ValueError(code)
        return self._region_ids[code]

    def apply(self, player_id, bio, overview_page) -> None:
        self.applied.append((player_id, bio, overview_page))


def _svc(client, loader, redirect_map=None, overrides=None):
    return LeaguepediaBioService(
        client, redirect_map or {}, overrides or {}, loader
    )


def test_matched_player_gets_bio_applied():
    client = _FakeClient([
        {"OverviewPage": "Faker", "Name": "Lee Sang-hyeok",
         "Country": "South Korea", "Birthdate": "1996-05-07"},
    ])
    loader = _FakeLoader()
    svc = _svc(client, loader, redirect_map={"faker": "Faker"})

    report = svc.sync([(7, "Faker")])

    assert report.matched == 1
    assert report.unmatched == []
    assert loader.applied[0][0] == 7
    assert loader.applied[0][1] == BioUpdate("South Korea", 1, 1996, "Lee Sang-hyeok")
    assert loader.applied[0][2] == "Faker"


def test_override_beats_redirect():
    client = _FakeClient([{"OverviewPage": "RealPage", "Country": "Denmark"}])
    loader = _FakeLoader()
    svc = _svc(client, loader, redirect_map={"x": "WrongPage"}, overrides={"x": "RealPage"})

    svc.sync([(1, "X")])

    assert loader.applied[0][2] == "RealPage"


def test_override_by_player_id_string_key():
    client = _FakeClient([{"OverviewPage": "ById", "Country": "Denmark"}])
    loader = _FakeLoader()
    svc = _svc(client, loader, overrides={"99": "ById"})

    svc.sync([(99, "whatever")])

    assert loader.applied[0][2] == "ById"


def test_unmatched_when_no_override_no_redirect():
    svc = _svc(_FakeClient([]), _FakeLoader())
    report = svc.sync([(3, "NobodyKnows")])
    assert report.matched == 0
    assert report.unmatched == [(3, "NobodyKnows")]


def test_no_region_when_country_not_in_map():
    client = _FakeClient([{"OverviewPage": "Aussie", "Country": "Australia"}])
    loader = _FakeLoader()
    svc = _svc(client, loader, redirect_map={"aussie": "Aussie"})

    report = svc.sync([(5, "Aussie")])

    assert report.matched == 1
    assert report.no_region == [(5, "Australia")]
    assert loader.applied[0][1].home_region_id is None
    assert loader.applied[0][1].country == "Australia"


def test_page_without_players_row_is_unmatched():
    client = _FakeClient([])  # nada volta do Players
    loader = _FakeLoader()
    svc = _svc(client, loader, redirect_map={"ghost": "GhostPage"})

    report = svc.sync([(8, "Ghost")])

    assert report.matched == 0
    assert len(report.unmatched) == 1
    assert report.unmatched[0][0] == 8


def test_two_players_same_page_are_reported_as_merged():
    client = _FakeClient([{"OverviewPage": "Shared", "Country": "South Korea"}])
    loader = _FakeLoader()
    svc = _svc(client, loader, redirect_map={"a": "Shared", "b": "Shared"})

    report = svc.sync([(1, "A"), (2, "B")])

    assert report.matched == 2
    assert report.merged_pages == [("Shared", [1, 2])]


def test_players_query_uses_in_clause_with_resolved_pages():
    client = _FakeClient([{"OverviewPage": "Faker", "Country": "South Korea"}])
    svc = _svc(client, _FakeLoader(), redirect_map={"faker": "Faker"})
    svc.sync([(7, "Faker")])
    assert 'OverviewPage IN ("Faker")' in client.where_seen[0]


def test_bio_uses_the_page_saved_by_the_stats_import():
    client = _FakeClient([{"OverviewPage": "Envy (Bruno Farias)", "Country": "Brazil"}])
    loader = _FakeLoader()
    svc = LeaguepediaBioService(
        client, {"envy": "Envy (Santeri)"}, {"envy": "Envy (Santeri)"}, loader,
        pages={5: "Envy (Bruno Farias)"},
    )

    report = svc.sync([(5, "Envy")])

    assert report.matched == 1
    assert loader.applied[0][2] == "Envy (Bruno Farias)"
    assert "Santeri" not in client.where_seen[0]


def test_override_by_player_id_beats_the_saved_page():
    client = _FakeClient([{"OverviewPage": "Manual"}])
    loader = _FakeLoader()
    svc = LeaguepediaBioService(client, {}, {"5": "Manual"}, loader, pages={5: "Saved"})

    svc.sync([(5, "Envy")])

    assert loader.applied[0][2] == "Manual"
