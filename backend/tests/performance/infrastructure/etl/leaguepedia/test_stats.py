import pytest

from src.performance.domain.etl import aggregate
from src.performance.infrastructure.etl.leaguepedia.stats import (
    display_handle,
    fetch_scoreboards,
    keep_full_seasons,
    scoreboard_to_rows,
    team_name,
)
from src.shared_kernel.value_objects import Role

_ROLES = ["Top", "Jungle", "Mid", "Bot", "Support"]
_LINKS = ["Ahn (X)", "Jiejie", "Knight (Zhuo Ding)", "Leave", "Meiko"]
_RIVALS = ["Zika", "Wei", "Xiaohu", "Light", "Crisp"]


def _game(gameid, gold=None, team="EDward Gaming"):
    """Dez linhas do Cargo: `team` (vencedor) contra um adversário fixo."""
    gold = gold or [11000, 9000, 12000, 13000, 7000]
    return [
        {
            "GameId": gameid, "Link": link, "Team": name, "Role": role,
            "Champion": f"Champ{i}", "Kills": str(i + 1), "Deaths": "2",
            "Assists": "5", "Gold": str(gold[i]), "CS": "250",
            "DamageToChampions": str(10000 + i * 1000), "VisionScore": "40",
            "PlayerWin": win, "Gamelength_Number": "30.5",
            "DateTime_UTC": "2024-01-17 09:20:00", "Patch": "14.1",
        }
        for name, links, win in ((team, _LINKS, "Yes"), ("Weibo Gaming", _RIVALS, "No"))
        for i, (link, role) in enumerate(zip(links, _ROLES))
    ]


def _games(n, team="EDward Gaming", start=0):
    return [row for i in range(n) for row in _game(f"G{start + i}", team=team)]


def test_a_game_becomes_ten_rows_with_shares_from_the_five_teammates():
    rows, dropped = scoreboard_to_rows(
        _game("G1", gold=[10000, 8000, 12000, 9000, 6000]), "LPL", 2024)
    assert dropped == 0 and len(rows) == 10
    mid = next(r for r in rows if r.playerid == "Knight (Zhuo Ding)")
    assert mid.playername == "Knight" and mid.split == "Ano" and mid.league == "LPL"
    assert mid.earnedgoldshare == pytest.approx(12000 / 45000)
    assert mid.damageshare == pytest.approx(12000 / 60000)
    assert mid.teamkills == sum(r.kills for r in rows if r.teamname == mid.teamname)
    assert mid.gamelength == round(30.5 * 60) and mid.monsterkills == 0
    assert mid.patch == "14.01" and mid.date.isoformat() == "2024-01-17"
    assert mid.result == 1 and mid.minionkills == 250
    assert {r.role for r in rows} == set(Role)  # "Bot" vira ADC


@pytest.mark.parametrize("raw, shown", [
    ("LYON (2024 American Team)", "LYON"),
    ("Evil Geniuses.NA", "Evil Geniuses"),
    ("Ninjas in Pyjamas.CN", "Ninjas in Pyjamas"),
    ("Gen.G", "Gen.G"),
    ("BRION", "OKSavingsBank BRION"),
])
def test_team_name_drops_wiki_codes_and_follows_renames(raw, shown):
    assert team_name(raw) == shown


def test_a_team_renamed_mid_year_stays_one_team():
    raw = _games(3, team="FearX") + _games(3, team="BNK FEARX", start=3)
    rows, _ = scoreboard_to_rows(raw, "LCK", 2024)
    agg, _ = keep_full_seasons(aggregate(rows))  # 3 + 3 jogos: passa do mínimo de 5
    assert {(r.teamid, r.teamname) for r in rows if r.playername == "Jiejie"} == {
        ("BNK FEARX", "BNK FEARX")}
    [jiejie] = [p for p in agg.player_seasons if p.playername == "Jiejie"]
    assert jiejie.games_played == 6


def test_field_names_with_spaces_are_accepted():
    raw = _game("G1")
    for r in raw:
        r["Gamelength Number"] = r.pop("Gamelength_Number")
        r["DateTime UTC"] = r.pop("DateTime_UTC")
    rows, dropped = scoreboard_to_rows(raw, "LPL", 2024)
    assert dropped == 0 and len(rows) == 10


def test_a_row_without_vision_drops_only_that_player():
    raw = _game("G1")
    raw[3]["VisionScore"] = ""
    rows, dropped = scoreboard_to_rows(raw, "LPL", 2024)
    assert dropped == 1 and len(rows) == 9


def test_a_team_without_the_five_totals_is_dropped():
    raw = _game("G1")
    raw[3]["Gold"] = ""  # sem o ouro de um, a fatia dos outros quatro sairia inflada
    rows, dropped = scoreboard_to_rows(raw, "LPL", 2024)
    assert dropped == 5 and {r.teamname for r in rows} == {"Weibo Gaming"}


def test_display_handle_strips_the_disambiguation():
    assert display_handle("Envy (Bruno Farias)") == "Envy"
    assert display_handle("Faker") == "Faker"


def test_a_player_who_changed_team_mid_year_gets_one_season_per_team():
    raw = _games(6, team="EDward Gaming") + _games(6, team="Top Esports", start=100)
    agg = aggregate(scoreboard_to_rows(raw, "LPL", 2024)[0])
    mine = [p for p in agg.player_seasons if p.playerid == "Ahn (X)"]
    assert sorted((p.teamname, p.games_played) for p in mine) == [
        ("EDward Gaming", 6), ("Top Esports", 6)]


def test_seasons_with_fewer_than_five_games_are_left_out():
    agg = aggregate(scoreboard_to_rows(_games(4), "LCK", 2023)[0])
    kept, removed = keep_full_seasons(agg)
    assert kept.player_seasons == () and removed == len(agg.player_seasons)


class _FakeCargo:
    """Responde Tournaments com as páginas dadas e ScoreboardPlayers com `rows`."""

    def __init__(self, tournaments=("LPL/2024 Season/Spring Season",), rows=(), fail_on=None):
        self.tournaments, self.rows, self.fail_on = tournaments, rows, fail_on
        self.wheres = []

    def query(self, tables, fields, *, where=None, order_by=None, join_on=None):
        if self.fail_on and self.fail_on in where:
            raise ConnectionError("caiu")
        self.wheres.append(where)
        if tables == "Tournaments":
            return [{"OverviewPage": page} for page in self.tournaments]
        return list(self.rows)


class _FailingCargo:
    def query(self, *args, **kwargs):
        raise AssertionError("não devia pedir nada")


def test_second_fetch_reads_the_cache_and_asks_nothing(tmp_path):
    client = _FakeCargo(tournaments=["LPL/2024 Season/Spring Season"], rows=_game("G1"))
    first = fetch_scoreboards(client, tmp_path, "LPL", 2024)
    second = fetch_scoreboards(_FailingCargo(), tmp_path, "LPL", 2024)
    assert first == second and len(first) == 10


def test_lcs_2025_asks_for_lta_north(tmp_path):
    client = _FakeCargo(tournaments=[], rows=[])
    assert fetch_scoreboards(client, tmp_path, "LCS", 2025) == []
    assert "LTA North/2025 Season/%" in client.wheres[0]
    assert len(client.wheres) == 1  # sem torneio, não pede súmula


def test_after_a_failure_only_the_missing_query_is_asked_again(tmp_path):
    pages = ["LPL/2024 Season/Spring Season", "LPL/2024 Season/Summer Season"]
    broken = _FakeCargo(pages, _game("G1"), fail_on="Summer")
    with pytest.raises(ConnectionError):
        fetch_scoreboards(broken, tmp_path, "LPL", 2024)
    again = _FakeCargo(pages, _game("G1"))
    assert len(fetch_scoreboards(again, tmp_path, "LPL", 2024)) == 20
    assert len(again.wheres) == 1 and "Summer" in again.wheres[0]


def test_the_link_gets_the_wiki_page_title_capital():
    """O scoreboard guarda a caixa digitada; o título da página começa em maiúscula."""
    raw = _game("G1")
    raw[0]["Link"], raw[1]["Link"] = "tinowns", "brTT"
    rows, dropped = scoreboard_to_rows(raw, "CBLOL", 2024)
    assert dropped == 0
    assert [(r.playerid, r.playername) for r in rows[:2]] == [
        ("Tinowns", "Tinowns"), ("BrTT", "BrTT")]


def test_an_empty_tournaments_answer_is_not_cached(tmp_path):
    assert fetch_scoreboards(_FakeCargo(tournaments=[]), tmp_path, "LPL", 2024) == []
    assert list(tmp_path.iterdir()) == []
    later = _FakeCargo(rows=_game("G1"))
    assert len(fetch_scoreboards(later, tmp_path, "LPL", 2024)) == 10
