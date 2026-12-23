from __future__ import annotations

from unittest.mock import MagicMock

from src.performance.infrastructure.etl.leaguepedia.awards_service import (
    LeaguepediaAwardsService,
)


class _FakeCargoClient:
    def __init__(self, achievements_data: list[dict], results_data: list[dict]) -> None:
        self._achievements = achievements_data
        self._results = results_data
        self.calls: list[tuple[str, str | None]] = []

    def query(self, tables: str, fields: str, *, where: str | None = None, order_by: str | None = None) -> list[dict]:
        self.calls.append((tables, where))
        if tables == "IndividualAchievements":
            return self._achievements
        if tables == "TournamentResults":
            return self._results
        return []


def test_service_syncs_awards_and_standings():
    achievements = [
        {"Player": "Faker", "OverviewPage": "LCK 2024 Spring Season", "Display": "All-Pro 1st Team"},
        {"Player": "Unknown", "OverviewPage": "LCK 2024 Spring Season", "Display": "Split MVP"},
    ]
    results = [
        {"Event": "LCK 2024 Spring Playoffs", "Team": "T1", "Place Number": "2"},
        {"Event": "LCK 2024 Spring Season", "Team": "T1", "Place Number": "1"},  # Não é playoff, ignorado
    ]
    client = _FakeCargoClient(achievements, results)
    overrides = {}

    loader = MagicMock()
    loader.record_player_award.return_value = True
    loader.update_team_standing.return_value = True

    seasons_lookup = {("LCK", 2024, "Spring"): 1}
    page_to_player_id = {"Faker": 42}
    players_by_handle: dict[str, int] = {}
    teams_by_name = {"T1": 10}

    service = LeaguepediaAwardsService(
        client=client,
        loader=loader,
        overrides=overrides,
    )

    report = service.sync(
        seasons_lookup=seasons_lookup,
        page_to_player_id=page_to_player_id,
        players_by_handle=players_by_handle,
        teams_by_name=teams_by_name,
    )

    assert report.awards_inserted == 1
    assert report.standings_updated == 1
    assert len(report.unmatched_players) == 1
    assert report.unmatched_players[0][0] == "Unknown"


def test_standings_prefer_the_old_name_when_the_database_still_has_it():
    client = _FakeCargoClient([], [
        {"Event": "LCK 2024 Spring Playoffs", "Team": "FearX", "Place Number": "6"}])
    loader = MagicMock()
    LeaguepediaAwardsService(client=client, loader=loader, overrides={}).sync(
        seasons_lookup={("LCK", 2024, "Spring"): 1}, page_to_player_id={},
        players_by_handle={}, teams_by_name={"FearX": 9, "BNK FEARX": 10})
    loader.update_team_standing.assert_called_once_with(9, 1, 6)


def test_standings_find_the_team_by_its_site_name():
    client = _FakeCargoClient([], [
        {"Event": "LCK 2024 Spring Playoffs", "Team": "FearX", "Place Number": "6"}])
    loader = MagicMock()
    LeaguepediaAwardsService(client=client, loader=loader, overrides={}).sync(
        seasons_lookup={("LCK", 2024, "Spring"): 1}, page_to_player_id={},
        players_by_handle={}, teams_by_name={"BNK FEARX": 10})
    loader.update_team_standing.assert_called_once_with(10, 1, 6)


def test_resolve_player_id_prefers_page_join_over_handle_fallback():
    client = _FakeCargoClient([], [])
    loader = MagicMock()
    # override "chovy" -> uma página desambiguada; o handle cru também existe
    # com um id DIFERENTE — o join por página deve ganhar.
    service = LeaguepediaAwardsService(
        client=client, loader=loader, overrides={"chovy": "Chovy (Jeong Ji-hoon)"}
    )
    page_to_player_id = {"Chovy (Jeong Ji-hoon)": 1}
    players_by_handle = {"Chovy": 999}

    assert service._resolve_player_id("Chovy", page_to_player_id, players_by_handle) == 1


def test_resolve_player_id_falls_back_to_handle_when_no_identity_row():
    client = _FakeCargoClient([], [])
    loader = MagicMock()
    service = LeaguepediaAwardsService(client=client, loader=loader, overrides={})

    assert service._resolve_player_id("Ghost", {}, {"Ghost": 7}) == 7


def test_sync_scopes_cargo_queries_by_season_league_and_year():
    """E3b review Major 1 — sem escopo, a query varre o histórico inteiro e
    estoura o cap de páginas do CargoClient antes de completar."""
    client = _FakeCargoClient([], [])
    loader = MagicMock()
    service = LeaguepediaAwardsService(client=client, loader=loader, overrides={})

    seasons_lookup = {("LCK", 2024, "Spring"): 1, ("LPL", 2023, "Summer"): 2}
    service.sync(seasons_lookup, {}, {}, {})

    where_by_table = dict(client.calls)
    assert "LCK" in where_by_table["IndividualAchievements"]
    assert "2024" in where_by_table["IndividualAchievements"]
    assert "LPL" in where_by_table["IndividualAchievements"]
    assert "2023" in where_by_table["IndividualAchievements"]
    assert "LCK" in where_by_table["TournamentResults"]
    assert "Place_Number IS NOT NULL" in where_by_table["TournamentResults"]


def test_sync_with_no_seasons_omits_scope_clause():
    client = _FakeCargoClient([], [])
    loader = MagicMock()
    service = LeaguepediaAwardsService(client=client, loader=loader, overrides={})

    service.sync({}, {}, {}, {})

    where_by_table = dict(client.calls)
    assert where_by_table["TournamentResults"] == "TournamentResults.Place_Number IS NOT NULL"


def test_cargo_clauses_use_every_leaguepedia_name_of_the_league():
    client = _FakeCargoClient([], [])
    service = LeaguepediaAwardsService(client=client, loader=MagicMock(), overrides={})

    service.sync({("LCS", 2025, "Ano"): 1}, {}, {}, {})

    for _table, where in client.calls:
        assert "LIKE '%LCS%2025%'" in where
        assert "LIKE '%LTA North%2025%'" in where


class _RedirectClient(_FakeCargoClient):
    def query(self, tables, fields, *, where=None, order_by=None):
        rows = super().query(tables, fields, where=where, order_by=order_by)
        if tables == "PlayerRedirects":
            return [{"AllName": "OldNick", "OverviewPage": "NewNick"}]
        return rows


def _award(player: str) -> dict:
    return {"Player": player, "OverviewPage": "LCK 2024 Spring Season", "Display": "Split MVP"}


def test_old_alias_resolves_through_redirects_asked_only_for_unmatched_players():
    client = _RedirectClient(
        [_award("OldNick"), _award("OldNick"), _award("Envy (Bruno Farias)"), _award("Faker")], []
    )
    loader = MagicMock()
    service = LeaguepediaAwardsService(client=client, loader=loader, overrides={})

    report = service.sync(
        {("LCK", 2024, "Spring"): 1},
        {"NewNick": 1, "Envy (Bruno Farias)": 2},
        {"Envy": 9, "Faker": 3},
        {},
    )

    assert report.unmatched_players == []
    assert [c.args[0] for c in loader.record_player_award.call_args_list] == [1, 1, 2, 3]
    redirect_wheres = [w for t, w in client.calls if t == "PlayerRedirects"]
    assert redirect_wheres == ['PlayerRedirects.AllName IN ("OldNick")']


def test_lowercase_first_letter_also_finds_the_capitalized_page():
    service = LeaguepediaAwardsService(client=_FakeCargoClient([], []), loader=MagicMock(), overrides={})

    assert service._resolve_player_id("brTT", {"BrTT": 5}, {}) == 5


def test_award_name_comes_from_display_and_link_beats_player():
    """Linha real: o nome do prêmio está em Display; Description é "-" ou HTML."""
    row = {"Player": "Aiming", "Link": "", "OverviewPage": "LCK/2024 Season/Summer Season",
           "AchievementType": "Season Award", "Display": "3rd All-Pro Team", "Description": "-"}
    linked = {**row, "Player": "Kim", "Link": "Kim (Kim Ha-ram)", "Display": "All Pro Team"}
    client = _FakeCargoClient([row, linked], [])
    loader = MagicMock()
    service = LeaguepediaAwardsService(client=client, loader=loader, overrides={})

    service.sync({("LCK", 2024, "Ano"): 1}, {"Aiming": 1, "Kim (Kim Ha-ram)": 2}, {"Kim": 9}, {})

    assert [c.args for c in loader.record_player_award.call_args_list] == [
        (1, 1, "ALL_PRO_3RD"), (2, 1, "ALL_PRO_1ST")]
    where = dict(client.calls)["IndividualAchievements"]
    assert 'IndividualAchievements.AchievementType = "Season Award"' in where
    assert "IndividualAchievements.Display LIKE" in where
    assert "Description" not in where
