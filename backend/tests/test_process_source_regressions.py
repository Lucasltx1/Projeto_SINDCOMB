"""Regressões isoladas da consulta DataJud/DJEN para a issue #26.

Os provedores externos são simulados; não há chamadas de rede ou dados reais.
Execute: python -m unittest -v tests.test_process_source_regressions
"""

import unittest
from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch

import httpx

from app.modulos.processos import consulta_processual_service as consulta
from app.modulos.processos.djen_service import ResultadoConsultaDJEN
from app.modulos.processos.schemas import MovimentacaoPublica, ProcessoCandidato


NUMERO = "0101504-67.2026.5.01.0266"
NUMERO_SEM_MASCARA = "01015046720265010266"


def _erro_http(status: int) -> httpx.HTTPStatusError:
    requisicao = httpx.Request("POST", "https://api-publica.datajud.cnj.jus.br/api_publica_trt1/_search")
    resposta = httpx.Response(status, request=requisicao)
    return httpx.HTTPStatusError(
        f"DataJud retornou HTTP {status}", request=requisicao, response=resposta
    )


def _djen(processo=None, quantidade=0):
    return ResultadoConsultaDJEN(
        processo=processo,
        publicacoes_consultadas=quantidade,
        paginas_consultadas=1,
        limite_atingido=False,
    )


def _candidato(movimentacoes=None):
    return ProcessoCandidato(
        numero=NUMERO,
        tribunal="TRT1",
        tribunal_alias="trt1",
        assunto="Processo fictício para testes",
        ultima_movimentacao="Despacho publicado",
        movimentacoes_publicas=movimentacoes or [],
    )


class TestConsultaDeFontesRegressoes(unittest.IsolatedAsyncioTestCase):
    async def test_stf_nao_consulta_endpoint_inexistente_do_datajud(self):
        numero_stf = "0165738-43.2026.1.00.0000"
        with (
            patch.object(consulta, "buscar_datajud", new=AsyncMock()) as datajud,
            patch.object(
                consulta, "consultar_djen", new=AsyncMock(return_value=_djen())
            ) as djen,
        ):
            resultado = await consulta.consultar_por_numero(numero_stf, "stf")

        datajud.assert_not_awaited()
        djen.assert_awaited_once_with(numero_stf, "stf")
        self.assertEqual(resultado.fontes_consultadas, ("djen",))
        self.assertFalse(resultado.cobertura_consulta["datajud_disponivel"])

    async def test_429_e_djen_sem_publicacao_preservam_erro_original(self):
        erro = _erro_http(429)
        with (
            patch.object(consulta, "buscar_datajud", new=AsyncMock(side_effect=erro)),
            patch.object(consulta, "consultar_djen", new=AsyncMock(return_value=_djen())) as djen,
        ):
            with self.assertRaises(httpx.HTTPStatusError) as contexto:
                await consulta.consultar_por_numero(NUMERO, "trt1")
        self.assertIs(contexto.exception, erro)
        djen.assert_awaited_once_with(NUMERO, "trt1")

    async def test_429_e_djen_indisponivel_preservam_erro_original(self):
        erro = _erro_http(429)
        with (
            patch.object(consulta, "buscar_datajud", new=AsyncMock(side_effect=erro)),
            patch.object(
                consulta, "consultar_djen",
                new=AsyncMock(side_effect=httpx.ConnectError("DJEN indisponível")),
            ) as djen,
        ):
            with self.assertRaises(httpx.HTTPStatusError) as contexto:
                await consulta.consultar_por_numero(NUMERO, "trt1")
        self.assertIs(contexto.exception, erro)
        djen.assert_awaited_once()

    async def test_erro_permanente_do_datajud_nao_e_mascarado_por_djen(self):
        erro = _erro_http(401)
        with (
            patch.object(consulta, "buscar_datajud", new=AsyncMock(side_effect=erro)),
            patch.object(consulta, "consultar_djen", new=AsyncMock()) as djen,
        ):
            with self.assertRaises(httpx.HTTPStatusError) as contexto:
                await consulta.consultar_por_numero(NUMERO, "trt1")
        self.assertIs(contexto.exception, erro)
        djen.assert_not_awaited()

    async def test_ambas_fontes_sem_resultados_retorna_ausencia_sem_falha(self):
        with (
            patch.object(consulta, "buscar_datajud", new=AsyncMock(return_value=[])),
            patch.object(consulta, "consultar_djen", new=AsyncMock(return_value=_djen())) as djen,
        ):
            resultado = await consulta.consultar_por_numero(NUMERO, "trt1")
        self.assertIsNone(resultado.processo)
        self.assertIsNone(resultado.fonte)
        self.assertEqual(resultado.falhas_fontes, ())
        self.assertEqual(resultado.fontes_consultadas, ("datajud", "djen"))
        self.assertTrue(resultado.cobertura_consulta["datajud_disponivel"])
        self.assertEqual(resultado.cobertura_consulta["publicacoes_djen_consultadas"], 0)
        djen.assert_awaited_once()

    async def test_datajud_sem_processo_e_djen_com_publicacao_mantem_proveniencia(self):
        candidato = _candidato()
        with (
            patch.object(consulta, "buscar_datajud", new=AsyncMock(return_value=[])),
            patch.object(consulta, "consultar_djen", new=AsyncMock(return_value=_djen(candidato, 1))),
        ):
            resultado = await consulta.consultar_por_numero(NUMERO, "trt1")
        self.assertIsNotNone(resultado.processo)
        self.assertEqual(resultado.fonte, "djen")
        self.assertEqual(resultado.processo.origem_dados, "djen")
        self.assertTrue(resultado.cobertura_consulta["datajud_disponivel"])
        self.assertEqual(resultado.cobertura_consulta["publicacoes_djen_consultadas"], 1)

    async def test_timeout_datajud_e_djen_com_publicacao_usa_fallback(self):
        erro = httpx.ReadTimeout("DataJud demorou para responder")
        candidato = _candidato()
        with (
            patch.object(consulta, "buscar_datajud", new=AsyncMock(side_effect=erro)),
            patch.object(
                consulta,
                "consultar_djen",
                new=AsyncMock(return_value=_djen(candidato, 1)),
            ) as djen,
        ):
            resultado = await consulta.consultar_por_numero(NUMERO, "trt1")

        djen.assert_awaited_once_with(NUMERO, "trt1")
        self.assertIsNotNone(resultado.processo)
        self.assertEqual(resultado.fonte, "djen")
        self.assertEqual(resultado.processo.origem_dados, "djen")
        self.assertIn("datajud:ReadTimeout", resultado.falhas_fontes)
        self.assertFalse(resultado.cobertura_consulta["datajud_disponivel"])

    async def test_resultado_de_outro_processo_datajud_nao_e_atribuido_ao_alvo(self):
        resposta_outro_processo = {
            "numeroProcesso": "00000000000000000000",
            "movimentos": [],
        }
        with (
            patch.object(
                consulta, "buscar_datajud",
                new=AsyncMock(return_value=[resposta_outro_processo]),
            ),
            patch.object(consulta, "consultar_djen", new=AsyncMock(return_value=_djen())),
        ):
            resultado = await consulta.consultar_por_numero(NUMERO, "trt1")
        self.assertIsNone(resultado.processo)
        self.assertEqual(resultado.cobertura_consulta["resultados_datajud_consultados"], 1)

    async def test_movimentacoes_iguais_das_duas_fontes_nao_sao_duplicadas(self):
        data = datetime(2026, 2, 2, 10, 0, tzinfo=timezone.utc)
        evento_datajud = MovimentacaoPublica(
            texto="Despacho publicado", data_fonte=data, fonte_dados="datajud"
        )
        evento_djen = MovimentacaoPublica(
            texto="  despacho   PUBLICADO  ", data_fonte=data, fonte_dados="djen"
        )
        candidato_djen = _candidato([evento_djen])
        dado_datajud = {
            "numeroProcesso": NUMERO_SEM_MASCARA,
            "movimentos": [],
        }
        candidato_datajud = _candidato([evento_datajud])
        with (
            patch.object(consulta, "buscar_datajud", new=AsyncMock(return_value=[dado_datajud])),
            patch.object(
                consulta, "extrair_candidato_datajud", return_value=candidato_datajud
            ),
            patch.object(consulta, "consultar_djen", new=AsyncMock(return_value=_djen(candidato_djen, 1))),
        ):
            resultado = await consulta.consultar_por_numero(NUMERO, "trt1")
        self.assertEqual(resultado.fonte, "datajud")
        self.assertEqual(len(resultado.processo.movimentacoes_publicas), 1)
        self.assertEqual(resultado.processo.movimentacoes_publicas[0].fonte_dados, "datajud")


if __name__ == "__main__":
    unittest.main()
