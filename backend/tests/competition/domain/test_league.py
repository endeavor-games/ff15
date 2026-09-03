import pytest

from src.competition.domain.league import (
    FeedRef,
    GroupMatchup,
    GroupStage,
    GroupStanding,
    InvalidLeagueSize,
    PlayoffBracket,
    ResolvedTie,
    SeriesResult,
    StandingsCalculator,
    assign_final_standings,
    split_groups_from_pairs,
)


def _sr(a, b, winner, ga, gb):
    return SeriesResult(team_a_id=a, team_b_id=b, winner_id=winner, games_a=ga, games_b=gb)


def test_split_snake_10_teams():
    plan = GroupStage.build(list(range(1, 11)))  # seeds 1..10
    assert plan.groups["A"] == [1, 4, 5, 8, 9]
    assert plan.groups["B"] == [2, 3, 6, 7, 10]


def test_split_snake_8_teams():
    plan = GroupStage.build(list(range(1, 9)))
    assert plan.groups["A"] == [1, 4, 5, 8]
    assert plan.groups["B"] == [2, 3, 6, 7]


def test_split_odd_group_a_gets_extra():
    plan = GroupStage.build(list(range(1, 10)))  # 9 teams
    assert len(plan.groups["A"]) == 5
    assert len(plan.groups["B"]) == 4
    # n=7: o snake sozinho daria A=3/B=4 — rebalanceado pra A levar o extra.
    p7 = GroupStage.build(list(range(1, 8)))
    assert len(p7.groups["A"]) == 4
    assert len(p7.groups["B"]) == 3


def test_split_odd_n11_group_a_gets_extra():
    # (n-1)/2 = 5 é ímpar → o snake A/B/B/A daria o extra ao grupo B (A=5, B=6).
    # O rebalanceamento (spec §2.1) devolve o extra pro A.
    plan = GroupStage.build(list(range(1, 12)))  # 11 teams
    assert len(plan.groups["A"]) == 6 and len(plan.groups["B"]) == 5
    # partição exaustiva e disjunta
    assert sorted(plan.groups["A"] + plan.groups["B"]) == list(range(1, 12))
    # schedule ainda é round-robin intra-grupo: C(6,2) + C(5,2) = 15 + 10
    per_group = {"A": 0, "B": 0}
    for m in plan.matchups:
        per_group[m.group] += 1
        assert m.team_a_id in plan.groups[m.group]
        assert m.team_b_id in plan.groups[m.group]
    assert per_group == {"A": 15, "B": 10}


def test_round_robin_schedule_is_complete_and_intra_group():
    plan = GroupStage.build(list(range(1, 11)))
    per_group = {"A": 0, "B": 0}
    for m in plan.matchups:
        per_group[m.group] += 1
        assert m.team_a_id in plan.groups[m.group]
        assert m.team_b_id in plan.groups[m.group]
    assert per_group == {"A": 10, "B": 10}  # C(5,2)
    pairs = {frozenset((m.team_a_id, m.team_b_id)) for m in plan.matchups}
    assert len(pairs) == 20  # sem repetição


def test_rejects_fewer_than_six():
    with pytest.raises(InvalidLeagueSize) as ei:
        GroupStage.build([1, 2, 3, 4, 5])
    assert ei.value.n_teams == 5


def test_six_teams_allowed_degenerate():
    plan = GroupStage.build([1, 2, 3, 4, 5, 6])
    assert len(plan.groups["A"]) == 3 and len(plan.groups["B"]) == 3
    assert isinstance(plan.matchups[0], GroupMatchup)


def test_standings_orders_by_wins():
    ids = [1, 2, 3]
    results = [
        _sr(1, 2, 1, 2, 0),
        _sr(1, 3, 1, 2, 1),
        _sr(2, 3, 2, 2, 0),
    ]
    table = StandingsCalculator.rank(ids, results, seed=0)
    assert [s.team_season_id for s in table] == [1, 2, 3]
    assert [s.rank for s in table] == [1, 2, 3]
    assert table[0].wins == 2 and table[0].losses == 0
    assert isinstance(table[0], GroupStanding)


def test_standings_head_to_head_breaks_two_way_tie():
    # 4 teams, records 2-1 / 2-1 / 1-2 / 1-2 -> two 2-way ties, each broken by H2H.
    # team1 has the BETTER game diff (+2 vs team2's +1) but still ranks below
    # team2, which beat it head-to-head -> proves H2H takes precedence over
    # game diff.
    #   team1 series: L 1-2 vs 2, W 2-0 vs 3, W 2-1 vs 4  -> games 5-3 (+2)
    #   team2 series: W 2-1 vs 1, W 2-1 vs 3, L 1-2 vs 4  -> games 5-4 (+1)
    ids = [1, 2, 3, 4]
    results = [
        _sr(1, 2, 2, 1, 2),   # team2 beats team1 (1-2)
        _sr(1, 3, 1, 2, 0),   # team1 beats team3
        _sr(1, 4, 1, 2, 1),   # team1 beats team4
        _sr(2, 3, 2, 2, 1),   # team2 beats team3
        _sr(2, 4, 4, 1, 2),   # team4 beats team2
        _sr(3, 4, 3, 2, 0),   # team3 beats team4
    ]
    table = StandingsCalculator.rank(ids, results, seed=0)
    assert [s.team_season_id for s in table] == [2, 1, 3, 4]


def test_standings_stacked_two_way_head_to_head():
    # wins: 1->2, 2->1, 3->1, 4->2 -> dois blocos de empate de 2, cada um
    # resolvido pelo confronto direto (4 bateu 1; 2 bateu 3).
    ids = [1, 2, 3, 4]
    results = [
        _sr(1, 2, 1, 2, 0), _sr(1, 3, 1, 2, 0), _sr(1, 4, 4, 0, 2),
        _sr(2, 3, 2, 2, 1), _sr(2, 4, 4, 1, 2),
        _sr(3, 4, 3, 2, 1),
    ]
    table = StandingsCalculator.rank(ids, results, seed=0)
    assert [s.team_season_id for s in table] == [4, 1, 2, 3]


def test_standings_game_diff_breaks_three_way_cycle():
    # empate de vitorias (todos 1-1) + ciclo perfeito de H2H -> game diff e o
    # unico criterio de desempate. Diffs distintos -> ordem deterministica,
    # independente da seed.
    #   A bate B 2-0 ; B bate C 2-0 ; C bate A 2-1
    #   game diff: A = +1 (gw3/gl2), B = 0 (gw2/gl2), C = -1 (gw2/gl3)
    ids = [100, 200, 300]
    results = [
        _sr(100, 200, 100, 2, 0),
        _sr(200, 300, 200, 2, 0),
        _sr(300, 100, 300, 2, 1),
    ]
    table = StandingsCalculator.rank(ids, results, seed=0)
    assert [s.team_season_id for s in table] == [100, 200, 300]
    assert (table[0].games_won, table[0].games_lost) == (3, 2)
    # troca de seed nao muda nada: game diff decide sozinho
    other = StandingsCalculator.rank(ids, results, seed=7)
    assert [s.team_season_id for s in other] == [100, 200, 300]


def test_standings_seeded_shuffle_is_deterministic_and_seed_sensitive():
    # empate total: 3 times, cada um 1-1, game diff 0, H2H 1-1
    ids = [10, 20, 30]
    results = [
        _sr(10, 20, 10, 2, 1), _sr(20, 30, 20, 2, 1), _sr(30, 10, 30, 2, 1),
    ]
    a = [s.team_season_id for s in StandingsCalculator.rank(ids, results, seed=1)]
    b = [s.team_season_id for s in StandingsCalculator.rank(ids, results, seed=1)]
    assert a == b
    seeds = {tuple(s.team_season_id for s in StandingsCalculator.rank(ids, results, seed=k))
             for k in range(20)}
    assert len(seeds) > 1  # a seed muda a ordem em algum caso


def test_bracket_structure():
    q = {"A": [1, 2, 3], "B": [4, 5, 6]}
    plan = PlayoffBracket.build(q)
    by_slot = {t.slot: t for t in plan.ties}
    assert [t.slot for t in plan.ties] == ["QF1", "QF2", "SF1", "SF2", "F"]
    assert (by_slot["QF1"].a, by_slot["QF1"].b) == (2, 6)   # A2 vs B3
    assert (by_slot["QF2"].a, by_slot["QF2"].b) == (5, 3)   # B2 vs A3
    assert by_slot["SF1"].a == 1 and by_slot["SF1"].b == FeedRef("QF2")
    assert by_slot["SF2"].a == 4 and by_slot["SF2"].b == FeedRef("QF1")
    assert by_slot["F"].a == FeedRef("SF1") and by_slot["F"].b == FeedRef("SF2")


def test_bracket_formats():
    plan = PlayoffBracket.build({"A": [1, 2, 3], "B": [4, 5, 6]})
    fmt = {t.slot: t.fmt for t in plan.ties}
    assert fmt == {"QF1": "BO3", "QF2": "BO3", "SF1": "BO3", "SF2": "BO3", "F": "BO5"}
    rounds = {t.slot: t.round for t in plan.ties}
    assert rounds == {"QF1": 1, "QF2": 1, "SF1": 2, "SF2": 2, "F": 3}


def _standing(tid, rank, gd):
    return GroupStanding(team_season_id=tid, wins=0, losses=0,
                         games_won=max(gd, 0), games_lost=max(-gd, 0), rank=rank)


def _full_standings():
    return {
        "A": [_standing(1, 1, 5), _standing(2, 2, 3), _standing(3, 3, 1),
              _standing(4, 4, -2), _standing(5, 5, -4)],
        "B": [_standing(6, 1, 5), _standing(7, 2, 3), _standing(8, 3, 1),
              _standing(9, 4, -2), _standing(10, 5, -4)],
    }


def _resolved(champion, runner, sf_losers, qf_losers):
    # QF1: 2 vs 8, QF2: 7 vs 3 ; SF1: 1 vs w(QF2), SF2: 6 vs w(QF1)
    return [
        ResolvedTie("QF1", 1, 2, 8, 2 if 8 in qf_losers else 8),
        ResolvedTie("QF2", 1, 7, 3, 7 if 3 in qf_losers else 3),
        ResolvedTie("SF1", 2, 1, 3, 1 if 3 in sf_losers else 3),
        ResolvedTie("SF2", 2, 6, 2, 6 if 2 in sf_losers else 2),
        ResolvedTie("F", 3, 1, 6, champion),
    ]


def test_final_standings_is_bijection_1_to_n():
    standings = _full_standings()
    resolved = _resolved(champion=1, runner=6, sf_losers={3, 2}, qf_losers={8, 7})
    out = assign_final_standings(list(range(1, 11)), standings, resolved)
    # Exact bijection with spec ordering (rank, game_diff, team_id)
    # Champion 1, runner-up 6; SF losers 2,3 ordered by (rank2,gd3) < (rank3,gd1) → 2(pos3), 3(pos4);
    # QF losers 7,8 ordered by (rank2,gd3) < (rank3,gd1) → 7(pos5), 8(pos6);
    # non-qualified [4,5,9,10] ordered by (rank4,gd-2) < (rank4,gd-2) [by id] < (rank5,gd-4) →
    # 4(pos7), 9(pos8), 5(pos9), 10(pos10)
    assert out == {1: 1, 6: 2, 2: 3, 3: 4, 7: 5, 8: 6, 4: 7, 9: 8, 5: 9, 10: 10}
    # Verify it's still a bijection 1..N
    assert sorted(out.values()) == list(range(1, 11))


def test_final_standings_non_qualified_ordered_by_group_rank():
    standings = _full_standings()
    resolved = _resolved(champion=1, runner=6, sf_losers={3, 2}, qf_losers={8, 7})
    out = assign_final_standings(list(range(1, 11)), standings, resolved)
    # rank 4 de cada grupo (4 e 9) vêm antes do rank 5 (5 e 10)
    assert max(out[4], out[9]) < min(out[5], out[10])


def test_final_standings_game_diff_ordering_in_non_qualified():
    # Two non-qualified teams with same rank but different game diffs should order by game_diff desc.
    # Key property: higher-gd team must have HIGHER team_id so that -gd term is strictly necessary.
    standings = {
        "A": [_standing(1, 1, 5), _standing(2, 2, 3), _standing(3, 3, 1),
              _standing(4, 4, -5), _standing(5, 4, 10)],  # Teams 4 & 5 both rank 4: 5 has higher gd
        "B": [_standing(6, 1, 5), _standing(7, 2, 3), _standing(8, 3, 1),
              _standing(9, 4, -2), _standing(10, 5, -4)],
    }
    resolved = _resolved(champion=1, runner=6, sf_losers={3, 2}, qf_losers={8, 7})
    out = assign_final_standings(list(range(1, 11)), standings, resolved)
    # Teams 4 (rank4,gd=-5) and 5 (rank4,gd=+10) both have rank 4, but 5's higher gd trumps higher id.
    # non-qualified after removals: [4, 5, 9, 10]
    # With key (rank, -gd, id): 5(4,-10,5) < 4(4,5,4) < 9(4,2,9) < 10(5,4,10)
    # Positions: 5→7, 4→8, 9→9, 10→10
    assert out[5] < out[4]  # Team 5 (higher gd) ranks better than team 4 despite higher id


def test_split_groups_from_pairs():
    pairs = [(1, 4), (1, 5), (4, 5), (2, 3), (2, 6), (3, 6)]
    groups = split_groups_from_pairs(pairs)
    assert groups["A"] == [1, 4, 5]
    assert groups["B"] == [2, 3, 6]
