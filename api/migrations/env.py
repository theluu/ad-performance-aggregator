from alembic import context

from api.db import Base, make_engine
from api.models import Run  # noqa: F401 - registers the table on Base.metadata
from api.settings import Settings

target_metadata = Base.metadata


def run_migrations_online() -> None:
    engine = make_engine(Settings().database_url)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


run_migrations_online()
