"""Serviço orquestrador para extração de prêmios e colocações do Leaguepedia."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from src.performance.infrastructure.etl.leaguepedia.awards_parser import (
    is_playoff_event,
    match_tournament_to_season,
    parse_award_code,
)


class _CargoClient(Protocol):
    def query(
        self, tables: str, fields: str, *, where: str | None = None, order_by: str | None = None
    ) -> list[dict]: ...


class _AwardsLoader(Protocol):
    def record_player_award(self, player_id: int, season_id: int, award_code: str) -> bool: ...
    def update_team_standing(self, team_id: int, season_id: int, place_number: int) -> bool: ...


@dataclass(frozen=True)
class AwardsSyncReport:
    awards_inserted: int
    standings_updated: int
    unmatched_players: list[tuple[str, str]]
    unmatched_teams: list[tuple[str, str]]


class LeaguepediaAwardsService:
    def __init__(
        self,
        client: _CargoClient,
        loader: _AwardsLoader,
        redirect_map: dict[str, str],
        overrides: dict[str, str],
    ) -> None:
        self._client = client
        self._loader = loader
        self._redirect_map = redirect_map
        self._overrides = overrides

    def _resolve_player_id(self, player_name: str, players_by_page: dict[str, int]) -> int | None:
        key = player_name.strip().lower()
        canonical_page = self._overrides.get(key) or self._redirect_map.get(key) or player_name.strip()
        return players_by_page.get(canonical_page) or players_by_page.get(player_name.strip())

    def sync(
        self,
        seasons_lookup: dict[tuple[str, int, str], int],
        players_by_page: dict[str, int],
        teams_by_name: dict[str, int],
    ) -> AwardsSyncReport:
        awards_inserted = 0
        standings_updated = 0
        unmatched_players: list[tuple[str, str]] = []
        unmatched_teams: list[tuple[str, str]] = []

        # 1. Buscar Prêmios Individuais
        achievements = self._client.query(
            "IndividualAchievements",
            "IndividualAchievements.Player, IndividualAchievements.OverviewPage, IndividualAchievements.Description",
            where="IndividualAchievements.Description LIKE '%MVP%' OR IndividualAchievements.Description LIKE '%All-Pro%' OR IndividualAchievements.Description LIKE '%Rookie%'",
        )

        for item in achievements:
            raw_player = item.get("Player") or ""
            raw_desc = item.get("Description") or ""
            raw_event = item.get("OverviewPage") or ""

            award_code = parse_award_code(raw_desc)
            if not award_code:
                continue

            season_id = match_tournament_to_season(raw_event, seasons_lookup)
            if not season_id:
                continue

            player_id = self._resolve_player_id(raw_player, players_by_page)
            if not player_id:
                unmatched_players.append((raw_player, raw_desc))
                continue

            if self._loader.record_player_award(player_id, season_id, award_code):
                awards_inserted += 1

        # 2. Buscar Colocações de Playoff
        results = self._client.query(
            "TournamentResults",
            "TournamentResults.Event, TournamentResults.Team, TournamentResults.Place_Number",
            where="TournamentResults.Place_Number IS NOT NULL",
        )

        for res in results:
            event = res.get("Event") or ""
            if not is_playoff_event(event):
                continue

            season_id = match_tournament_to_season(event, seasons_lookup)
            if not season_id:
                continue

            raw_team = res.get("Team") or ""
            team_id = teams_by_name.get(raw_team.strip())
            if not team_id:
                unmatched_teams.append((raw_team, event))
                continue

            try:
                place = int(res.get("Place_Number"))
            except (ValueError, TypeError):
                continue

            if self._loader.update_team_standing(team_id, season_id, place):
                standings_updated += 1

        return AwardsSyncReport(
            awards_inserted=awards_inserted,
            standings_updated=standings_updated,
            unmatched_players=unmatched_players,
            unmatched_teams=unmatched_teams,
        )
