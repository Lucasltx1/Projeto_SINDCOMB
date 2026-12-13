"""Testes isolados, sem servidor MongoDB, usando colecao em memoria."""
import unittest

import mongomock

from crud_mongodb import (
    atualizar,
    buscar_movimentacao,
    carregar_exemplos,
    consultar,
    demonstrar,
    excluir,
    inserir,
)


class TestCRUDMongoDB(unittest.TestCase):
    def setUp(self):
        self.colecao = mongomock.MongoClient().sindcomb_apd4.historico_processos
        self.documento = carregar_exemplos()[0]
        self.numero = self.documento["numero_processo"]

    def test_create_read_search_update_delete(self):
        self.assertEqual(inserir(self.colecao, self.documento), self.documento["_id"])
        self.assertEqual(consultar(self.colecao, self.numero)["status"], "ativo")
        self.assertEqual(len(buscar_movimentacao(self.colecao, "despacho")), 1)

        novo = {
            "data_hora": "2026-11-23T14:00:00Z",
            "descricao": "Movimentacao de teste",
            "tipo_evento": "atualizacao",
            "origem": "manual",
        }
        self.assertEqual(atualizar(self.colecao, self.numero, "em_acompanhamento", novo), 1)
        atualizado = consultar(self.colecao, self.numero)
        self.assertEqual(atualizado["status"], "em_acompanhamento")
        self.assertEqual(len(atualizado["movimentacoes"]), 3)
        self.assertEqual(excluir(self.colecao, self.numero), 1)
        self.assertIsNone(consultar(self.colecao, self.numero))

    def test_demonstracao_completa(self):
        demonstrar(self.colecao)
        self.assertIsNone(consultar(self.colecao, self.numero))

    def test_nao_altera_outros_documentos(self):
        outro = carregar_exemplos()[1]
        inserir(self.colecao, outro)
        demonstrar(self.colecao)
        self.assertEqual(consultar(self.colecao, outro["numero_processo"])["_id"], outro["_id"])

    def test_nao_sobrescreve_documento_preexistente(self):
        inserir(self.colecao, self.documento)
        with self.assertRaisesRegex(RuntimeError, "ja existe"):
            demonstrar(self.colecao)
        self.assertIsNotNone(consultar(self.colecao, self.numero))


if __name__ == "__main__":
    unittest.main()
