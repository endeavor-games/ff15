from __future__ import annotations

from datetime import date

from src.performance.infrastructure.etl.riot.service import build_pool, build_snapshot


def test_build_snapshot_maps_solo_queue_entry():
    entries = [
        {"queueType": "RANKED_FLEX_SR", "tier": "GOLD", "rank": "I", "leaguePoints": 10},
        {"queueType": "RANKED_SOLO_5x5", "tier": "DIAMOND", "rank": "II", "leaguePoints": 42},
    ]

    snap = build_snapshot(7, "kr", entries, date(2026, 9, 5))

    assert snap.player_id == 7
    assert snap.snapshot_date == date(2026, 9, 5)
    assert snap.server_region == "kr"
    assert snap.rank_tier == "DIAMOND II"
    assert snap.lp == 42


def test_build_snapshot_unranked_when_no_solo_queue_entry():
    snap = build_snapshot(7, "kr", [], date(2026, 9, 5))

    assert snap.rank_tier is None
    assert snap.lp is None


def test_build_pool_maps_mastery_entries_via_champion_map():
    entries = [
        {"championId": 103, "championPoints": 500000},
        {"championId": 238, "championPoints": 12000},
    ]
    champion_map = {103: "Ahri", 238: "Zed"}

    pool = build_pool(entries, champion_map)

    assert {(p.champion_name, p.mastery_points) for p in pool} == {
        ("Ahri", 500000), ("Zed", 12000),
    }


def test_build_pool_skips_champions_missing_from_map():
    pool = build_pool([{"championId": 9999, "championPoints": 1}], champion_map={})

    assert pool == []


def test_build_pool_keeps_only_mapped_entries_in_mixed_case():
    pool = build_pool(
        [
            {"championId": 103, "championPoints": 500000},
            {"championId": 9999, "championPoints": 1},
        ],
        champion_map={103: "Ahri"},
    )

    assert [(p.champion_name, p.mastery_points) for p in pool] == [("Ahri", 500000)]
