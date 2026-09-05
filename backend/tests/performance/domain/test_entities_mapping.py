# `roster` importado só pelo efeito colateral: registra os FK targets
# (players, team_seasons) em Base.metadata antes de resolver as ForeignKey.
from src.performance.domain import entities as e
from src.roster.domain import entities as roster  # noqa: F401
from src.shared_kernel.database import Base


def test_all_performance_tables_registered():
    assert {
        "champions", "player_seasons", "player_soloq_snapshots",
        "player_champion_pool_pro", "player_champion_pool_soloq",
    } <= set(Base.metadata.tables)


def test_player_season_metrics_are_float_not_decimal():
    for name in ("kda", "cs_per_min", "gold_share", "damage_share",
                 "vision_score_per_min", "consistency_score", "kill_participation"):
        col = e.PlayerSeasonProfile.__table__.c[name]
        assert col.type.asdecimal is False, name


def test_player_season_role_and_fks():
    t = e.PlayerSeasonProfile.__table__
    assert t.c.role.type.name == "role_type"
    assert any(fk.column.table.name == "players" for fk in t.c.player_id.foreign_keys)
    assert any(fk.column.table.name == "team_seasons" for fk in t.c.team_season_id.foreign_keys)


def test_as_metrics_dict_shape():
    row = e.PlayerSeasonProfile(
        player_id=1, team_season_id=1, role="MID", games_played=18,
        kda=3.5, cs_per_min=8.0, gold_share=0.22, kill_participation=0.6,
        damage_share=0.24, vision_score_per_min=1.0, consistency_score=70.0,
    )
    d = row.as_metrics_dict()
    assert set(d) == {
        "kda", "cs_per_min", "gold_share", "kill_participation",
        "damage_share", "vision_score_per_min", "consistency_score",
    }
    assert d["kda"] == 3.5


def test_champion_pool_winrate():
    assert e.PlayerChampionPoolPro(games=10, wins=6).winrate == 0.6
    assert e.PlayerChampionPoolPro(games=0, wins=0).winrate == 0.0


def test_champion_pool_pro_unique():
    t = e.PlayerChampionPoolPro.__table__
    uniques = {tuple(sorted(c.name for c in con.columns))
               for con in t.constraints if con.__class__.__name__ == "UniqueConstraint"}
    assert ("champion_id", "player_season_id") in uniques


def test_champion_pool_entry_removed():
    assert not hasattr(e, "ChampionPoolEntry")


def test_enum_columns_use_shared_pg_enum_names():
    assert e.PlayerSeasonProfile.__table__.c.source.type.name == "data_source"
    assert e.SoloQSnapshot.__table__.c.source.type.name == "data_source"
    assert e.Champion.__table__.c.primary_class.type.name == "champion_class"
