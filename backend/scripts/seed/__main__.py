"""python -m scripts.seed — gera o dataset default e carrega no banco."""
from __future__ import annotations

from collections import Counter

from scripts.seed.config import DEFAULT_CONFIG
from scripts.seed.generate import generate
from scripts.seed.load import load
from src.shared_kernel.database import SessionLocal


def main() -> None:
    data = generate(DEFAULT_CONFIG)

    session = SessionLocal()
    try:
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
