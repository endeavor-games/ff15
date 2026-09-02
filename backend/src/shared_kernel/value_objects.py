"""Tipos compartilhados entre bounded contexts do FF15."""
from enum import Enum


class Role(str, Enum):
    """As 5 roles de LoL. Espelha o ENUM role_type do schema PostgreSQL."""
    TOP = "TOP"
    JUNGLE = "JUNGLE"
    MID = "MID"
    ADC = "ADC"
    SUPPORT = "SUPPORT"


class Phase(str, Enum):
    """As 3 fases da simulação de partida."""
    LANING = "LANING"
    OBJECTIVES = "OBJECTIVES"
    TEAMFIGHT = "TEAMFIGHT"


class DataSource(str, Enum):
    """Origem de um dado ingerido — usado pra rastreabilidade/atribuição."""
    LEAGUEPEDIA = "LEAGUEPEDIA"
    ORACLES_ELIXIR = "ORACLES_ELIXIR"
    RIOT_API = "RIOT_API"
    MANUAL = "MANUAL"


class MatchFormat(str, Enum):
    """Espelha o ENUM match_format do schema."""
    BO1 = "BO1"
    BO3 = "BO3"
    BO5 = "BO5"


class Side(str, Enum):
    """Espelha o ENUM side_type do schema."""
    BLUE = "BLUE"
    RED = "RED"


class ChampionClass(str, Enum):
    """Espelha o ENUM champion_class do schema."""
    TANK = "TANK"
    FIGHTER = "FIGHTER"
    ASSASSIN = "ASSASSIN"
    MAGE = "MAGE"
    MARKSMAN = "MARKSMAN"
    SUPPORT = "SUPPORT"
