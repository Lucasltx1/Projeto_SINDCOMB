"""Integração do inventário com PostgreSQL efêmero da CI, sem escrita."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from sqlalchemy import create_engine, select, text

from app.modulos.processos.inventario_anexos import inventariar_anexos
from app.modulos.processos.models import DocumentoDB


POSTGRES_URL = os.getenv("SINDCOMB_TEST_POSTGRES_URL")


@unittest.skipUnless(POSTGRES_URL, "PostgreSQL efêmero disponível somente na CI integrada.")
class TestInventarioPostgreSQLIssue57(unittest.TestCase):
    def test_consulta_metadados_readonly_e_cruzamento_em_storage_descartavel(self):
        engine = create_engine(POSTGRES_URL)
        try:
            with engine.connect() as connection:
                connection.exec_driver_sql("SET TRANSACTION READ ONLY")
                self.assertEqual(
                    connection.scalar(text("SHOW transaction_read_only")), "on"
                )
                registros = [
                    {
                        "id_documento": identificador,
                        "id_usuario": usuario_id,
                        "local_armazenamento": caminho,
                    }
                    for identificador, usuario_id, caminho in connection.execute(
                        select(
                            DocumentoDB.id_documento,
                            DocumentoDB.id_usuario,
                            DocumentoDB.local_armazenamento,
                        ).order_by(DocumentoDB.id_documento)
                    )
                ]
                connection.rollback()
            with TemporaryDirectory() as temp:
                resultado = inventariar_anexos(Path(temp), registros)
                self.assertEqual(resultado["registros_documento"], len(registros))
                self.assertTrue(resultado["somente_leitura"])
                self.assertEqual(resultado["arquivos_regulares_encontrados"], 0)
                self.assertEqual(resultado["arquivos_orfaos_quantidade"], 0)
        finally:
            engine.dispose()
