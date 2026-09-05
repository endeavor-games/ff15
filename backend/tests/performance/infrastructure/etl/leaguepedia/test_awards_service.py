from __future__ import annotations

from unittest.mock import MagicMock

from src.performance.infrastructure.etl.leaguepedia.awards_service import (
    LeaguepediaAwardsService,
)


class _FakeCargoClient:
    def __init__(self, achievements_data: list[dict], results_data: list[dict]) -> None:
        self._achievements = achievements_data
        self._results = results_data

    def query(self, tables: str, fields: str, *, where: str | None = None, order_by: str | None = None) -> list[dict]:
        if tables == "IndividualAchievements":
            return self._achievements
        if tables == "TournamentResults":
            return self._results
        return []


def test_service_syncs_awards_and_standings():
    achievements = [
        {"Player": "Faker", "OverviewPage": "LCK 2024 Spring Season", "Description": "All-Pro 1st Team"},
        {"Player": "Unknown", "OverviewPage": "LCK 2024 Spring Season", "Description": "Split MVP"},
    ]
    results = [
        {"Event": "LCK 2024 Spring Playoffs", "Team": "T1", "Place_Number": "2"},
        {"Event": "LCK 2024 Spring Season", "Team": "T1", "Place_Number": "1"},  # Não é playoff, ignorado
    ]
    client = _FakeCargoClient(achievements, results)
    redirect_map = {"faker": "Faker"}
    overrides = {}

    loader = MagicMock()
    loader.record_player_award.return_value = True
    loader.update_team_standing.return_value = True

    seasons_lookup = {("LCK", 2024, "Spring"): 1}
    players_by_page = {"Faker": 42}
    teams_by_name = {"T1": 10}

    service = LeaguepediaAwardsService(
        client=client,
        loader=loader,
        redirect_map=redirect_map,
        overrides=overrides,
    )

    report = service.sync(
        seasons_lookup=seasons_lookup,
        players_by_page=players_by_page,
        teams_by_name=teams_by_name,
    )

    assert report.awards_inserted == 1
    assert report.standings_updated == 1
    assert len(report.unmatched_players) == 1
    assert report.unmatched_players[0][0] == "Unknown"
