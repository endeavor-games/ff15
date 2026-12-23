"""Serviço orquestrador para extração de prêmios e colocações do Leaguepedia."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from src.performance.infrastructure.etl.leaguepedia.awards_parser import (
    is_playoff_event,
    match_tournament_to_season,
    parse_award_code,
)
from src.performance.infrastructure.etl.leaguepedia.redirects import fetch_redirect_map
from src.performance.infrastructure.etl.leaguepedia.stats import (
    LEAGUES,
    _number,
    page_title,
    team_name,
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


def _escape(value: str) -> str:
    return value.replace("'", "''")


def _season_scope_where(seasons_lookup: dict[tuple[str, int, str], int], field: str) -> str | None:
    """Restringe a busca do Cargo às ligas/anos de `seasons_lookup` — sem isso a
    query varre o histórico inteiro de eventos e estoura o cap de páginas do
    CargoClient (E3b review, Major 1). Aproximação por LIKE em (liga, ano); o
    match fino de split continua em `match_tournament_to_season`, em Python."""
    league_years = sorted({(league, year) for (league, year, _split) in seasons_lookup})
    if not league_years:
        return None
    clauses = [
        f"{field} LIKE '%{_escape(name)}%{year}%'"
        for league, year in league_years
        for name in LEAGUES.get(league, (league,))
    ]
    return "(" + " OR ".join(clauses) + ")"


class LeaguepediaAwardsService:
    def __init__(
        self,
        client: _CargoClient,
        loader: _AwardsLoader,
        overrides: dict[str, str],
    ) -> None:
        self._client = client
        self._loader = loader
        self._redirect_map: dict[str, str] = {}
        self._overrides = overrides

    def _resolve_player_id(
        self,
        player_name: str,
        page_to_player_id: dict[str, int],
        players_by_handle: dict[str, int],
    ) -> int | None:
        """Página salva em external_identity (LEAGUEPEDIA), depois o nick atual,
        depois o redirect de um nome antigo. Override manual vale antes de tudo."""
        name = player_name.strip()
        key = name.lower()
        return (
            page_to_player_id.get(self._overrides.get(key, name))
            or players_by_handle.get(name)
            or page_to_player_id.get(title := page_title(name))
            or players_by_handle.get(title)
            or page_to_player_id.get(page := self._redirect_map.get(key, ""))
            or players_by_handle.get(page)
        )

    def sync(
        self,
        seasons_lookup: dict[tuple[str, int, str], int],
        page_to_player_id: dict[str, int],
        players_by_handle: dict[str, int],
        teams_by_name: dict[str, int],
    ) -> AwardsSyncReport:
        awards_inserted = 0
        standings_updated = 0
        unmatched_players: list[tuple[str, str]] = []
        unmatched_teams: list[tuple[str, str]] = []

        # 1. Buscar Prêmios Individuais
        names = ("MVP", "Most Valuable Player", "All-Pro", "All Pro", "Rookie", "Player of the Split")
        likes = " OR ".join(f"IndividualAchievements.Display LIKE '%{n}%'" for n in names)
        achievements_filter = (
            f'IndividualAchievements.AchievementType = "Season Award" AND ({likes})'
        )
        achievements_scope = _season_scope_where(seasons_lookup, "IndividualAchievements.OverviewPage")
        achievements_where = (
            f"({achievements_scope}) AND ({achievements_filter})"
            if achievements_scope
            else achievements_filter
        )
        achievements = self._client.query(
            "IndividualAchievements",
            "IndividualAchievements.Player, IndividualAchievements.Link, "
            "IndividualAchievements.OverviewPage, IndividualAchievements.Display",
            where=achievements_where,
        )

        # redirects só para quem não casou direto: a tabela inteira estoura o limite do cliente
        unresolved = {
            name
            for item in achievements
            if (name := (item.get("Link") or item.get("Player") or "").strip())
            and self._resolve_player_id(name, page_to_player_id, players_by_handle) is None
        }
        self._redirect_map = fetch_redirect_map(self._client, sorted(unresolved))

        for item in achievements:
            raw_player = item.get("Link") or item.get("Player") or ""
            raw_award = item.get("Display") or ""
            raw_event = item.get("OverviewPage") or ""

            award_code = parse_award_code(raw_award)
            if not award_code:
                continue

            season_id = match_tournament_to_season(raw_event, seasons_lookup)
            if not season_id:
                continue

            player_id = self._resolve_player_id(raw_player, page_to_player_id, players_by_handle)
            if not player_id:
                unmatched_players.append((raw_player, raw_award))
                continue

            if self._loader.record_player_award(player_id, season_id, award_code):
                awards_inserted += 1

        # 2. Buscar Colocações de Playoff
        results_filter = "TournamentResults.Place_Number IS NOT NULL"
        results_scope = _season_scope_where(seasons_lookup, "TournamentResults.Event")
        results_where = f"({results_scope}) AND ({results_filter})" if results_scope else results_filter
        results = self._client.query(
            "TournamentResults",
            "TournamentResults.Event, TournamentResults.Team, TournamentResults.Place_Number",
            where=results_where,
        )

        for res in results:
            event = res.get("Event") or ""
            if not is_playoff_event(event):
                continue

            season_id = match_tournament_to_season(event, seasons_lookup)
            if not season_id:
                continue

            raw_team = (res.get("Team") or "").strip()
            # o nome da wiki vem antes: um banco montado antes da junção ainda tem os dois times
            team_id = teams_by_name.get(raw_team) or teams_by_name.get(team_name(raw_team))
            if not team_id:
                unmatched_teams.append((raw_team, event))
                continue

            try:
                place = _number(res, "Place_Number")  # o Cargo devolve "Place Number"
            except ValueError:
                continue

            if self._loader.update_team_standing(team_id, season_id, place):
                standings_updated += 1

        return AwardsSyncReport(
            awards_inserted=awards_inserted,
            standings_updated=standings_updated,
            unmatched_players=unmatched_players,
            unmatched_teams=unmatched_teams,
        )
