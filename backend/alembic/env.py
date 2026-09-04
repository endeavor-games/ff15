"""Ambiente Alembic — metadata vem dos models; URL vem de Settings."""
from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from src.shared_kernel.config import get_settings
from src.shared_kernel.database import Base

# Importar todos os módulos de models registra as tabelas em Base.metadata.
import src.roster.domain.entities  # noqa: F401,E402
import src.performance.domain.entities  # noqa: F401,E402
import src.competition.domain.entities  # noqa: F401,E402
import src.rating.domain.entities  # noqa: F401,E402
import src.shared_kernel.identity  # noqa: F401,E402
import src.manager.domain.entities  # noqa: F401,E402

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

config.set_main_option("sqlalchemy.url", get_settings().database_url)
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
        compare_type=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
