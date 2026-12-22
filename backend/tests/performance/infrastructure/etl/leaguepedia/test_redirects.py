from __future__ import annotations

from src.performance.infrastructure.etl.leaguepedia.redirects import fetch_redirect_map


class _FakeClient:
    def __init__(self, rows: list[dict]) -> None:
        self._rows = rows
        self.calls: list[tuple] = []

    def query(self, tables, fields, *, where=None, order_by=None):
        self.calls.append((tables, fields, where))
        return self._rows


def test_builds_lowercased_alias_to_page_map():
    client = _FakeClient([
        {"AllName": "Faker", "OverviewPage": "Faker"},
        {"AllName": "GoraeG4", "OverviewPage": "Faker"},
        {"AllName": "ShowMaker", "OverviewPage": "ShowMaker"},
    ])
    result = fetch_redirect_map(client)
    assert result == {"faker": "Faker", "goraeg4": "Faker", "showmaker": "ShowMaker"}


def test_drops_ambiguous_alias_pointing_to_two_pages():
    client = _FakeClient([
        {"AllName": "Bao", "OverviewPage": "Bao (Wang Liu-Yi)"},
        {"AllName": "Bao", "OverviewPage": "Bao (Zhang Zhuo)"},
        {"AllName": "Corejj", "OverviewPage": "CoreJJ"},
    ])
    result = fetch_redirect_map(client)
    assert "bao" not in result
    assert result == {"corejj": "CoreJJ"}


def test_skips_rows_with_empty_fields():
    client = _FakeClient([
        {"AllName": "", "OverviewPage": "X"},
        {"AllName": "Y", "OverviewPage": ""},
        {"AllName": "  Zeus  ", "OverviewPage": " Zeus (Choi Woo-je) "},
    ])
    result = fetch_redirect_map(client)
    assert result == {"zeus": "Zeus (Choi Woo-je)"}


def test_queries_playerredirects_table():
    client = _FakeClient([])
    fetch_redirect_map(client)
    assert client.calls[0][0] == "PlayerRedirects"


def test_fetch_redirect_map_only_asks_for_the_given_names():
    class Client:
        wheres: list = []

        def query(self, tables, fields, *, where=None, order_by=None):
            self.wheres.append(where)
            return [{"AllName": "Faker", "OverviewPage": "Faker"}]

    client = Client()
    assert fetch_redirect_map(client, ["Faker"]) == {"faker": "Faker"}
    assert client.wheres == ['PlayerRedirects.AllName IN ("Faker")']
