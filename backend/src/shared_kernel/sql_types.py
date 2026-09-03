"""Objetos de tipo ENUM PostgreSQL compartilhados entre models.

Um único objeto por tipo, ligado a Base.metadata — evita CREATE TYPE
duplicado quando várias tabelas referenciam o mesmo ENUM.
"""
from sqlalchemy import Enum as SAEnum

from src.shared_kernel.database import Base
from src.shared_kernel.value_objects import (
    ChampionClass,
    DataSource,
    MatchFormat,
    Role,
    Side,
)

role_enum = SAEnum(Role, name="role_type", metadata=Base.metadata)
data_source_enum = SAEnum(DataSource, name="data_source", metadata=Base.metadata)
match_format_enum = SAEnum(MatchFormat, name="match_format", metadata=Base.metadata)
side_enum = SAEnum(Side, name="side_type", metadata=Base.metadata)
champion_class_enum = SAEnum(ChampionClass, name="champion_class", metadata=Base.metadata)
