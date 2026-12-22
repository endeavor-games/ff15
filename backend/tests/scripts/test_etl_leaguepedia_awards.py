from __future__ import annotations

import pytest
from sqlalchemy import select

import scripts.etl_leaguepedia_awards.__main__ as cli
from src.roster.domain.entities import League, Player, PlayerAward, Region, Season, Team, TeamSeason
from src.shared_kernel.database import SessionLocal

pytestmark = pytest.mark.db


class _MockCargoClient:
    def __init__(self, *args, **kwargs) -> None:
        pass

    def close(self) -> None:
        pass

    def query(self, tables: str, fields: str, *, where: str | None = None, order_by: str | None = None) -> list[dict]:
        if tables == "PlayerRedirects":
            assert where and "PlayerRedirects.AllName IN" in where  # a tabela inteira estoura o cliente
            return [{"AllName": "Faker", "OverviewPage": "Faker"}]
        if tables == "IndividualAchievements":
            return [{"Player": "Faker", "OverviewPage": "LCK 2024 Spring Season", "Description": "All-Pro 1st Team"}]
        if tables == "TournamentResults":
            return [{"Event": "LCK 2024 Spring Playoffs", "Team": "T1", "Place_Number": "1"}]
        return []


def test_main_cli_syncs_awards_and_standings(monkeypatch, capsys):
    session = SessionLocal()
    try:
        region = Region(name="Korea", code="KR")
        session.add(region)
        league = League(region=region, name="LCK")
        session.add(league)
        season = Season(league=league, year=2024, split_name="Spring", patch_start="14.1", patch_end="14.8", start_date="2024-01-01")
        session.add(season)
        player = Player(handle="Faker")
        session.add(player)
        team = Team(name="T1", short_code="T1", region=region)
        session.add(team)
        session.flush()

        team_season = TeamSeason(team_id=team.id, season_id=season.id, final_standing=None)
        session.add(team_season)
        session.commit()
        sid = season.id
        tsid = team_season.id
    finally:
        session.close()

    monkeypatch.setattr(cli, "CargoClient", _MockCargoClient)
    cli.main(["--all"])

    out = capsys.readouterr().out
    assert "Prêmios inseridos: 1" in out
    assert "Standings de times atualizados: 1" in out

    check_session = SessionLocal()
    try:
        awards = check_session.scalars(select(PlayerAward).where(PlayerAward.season_id == sid)).all()
        assert len(awards) == 1
        assert awards[0].award.code == "ALL_PRO_1ST"

        ts = check_session.get(TeamSeason, tsid)
        assert ts.final_standing == 1
    finally:
        check_session.close()
