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


    def test_storage_vazio_sem_registros(self):
        with TemporaryDirectory() as temp:
            resultado = inventariar_anexos(Path(temp), [])
            self.assertEqual(resultado["registros_documento"], 0)
            self.assertEqual(resultado["arquivos_orfaos_quantidade"], 0)
            self.assertEqual(resultado["referencias_ausentes_ids"], [])
            self.assertEqual(resultado["caminhos_inseguros_ids"], [])

    def test_nome_fora_do_padrao_e_caminho_vazio(self):
        with TemporaryDirectory() as temp:
            registros = [
                {"id_documento": 12, "id_usuario": 1, "local_armazenamento": ""},
                {"id_documento": 13, "id_usuario": 1, "local_armazenamento": "x//f.pdf"},
                {"id_documento": 14, "id_usuario": 1, "local_armazenamento": "x/./f.pdf"},
                {"id_documento": 15, "id_usuario": 1, "local_armazenamento": "x\\\\f.pdf"},
            ]
            resultado = inventariar_anexos(Path(temp), registros)
            self.assertEqual(resultado["caminhos_inseguros_ids"], [12, 13, 14, 15])

    def test_link_simbolico_e_ignorado_sem_atravessar_armazenamento(self):
        with TemporaryDirectory() as temp:
            raiz = Path(temp)
            storage = raiz / "storage"
            externo = raiz / "externo"
            storage.mkdir()
            externo.mkdir()
            (externo / "privado.txt").write_text("arquivo ficticio")
            try:
                (storage / "atalho").symlink_to(externo, target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("Sistema de arquivos não permite link simbólico.")
            registros = [
                {"id_documento": 16, "id_usuario": 1, "local_armazenamento": "atalho/privado.txt"}
            ]
            resultado = inventariar_anexos(storage, registros)
            self.assertEqual(resultado["caminhos_inseguros_ids"], [16])
            self.assertEqual(resultado["arquivos_regulares_encontrados"], 0)
            self.assertEqual(resultado["links_simbolicos_ignorados"], 1)
            self.assertEqual((externo / "privado.txt").read_text(), "arquivo ficticio")

    def test_relatorio_nao_divulga_caminhos_ou_conteudo(self):
        with TemporaryDirectory() as temp:
            raiz = Path(temp)
            conteudo = b"conteudo confidencial ficticio"
            (raiz / "documento-secreto.pdf").write_bytes(conteudo)
            resultado = inventariar_anexos(raiz, [
                {"id_documento": 17, "id_usuario": None, "local_armazenamento": "documento-secreto.pdf"}
            ])
            import json
            relatorio = json.dumps(resultado, ensure_ascii=False)
            self.assertNotIn("documento-secreto.pdf", relatorio)
            self.assertNotIn("conteudo confidencial", relatorio)
            self.assertEqual((raiz / "documento-secreto.pdf").read_bytes(), conteudo)

    def test_diretorio_inexistente_e_recusado(self):
        with TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                inventariar_anexos(Path(temp) / "inexistente", [])
