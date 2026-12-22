"""CSVs da Oracle's Elixir em `game_shapes.json`: o formato de cada jogo real, do lado do vencedor.

Uso (de `backend/`, com os CSVs em `data/oracles_elixir/`): `python -m scripts.oe_game_shapes`
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

YEARS = (2023, 2024, 2025)
LEAGUES = {"LCK", "LPL", "LEC", "LCS", "CBLOL", "PCS", "VCS", "LJL", "LTA", "LTA N", "LTA S", "FST", "WLDs", "MSI"}
KILLS = ["killsat10", "killsat15", "killsat20", "killsat25", "teamkills"]
COUNTS = ["towers", "inhibitors", "dragons", "elders", "heralds", "barons"]
FIRSTS = {"blood": "firstblood", "dragon": "firstdragon", "tower": "firsttower", "baron": "firstbaron"}
COLUMNS = [
    "gameid", "league", "position", "datacompleteness", "result", "gamelength", "golddiffat15",
    *KILLS, *COUNTS, *FIRSTS.values(),
]
#: O mínimo para chegar ao Nexus: uma rota inteira mais as duas torres dele, e um inibidor.
MIN_TOWERS, MIN_INHIBITORS = 5, 1

DATA = Path("data/oracles_elixir")
OUT = Path("src/simulation/domain/game_shapes.json")


def _int(x) -> int:
    return 0 if pd.isna(x) else int(x)


def build_shapes(frame: pd.DataFrame) -> list[dict]:
    teams = frame[
        (frame.position == "team") & (frame.datacompleteness == "complete") & frame.league.isin(LEAGUES)
    ]
    teams = teams.copy()
    # Marca depois do fim do jogo vem vazia: vale o total.
    for mark, col in zip((10, 15, 20, 25), KILLS, strict=False):
        after = teams.gamelength <= mark * 60
        teams.loc[after, col] = teams.loc[after, col].fillna(teams.loc[after, "teamkills"])
    shapes = []
    for _, game in teams.groupby("gameid", sort=False):
        if len(game) != 2 or set(game.result) != {0, 1} or game[KILLS].isna().any().any():
            continue
        # Abates zerados até os 20 num jogo mais longo são falha de registro, não um jogo real.
        if game.killsat20.sum() == 0 and game.gamelength.iloc[0] > 21 * 60:
            continue
        w, lo = game[game.result == 1].iloc[0], game[game.result == 0].iloc[0]
        shape = {"minutes": round(float(w.gamelength) / 60, 1)}
        shape["kills_w"] = [_int(w[c]) for c in KILLS]
        shape["kills_l"] = [_int(lo[c]) for c in KILLS]
        for c in COUNTS:
            shape[f"{c}_w"], shape[f"{c}_l"] = _int(w[c]), _int(lo[c])
        # Rendição: na simulação o Nexus sempre cai.
        shape["towers_w"] = max(shape["towers_w"], MIN_TOWERS)
        shape["inhibitors_w"] = max(shape["inhibitors_w"], MIN_INHIBITORS)
        shape["first"] = {
            k: "w" if _int(w[c]) else "l" if _int(lo[c]) else None for k, c in FIRSTS.items()
        }
        shape["gd15"] = _int(w.golddiffat15)
        shapes.append(shape)
    return shapes


def main() -> None:
    frame = pd.concat(
        pd.read_csv(DATA / f"{y}_LoL_esports_match_data_from_OraclesElixir.csv", usecols=COLUMNS, low_memory=False)
        for y in YEARS
    )
    shapes = build_shapes(frame)
    source = "Oracle's Elixir (oracleselixir.com), " + f"{YEARS[0]}-{YEARS[-1]}"
    fields = list(shapes[0])
    rows = [[shape[f] for f in fields] for shape in shapes]
    OUT.write_text(
        json.dumps({"source": source, "fields": fields, "shapes": rows}, separators=(",", ":")), encoding="utf-8"
    )
    print(f"{len(shapes)} jogos, {OUT.stat().st_size / 1e6:.1f} MB em {OUT}")


if __name__ == "__main__":
    main()
