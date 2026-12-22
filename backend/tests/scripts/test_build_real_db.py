from __future__ import annotations

import pytest
from sqlalchemy import func, select

from scripts.build_real_db.__main__ import DatabaseNotEmpty, build
from src.performance.domain.entities import PlayerSeasonProfile
from src.rating.domain.entities import PlayerSeasonOverall, TeamSeasonOverall
from src.roster.domain.entities import Player, PlayerAward, TeamSeason
from src.shared_kernel.value_objects import Role
from tests.performance.infrastructure.etl.leaguepedia.test_stats import _FakeCargo, _games

pytestmark = pytest.mark.db


class _Cargo(_FakeCargo):
    """Súmulas só da LPL 2024; bio, prêmio e colocação para quem está nelas."""

    def __init__(self, fail_table=None):
        super().__init__(rows=_games(6))
        self.fail_table = fail_table

    def query(self, tables, fields, *, where=None, order_by=None, join_on=None):
        if tables == self.fail_table:
            raise ConnectionError("caiu")
        link, team = self.rows[0]["Link"], self.rows[0]["Team"]
        if tables == "Tournaments" and "LPL/2024 Season" not in where:
            return []
        if tables == "Players":
            return [{"OverviewPage": link, "Country": "China"}]
        if tables == "PlayerRedirects":
            return []
        if tables == "IndividualAchievements":
            return [{"Player": link, "OverviewPage": "LPL/2024 Season/Spring Season",
                     "Description": "All-Pro 1st Team"}]
        if tables == "TournamentResults":
            return [{"Event": "LPL/2024 Season/Spring Playoffs", "Team": team,
                     "Place_Number": "1"}]
        return super().query(tables, fields, where=where, order_by=order_by, join_on=join_on)


def _count(session, entity):
    return session.scalar(select(func.count()).select_from(entity))


def test_build_refuses_a_database_with_players(db_session, tmp_path):
    db_session.add(Player(handle="x", primary_role=Role.MID))
    db_session.flush()
    client = _FakeCargo(rows=[])
    with pytest.raises(DatabaseNotEmpty):
        build(db_session, client, tmp_path)
    assert client.wheres == []  # parou antes de pedir ou gravar qualquer coisa


def test_build_runs_every_step_on_an_empty_database(db_session, tmp_path, capsys):
    build(db_session, _Cargo(), tmp_path)
    assert _count(db_session, PlayerSeasonProfile) == 10
    assert _count(db_session, PlayerSeasonOverall) == 10
    assert _count(db_session, TeamSeasonOverall) == 2
    assert _count(db_session, PlayerAward) == 1
    assert db_session.scalars(select(Player.country).where(Player.country.is_not(None))).all() == ["China"]
    assert 1 in db_session.scalars(select(TeamSeason.final_standing)).all()
    out = capsys.readouterr().out
    for title in ("Stats ETL", "bio ETL", "Awards & Standings ETL", "cartas", "times"):
        assert title in out


def test_later_failure_keeps_the_committed_steps(db_session, tmp_path):
    with pytest.raises(ConnectionError):
        build(db_session, _Cargo(fail_table="IndividualAchievements"), tmp_path)
    db_session.rollback()
    assert _count(db_session, PlayerSeasonProfile) == 10
    assert db_session.scalars(select(Player.country).where(Player.country.is_not(None))).all() == ["China"]
