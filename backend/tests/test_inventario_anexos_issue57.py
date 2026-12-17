"""Testes isolados do inventário somente leitura para a Issue #57."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from app.modulos.processos.inventario_anexos import inventariar_anexos


class TestInventarioAnexos(unittest.TestCase):
    def test_referencias_ausentes_orfaos_duplicados_e_sem_autoria(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "processos" / "10").mkdir(parents=True)
            valido = root / "processos" / "10" / "anexo.pdf"
            valido.write_bytes(b"documento ficticio")
            (root / "orfao.txt").write_text("arquivo ficticio")
            anterior = valido.read_bytes()
            registros = [
                {"id_documento": 1, "id_usuario": 2, "local_armazenamento": "processos/10/anexo.pdf"},
                {"id_documento": 2, "id_usuario": None, "local_armazenamento": "processos/10/ausente.pdf"},
                {"id_documento": 3, "id_usuario": 3, "local_armazenamento": "processos/10/anexo.pdf"},
                {"id_documento": 4, "id_usuario": 2, "local_armazenamento": "../segredo.txt"},
            ]
            resultado = inventariar_anexos(root, registros)
            self.assertEqual(resultado["registros_documento"], 4)
            self.assertEqual(resultado["arquivos_regulares_encontrados"], 2)
            self.assertEqual(resultado["referencias_ausentes_ids"], [2])
            self.assertEqual(resultado["caminhos_inseguros_ids"], [4])
            self.assertEqual(resultado["referencias_duplicadas"], 1)
            self.assertEqual(resultado["arquivos_orfaos_quantidade"], 1)
            self.assertEqual(resultado["registros_sem_autoria_quantidade"], 1)
            self.assertEqual(valido.read_bytes(), anterior)
            self.assertTrue((root / "orfao.txt").exists())

    def test_caminho_absoluto_e_travessia_sao_rejeitados(self):
        with TemporaryDirectory() as temp:
            registros = [
                {"id_documento": 9, "id_usuario": 1, "local_armazenamento": "/etc/passwd"},
                {"id_documento": 10, "id_usuario": 1, "local_armazenamento": "x/../y"},
                {"id_documento": 11, "id_usuario": 1, "local_armazenamento": "C:/Windows/arquivo"},
            ]
            resultado = inventariar_anexos(Path(temp), registros)
            self.assertEqual(resultado["caminhos_inseguros_ids"], [9, 10, 11])

    def test_diretorio_inexistente_e_recusado(self):
        with TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                inventariar_anexos(Path(temp) / "inexistente", [])
