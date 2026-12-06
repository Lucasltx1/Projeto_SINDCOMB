from alembic import context

from app.nucleo.database import engine


if context.is_offline_mode():
    raise RuntimeError("As migrações do SINDCOMB precisam de uma conexão PostgreSQL.")

with engine.begin() as connection:
    if connection.dialect.name != "postgresql":
        raise RuntimeError("As migrações do SINDCOMB requerem PostgreSQL.")
    # Serializa upgrades concorrentes antes mesmo de criar a tabela alembic_version.
    connection.exec_driver_sql("SELECT pg_advisory_xact_lock(583902471505)")
    context.configure(connection=connection)
    with context.begin_transaction():
        context.run_migrations()
