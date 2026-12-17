"""Ensaio fictício de inventário e cópia de anexos — sem volumes reais."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile, ZIP_DEFLATED

from app.modulos.processos.inventario_anexos import inventariar_anexos


class TestEnsaioAnexosBackupIssue57(unittest.TestCase):
    def test_inventario_e_copia_isolada_sem_perda_de_integridade(self):
        with TemporaryDirectory() as raiz_temp:
            raiz = Path(raiz_temp)
            origem = raiz / "origem"
            restaurado = raiz / "restaurado"
            origem.mkdir()
            restaurado.mkdir()
            (origem / "processos" / "57").mkdir(parents=True)
            existente = origem / "processos" / "57" / "anexo.pdf"
            existente.write_bytes(b"%PDF-1.4\nAnexo totalmente ficticio.\n")
            (origem / "orfao.txt").write_bytes(b"arquivo ficticio sem vinculo")
            registros = [
                {"id_documento": 5701, "id_usuario": 42, "local_armazenamento": "processos/57/anexo.pdf"},
                {"id_documento": 5702, "id_usuario": None, "local_armazenamento": "processos/57/ausente.pdf"},
                {"id_documento": 5703, "id_usuario": 42, "local_armazenamento": "processos/57/anexo.pdf"},
            ]
            original = inventariar_anexos(origem, registros)
            self.assertEqual(original["arquivos_orfaos_quantidade"], 1)
            self.assertEqual(original["referencias_ausentes_ids"], [5702])
            self.assertEqual(original["referencias_duplicadas"], 1)

            # Cópia simulada separada, com entradas controladas pelo próprio teste.
            compactado = raiz / "backup-ficticio.zip"
            relativos = ["processos/57/anexo.pdf", "orfao.txt"]
            hashes = {
                rel: sha256((origem / rel).read_bytes()).hexdigest()
                for rel in relativos
            }
            with ZipFile(compactado, "w", compression=ZIP_DEFLATED) as z:
                for rel in relativos:
                    z.write(origem / rel, arcname=rel)
            with ZipFile(compactado) as z:
                self.assertEqual(sorted(z.namelist()), sorted(relativos))
                for rel in relativos:
                    destino = restaurado / rel
                    destino.parent.mkdir(parents=True, exist_ok=True)
                    destino.write_bytes(z.read(rel))
                    self.assertEqual(sha256(destino.read_bytes()).hexdigest(), hashes[rel])

            recuperado = inventariar_anexos(restaurado, registros)
            self.assertEqual(recuperado, original)
            self.assertTrue(existente.is_file())
            self.assertEqual(sha256(existente.read_bytes()).hexdigest(), hashes[relativos[0]])
            self.assertTrue(compactado.exists())
