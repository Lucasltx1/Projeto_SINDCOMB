"""Testes de identificação de tribunal pelo número CNJ."""

import unittest

from app.modulos.processos.numero_cnj import alias_datajud_por_numero


class TestAliasDataJudPorNumero(unittest.TestCase):
    def test_numero_do_stf_identifica_alias_stf(self):
        self.assertEqual(
            alias_datajud_por_numero("0165738-43.2026.1.00.0000"),
            "stf",
        )


if __name__ == "__main__":
    unittest.main()