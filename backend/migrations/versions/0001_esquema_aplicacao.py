"""Versiona as extensões da aplicação sobre o esquema original PostgreSQL."""

from pathlib import Path

from alembic import op
from sqlalchemy import inspect

revision = "0001_esquema_aplicacao"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    connection = op.get_bind()
    if not inspect(connection).has_table("usuario", schema="public"):
        raise RuntimeError("Aplique primeiro database/001_postgresql_schema.sql.")
    sql = Path(__file__).with_suffix(".sql").read_text(encoding="utf-8")
    # O arquivo contém um bloco DO com ponto e vírgula interno.
    with connection.connection.driver_connection.cursor() as cursor:
        cursor.execute(sql, prepare=False)


def downgrade() -> None:
    raise RuntimeError("Restaure o backup anterior ao upgrade para reverter esta revisão.")
