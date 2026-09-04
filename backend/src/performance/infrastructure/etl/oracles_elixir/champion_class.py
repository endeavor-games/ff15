"""Mapa nome de campeão -> classe primária. A Oracle's Elixir não traz classe.
Ninguém lê champions.primary_class hoje (ver TD-26); o mapa está incompleto de
propósito e campeões fora dele caem em DEFAULT_CLASS.
"""
from __future__ import annotations

from src.shared_kernel.value_objects import ChampionClass

_C = ChampionClass

DEFAULT_CLASS: ChampionClass = _C.FIGHTER

CHAMPION_CLASS: dict[str, ChampionClass] = {
    # marksmen
    "Aphelios": _C.MARKSMAN, "Ashe": _C.MARKSMAN, "Caitlyn": _C.MARKSMAN,
    "Draven": _C.MARKSMAN, "Ezreal": _C.MARKSMAN, "Jinx": _C.MARKSMAN,
    "Kai'Sa": _C.MARKSMAN, "Kalista": _C.MARKSMAN, "Lucian": _C.MARKSMAN,
    "Miss Fortune": _C.MARKSMAN, "Varus": _C.MARKSMAN, "Xayah": _C.MARKSMAN,
    "Zeri": _C.MARKSMAN, "Jhin": _C.MARKSMAN, "Sivir": _C.MARKSMAN,
    # mages
    "Ahri": _C.MAGE, "Anivia": _C.MAGE, "Azir": _C.MAGE, "Cassiopeia": _C.MAGE,
    "Orianna": _C.MAGE, "Syndra": _C.MAGE, "Viktor": _C.MAGE, "Xerath": _C.MAGE,
    "Zoe": _C.MAGE, "Taliyah": _C.MAGE, "Ryze": _C.MAGE, "Lissandra": _C.MAGE,
    "Karma": _C.MAGE, "Neeko": _C.MAGE,
    # assassins
    "Akali": _C.ASSASSIN, "Zed": _C.ASSASSIN, "Talon": _C.ASSASSIN,
    "Qiyana": _C.ASSASSIN, "Katarina": _C.ASSASSIN, "LeBlanc": _C.ASSASSIN,
    "Nocturne": _C.ASSASSIN, "Rengar": _C.ASSASSIN, "Kha'Zix": _C.ASSASSIN,
    # tanks
    "Ornn": _C.TANK, "Sion": _C.TANK, "Malphite": _C.TANK, "Sejuani": _C.TANK,
    "Zac": _C.TANK, "Maokai": _C.TANK, "Nautilus": _C.TANK, "Leona": _C.TANK,
    "Braum": _C.TANK, "Poppy": _C.TANK, "Shen": _C.TANK, "Tahm Kench": _C.TANK,
    # fighters
    "Aatrox": _C.FIGHTER, "Camille": _C.FIGHTER, "Fiora": _C.FIGHTER,
    "Gnar": _C.FIGHTER, "Jax": _C.FIGHTER, "Jayce": _C.FIGHTER,
    "Renekton": _C.FIGHTER, "Gragas": _C.FIGHTER, "Vi": _C.FIGHTER,
    "Wukong": _C.FIGHTER, "Lee Sin": _C.FIGHTER, "Viego": _C.FIGHTER,
    "Graves": _C.FIGHTER, "Trundle": _C.FIGHTER, "Gwen": _C.FIGHTER,
    "K'Sante": _C.TANK,
    # supports (enchanters / utility)
    "Lulu": _C.SUPPORT, "Nami": _C.SUPPORT, "Soraka": _C.SUPPORT,
    "Yuumi": _C.SUPPORT, "Renata Glasc": _C.SUPPORT, "Milio": _C.SUPPORT,
    "Rakan": _C.SUPPORT, "Thresh": _C.SUPPORT, "Pyke": _C.SUPPORT,
    "Blitzcrank": _C.SUPPORT, "Rell": _C.SUPPORT, "Alistar": _C.SUPPORT,
}


def get_class(name: str) -> ChampionClass:
    return CHAMPION_CLASS.get(name, DEFAULT_CLASS)
