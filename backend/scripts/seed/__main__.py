"""python -m scripts.seed — gera o dataset default e carrega no banco."""
from __future__ import annotations

from collections import Counter

from sqlalchemy import text

from scripts.seed.config import DEFAULT_CONFIG
from scripts.seed.generate import generate
from scripts.seed.load import load
from src.shared_kernel.database import SessionLocal

_ALL_TABLES = (
    "manager_run_slots",
    "manager_runs",
    "player_season_overall",
    "external_identity",
    "league_runs",
    "team_season_overall",
    "player_champion_pool_soloq",
    "player_champion_pool_pro",
    "player_soloq_snapshots",
    "player_seasons",
    "game_objectives",
    "game_player_timeline_snapshots",
    "game_player_stats",
    "games",
    "matches",
    "team_seasons",
    "seasons",
    "leagues",
    "teams",
    "players",
    "champions",
    "regions",
)


def main() -> None:
    data = generate(DEFAULT_CONFIG)

    session = SessionLocal()
    try:
        session.execute(
            text(f"TRUNCATE TABLE {', '.join(_ALL_TABLES)} RESTART IDENTITY CASCADE")
        )
        session.commit()
        load(session, data)
        session.commit()
    finally:
        session.close()

    team_region = {t["id"]: t["region_id"] for t in data.teams}
    ts_meta = {
        ts["id"]: (ts["season_id"], team_region[ts["team_id"]])
        for ts in data.team_seasons
    }
    cohorts = Counter(
        (ps["role"].value, *ts_meta[ps["team_season_id"]]) for ps in data.player_seasons
    )

    print("seed carregado:")
    for name, rows in data.tables_in_fk_order():
        print(f"  {name:32s} {len(rows):>6d}")
    sizes = sorted(cohorts.values())
    print(f"  cohorts (role x season x região): {len(cohorts)}")
    print(f"  tamanho de cohort  min={sizes[0]}  max={sizes[-1]}")


if __name__ == "__main__":
    main()
