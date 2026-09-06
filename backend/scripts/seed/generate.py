"""Gerador de dataset sintético — puro, determinístico, sem I/O.

Toda aleatoriedade vem de um único numpy Generator semeado por
config.rng_seed. Mesma config -> saída idêntica.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field

import numpy as np

from scripts.seed.config import DEFAULT_CONFIG, SeedConfig
from scripts.seed.real_data import (
    REAL_CHAMPIONS,
    REAL_FREE_AGENTS,
    REAL_LEAGUES,
    REAL_ROSTERS,
    REAL_ROSTERS_BY_YEAR,
    REAL_TEAMS,
)
from src.rating.domain.services import GLOBAL_BASELINE, METRICS
from src.shared_kernel.value_objects import ChampionClass, DataSource, Role

ROLES: tuple[Role, ...] = (Role.TOP, Role.JUNGLE, Role.MID, Role.ADC, Role.SUPPORT)
ARCHETYPES = ("carry", "mediano", "fraco")
ARCHETYPE_OFFSET = {"carry": 1.8, "mediano": 0.0, "fraco": -1.8}
ARCHETYPE_P = (0.30, 0.40, 0.30)
TIER_BY_ARCHETYPE = {"carry": "CHALLENGER", "mediano": "GRANDMASTER", "fraco": "MASTER"}
YEARS = (2023, 2024, 2025)


@dataclass
class SeedData:
    regions: list[dict] = field(default_factory=list)
    leagues: list[dict] = field(default_factory=list)
    seasons: list[dict] = field(default_factory=list)
    teams: list[dict] = field(default_factory=list)
    team_seasons: list[dict] = field(default_factory=list)
    players: list[dict] = field(default_factory=list)
    champions: list[dict] = field(default_factory=list)
    player_seasons: list[dict] = field(default_factory=list)
    player_champion_pool_pro: list[dict] = field(default_factory=list)
    player_soloq_snapshots: list[dict] = field(default_factory=list)
    player_champion_pool_soloq: list[dict] = field(default_factory=list)

    def tables_in_fk_order(self) -> list[tuple[str, list[dict]]]:
        return [
            ("regions", self.regions),
            ("leagues", self.leagues),
            ("seasons", self.seasons),
            ("teams", self.teams),
            ("team_seasons", self.team_seasons),
            ("players", self.players),
            ("champions", self.champions),
            ("player_seasons", self.player_seasons),
            ("player_champion_pool_pro", self.player_champion_pool_pro),
            ("player_soloq_snapshots", self.player_soloq_snapshots),
            ("player_champion_pool_soloq", self.player_champion_pool_soloq),
        ]


class _Ids:
    """Contadores sequenciais de id sintético (usados como FK dentro do SeedData)."""

    def __init__(self) -> None:
        self._n: dict[str, int] = {}

    def next(self, table: str) -> int:
        self._n[table] = self._n.get(table, 0) + 1
        return self._n[table]


def _country_to_home_region_id(
    country: str | None, current_region_id: int, region_ids: dict[str, int]
) -> int:
    if not country:
        return current_region_id
    if country == "KR":
        return region_ids.get("LCK", region_ids.get("KR", current_region_id))
    if country == "CN":
        return region_ids.get("LPL", region_ids.get("CN", current_region_id))
    if country == "BR":
        return region_ids.get("CBLOL", region_ids.get("BR", current_region_id))
    if country in ("US", "CA"):
        return region_ids.get(
            "LTA-N", region_ids.get("LCS", region_ids.get("NA", current_region_id))
        )
    if country in (
        "DE", "FR", "ES", "DK", "SE", "PL", "CZ", "SI", "BE", "GR", "RO", "NL", "BG", "HR", "TR"
    ):
        return region_ids.get("LEC", region_ids.get("EU", current_region_id))
    return current_region_id


def _make_player(
    ids: _Ids,
    rng: np.random.Generator,
    code: str,
    region_id: int,
    region_ids: dict[str, int],
    role: Role,
    import_rate: float,
    curated: dict | None = None,
    used_handles: set[str] | None = None,
) -> tuple[dict, str]:
    if not curated:
        raise ValueError(
            f"Falta pro-player real curado para: região={code}, rota={role.value}. "
            f"Geração de jogadores sintéticos proibida."
        )
    handle = curated["handle"]
    if used_handles is not None and handle in used_handles:
        raise ValueError(
            f"Conflito de handle duplicado para pro-player real: {handle} já está em uso."
        )

    pid = ids.next("players")
    real_name = curated.get("real_name")
    country = curated.get("country")
    home = _country_to_home_region_id(country, region_id, region_ids)
    birth_year = curated.get("birth_year", int(rng.integers(1998, 2006)))
    debut_year = curated.get("debut_year", int(rng.integers(2016, 2023)))
    archetype = curated.get("archetype", "mediano")

    if used_handles is not None:
        used_handles.add(handle)

    player = {
        "id": pid,
        "handle": handle,
        "real_name": real_name,
        "country": country,
        "home_region_id": home,
        "birth_year": birth_year,
        "primary_role": role,
        "debut_year": debut_year,
    }
    return player, archetype


def _metrics_row(rng, offset) -> dict[str, float]:
    row = {}
    for metric in METRICS:
        mean, std = GLOBAL_BASELINE[metric]
        row[metric] = round(float(rng.normal(mean + offset * std * 0.3, std * 0.3)), 4)
    return row


def generate(config: SeedConfig = DEFAULT_CONFIG) -> SeedData:
    rng = np.random.default_rng(config.rng_seed)
    ids = _Ids()
    data = SeedData()
    used_handles: set[str] = set()
    player_archetypes: dict[int, str] = {}
    players_by_id: dict[int, dict] = {}
    players_by_handle: dict[str, dict] = {}
    all_starters_handles = {
        p["handle"]
        for y in REAL_ROSTERS_BY_YEAR.values()
        for reg in y.values()
        for team in reg.values()
        for p in team.values()
    } | {
        p["handle"]
        for reg in REAL_ROSTERS.values()
        for team in reg.values()
        for p in team.values()
    }
    free_agents_pool: dict[Role, list[dict]] = {
        r: [p for p in REAL_FREE_AGENTS.get(r, []) if p["handle"] not in all_starters_handles]
        for r in ROLES
    }

    region_ids: dict[str, int] = {}
    for code in config.regions:
        rid = ids.next("regions")
        region_ids[code] = rid
        data.regions.append({"id": rid, "name": code, "code": code[:8]})

    for c in range(config.champions):
        cid = ids.next("champions")
        if c >= len(REAL_CHAMPIONS):
            raise ValueError(
                f"Catálogo de campeões insuficiente: requisitado {config.champions}, "
                f"mas apenas {len(REAL_CHAMPIONS)} campeões canônicos estão catalogados."
            )
        c_name, c_class, c_year = REAL_CHAMPIONS[c]
        data.champions.append({
            "id": cid,
            "name": c_name,
            "primary_class": c_class,
            "release_year": c_year,
        })
    champ_ids = [ch["id"] for ch in data.champions]

    for code in config.regions:
        region_id = region_ids[code]
        league_id = ids.next("leagues")
        l_name = REAL_LEAGUES.get(code, f"{code} League")
        data.leagues.append({
            "id": league_id, "region_id": region_id, "name": l_name, "tier": 1,
        })

        team_ids: list[int] = []
        team_strength: dict[int, float] = {}
        roster: dict[int, dict[Role, int]] = {}
        curated_teams = REAL_TEAMS.get(code, [])
        for t in range(config.teams_per_season):
            tid = ids.next("teams")
            team_ids.append(tid)
            if t < len(curated_teams):
                t_info = curated_teams[t]
                t_name = t_info["name"]
                t_short = t_info["short_code"]
                t_founded = t_info["founded_year"]
                base_str = t_info.get("strength", 0.0)
            else:
                raise ValueError(
                    f"Falta time real curado para: região={code}, index={t}. "
                    f"Geração de times sintéticos proibida."
                )

            team_strength[tid] = float(rng.normal(base_str, 0.3))
            data.teams.append({
                "id": tid, "name": t_name,
                "short_code": t_short, "region_id": region_id,
                "founded_year": t_founded,
            })
            roster[tid] = {}
            initial_roster = REAL_ROSTERS_BY_YEAR.get(YEARS[0], REAL_ROSTERS)
            for role in ROLES:
                curated_p = initial_roster.get(code, {}).get(t_short, {}).get(role)
                if not curated_p:
                    curated_p = REAL_ROSTERS.get(code, {}).get(t_short, {}).get(role)
                if curated_p and curated_p["handle"] in players_by_handle:
                    p = players_by_handle[curated_p["handle"]]
                    roster[tid][role] = p["id"]
                else:
                    player, arch = _make_player(
                        ids,
                        rng,
                        code,
                        region_id,
                        region_ids,
                        role,
                        config.import_rate,
                        curated=curated_p,
                        used_handles=used_handles,
                    )
                    data.players.append(player)
                    players_by_id[player["id"]] = player
                    players_by_handle[player["handle"]] = player
                    player_archetypes[player["id"]] = arch
                    roster[tid][role] = player["id"]

        for s_idx in range(config.seasons_per_league):
            # anos consecutivos a partir de YEARS[0]; split_name é constante,
            # então reciclar anos (s_idx % len(YEARS)) violaria
            # uq_seasons_league_id (league_id, year, split_name) quando
            # seasons_per_league > 3.
            year = YEARS[0] + s_idx
            season_id = ids.next("seasons")
            data.seasons.append({
                "id": season_id, "league_id": league_id, "year": year,
                "split_name": "Spring",
                "patch_start": f"{year - 2010}.1", "patch_end": f"{year - 2010}.8",
                "start_date": dt.date(year, 1, 15), "end_date": dt.date(year, 4, 15),
            })

            if s_idx > 0:
                for tid in team_ids:
                    t_short = next(t["short_code"] for t in data.teams if t["id"] == tid)
                    for role in ROLES:
                        old_player_id = roster[tid][role]
                        yearly_p = (
                            REAL_ROSTERS_BY_YEAR.get(year, {})
                            .get(code, {})
                            .get(t_short, {})
                            .get(role)
                        )
                        new_player_id: int | None = None
                        if yearly_p:
                            p_handle = yearly_p["handle"]
                            if p_handle in players_by_handle:
                                new_player_id = players_by_handle[p_handle]["id"]
                            else:
                                player, arch = _make_player(
                                    ids,
                                    rng,
                                    code,
                                    region_id,
                                    region_ids,
                                    role,
                                    config.import_rate,
                                    curated=yearly_p,
                                    used_handles=used_handles,
                                )
                                data.players.append(player)
                                players_by_id[player["id"]] = player
                                players_by_handle[player["handle"]] = player
                                player_archetypes[player["id"]] = arch
                                new_player_id = player["id"]

                            free_agents_pool[role] = [
                                p for p in free_agents_pool[role] if p["handle"] != p_handle
                            ]
                        elif rng.random() < config.roster_churn:
                            active_in_role = {
                                roster[t][role] for t in team_ids if role in roster[t]
                            }
                            chosen_idx: int | None = None
                            for idx, cand in enumerate(free_agents_pool[role]):
                                cand_h = cand["handle"]
                                if cand_h in players_by_handle:
                                    cand_id = players_by_handle[cand_h]["id"]
                                    if cand_id in active_in_role:
                                        continue
                                chosen_idx = idx
                                break

                            if chosen_idx is None:
                                raise ValueError(
                                    f"Pool de free agents reais esgotado para role={role.value}, região={code}, ano={year}."
                                )

                            fa = free_agents_pool[role].pop(chosen_idx)
                            if fa["handle"] in players_by_handle:
                                new_player_id = players_by_handle[fa["handle"]]["id"]
                            else:
                                player, arch = _make_player(
                                    ids,
                                    rng,
                                    code,
                                    region_id,
                                    region_ids,
                                    role,
                                    config.import_rate,
                                    curated=fa,
                                    used_handles=used_handles,
                                )
                                data.players.append(player)
                                players_by_id[player["id"]] = player
                                players_by_handle[player["handle"]] = player
                                player_archetypes[player["id"]] = arch
                                new_player_id = player["id"]

                        if new_player_id is not None and new_player_id != old_player_id:
                            roster[tid][role] = new_player_id
                            current_active = {
                                roster[t][role] for t in team_ids if role in roster[t]
                            }
                            if old_player_id not in current_active:
                                old_p = players_by_id[old_player_id]
                                if not any(p["handle"] == old_p["handle"] for p in free_agents_pool[role]):
                                    free_agents_pool[role].append(old_p)

            # ruído sorteado ANTES do sort — consumir o RNG dentro da key do
            # sorted() é determinístico só por acidente de implementação.
            standings_noise = {t: float(rng.normal(0, 0.2)) for t in team_ids}
            standings = sorted(
                team_ids, key=lambda x: -(team_strength[x] + standings_noise[x])
            )

            for tid in team_ids:
                ts_id = ids.next("team_seasons")
                data.team_seasons.append({
                    "id": ts_id, "team_id": tid, "season_id": season_id,
                    "final_standing": standings.index(tid) + 1,
                })
                for role in ROLES:
                    player_id = roster[tid][role]
                    archetype = player_archetypes.get(player_id) or str(
                        rng.choice(ARCHETYPES, p=ARCHETYPE_P)
                    )
                    offset = ARCHETYPE_OFFSET[archetype] + team_strength[tid]
                    games_played = int(rng.integers(14, 22))

                    ps_id = ids.next("player_seasons")
                    data.player_seasons.append({
                        "id": ps_id, "player_id": player_id, "team_season_id": ts_id,
                        "role": role, "games_played": games_played,
                        "source": DataSource.LEAGUEPEDIA,
                        **_metrics_row(rng, offset),
                    })

                    pool = rng.choice(champ_ids, size=config.pro_pool_size, replace=False)
                    split = rng.multinomial(games_played, [1 / config.pro_pool_size] * config.pro_pool_size)
                    for champ_id, g in zip(pool.tolist(), split.tolist()):
                        if g == 0:
                            continue
                        data.player_champion_pool_pro.append({
                            "player_season_id": ps_id, "champion_id": int(champ_id),
                            "games": int(g), "wins": int(rng.integers(0, g + 1)),
                            "patch_range": None,
                        })

                    sq_id = ids.next("player_soloq_snapshots")
                    data.player_soloq_snapshots.append({
                        "id": sq_id, "player_id": player_id, "season_id": season_id,
                        "snapshot_date": dt.date(year, 2, 15), "server_region": code[:8],
                        "rank_tier": TIER_BY_ARCHETYPE[archetype],
                        "lp": int(rng.integers(0, 1500)), "source": DataSource.RIOT_API,
                    })
                    sq_pool_size = min(config.pro_pool_size + config.soloq_pool_extra, config.champions)
                    for champ_id in rng.choice(champ_ids, size=sq_pool_size, replace=False).tolist():
                        gg = int(rng.integers(5, 80))
                        data.player_champion_pool_soloq.append({
                            "player_soloq_snapshot_id": sq_id, "champion_id": int(champ_id),
                            "games": gg, "wins": int(rng.integers(0, gg + 1)),
                            "mastery_points": int(rng.integers(1000, 500000)),
                        })

    return data
