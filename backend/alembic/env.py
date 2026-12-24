from logging.config import fileConfig

from alembic import context

from app.infrastructure.database.connection import engine
from app.infrastructure.database.base import Base

import app.modules.identity_organization.infrastructure.persistence.models as _models
import app.modules.document_management.infrastructure.persistence.models as _document_models

config = context.config

if config.config_file_name:
    fileConfig(config.config_file_name)


target_metadata = Base.metadata


def run_migrations_offline():
    context.configure(
        url=engine.url.render_as_string(hide_password=False),
        target_metadata=target_metadata,
        literal_binds=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    with engine.connect() as connection:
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