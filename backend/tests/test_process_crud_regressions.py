"""Regressões de cadastro, consulta e atualização processual — issue #26.

Executa com SQLite em memória; não acessa serviços externos ou bancos reais.
A entrada de processos pela API ocorre via fila de triagem, e não por POST direto.
"""

import unittest
from unittest.mock import patch

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import BigInteger, create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.modulos.processos import router as processos_router
from app.modulos.processos.auth import UsuarioAtual
from app.modulos.processos.models import (
    AuditoriaDB,
    Base,
    JuridicoDB,
    PermissaoProcessoDB,
    ProcessoDB,
    TriagemProcessoJobDB,
    UsuarioDB,
)
from app.modulos.processos.repository import adicionar, obter, salvar
from app.modulos.processos.schemas import (
    AlteracaoStatus,
    ProcessoCandidato,
    ProcessoRegistro,
    ResultadoTriagem,
)


NUMERO = "0000001-00.2026.8.19.0001"
OUTRO_NUMERO = "0000002-00.2026.8.19.0001"


@compiles(BigInteger, "sqlite")
def _bigint_como_integer(_tipo, _compilador, **_kwargs):
    return "INTEGER"


class TestFluxosProcessuaisIssue26(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite+pysqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(
            bind=self.engine, autoflush=False, expire_on_commit=False
        )
        self.sessao = self.Session()
        self.usuarios = {}
        for identificador in (1, 2):
            self.sessao.add(
                UsuarioDB(
                    id_usuario=identificador,
                    nome=f"Advogado Fictício {identificador}",
                    username=f"teste.processos.{identificador}",
                    email=f"advogado{identificador}@example.test",
                    senha="hash-ficticio-para-testes-isolados",
                    ativo=True,
                    primeiro_acesso=False,
                    email_verificado=True,
                )
            )
            self.sessao.add(
                JuridicoDB(id_usuario=identificador, oab=f"TESTE-{identificador}")
            )
            self.usuarios[identificador] = UsuarioAtual(
                id=str(identificador),
                nome=f"Advogado Fictício {identificador}",
                username=f"teste.processos.{identificador}",
                email=f"advogado{identificador}@example.test",
                papel="advogado",
                primeiro_acesso=False,
            )
        self.sessao.commit()

    def tearDown(self):
        self.sessao.close()
        Base.metadata.drop_all(self.engine)
        self.engine.dispose()

    def _candidato(self, numero=NUMERO):
        return ProcessoCandidato(
            numero=numero,
            tribunal="TJRJ",
            tribunal_alias="tjrj",
            assunto="Caso fictício de regressão",
        )

    def _criar(self, numero=NUMERO, criador="1"):
        return adicionar(
            self.sessao,
            ProcessoRegistro(
                id="",
                dados=self._candidato(numero),
                triagem=ResultadoTriagem(
                    relevancia="revisar",
                    justificativa="Registro de teste isolado.",
                    confianca=0.75,
                ),
                criado_por=criador,
            ),
        )

    def test_criacao_persiste_dados_e_permissao_do_criador(self):
        processo = self._criar()
        persistido = self.sessao.get(ProcessoDB, int(processo.id))
        permissao = self.sessao.scalar(
            select(PermissaoProcessoDB).where(
                PermissaoProcessoDB.id_processo == int(processo.id),
                PermissaoProcessoDB.id_usuario == 1,
            )
        )

        self.assertEqual(processo.status, "novo")
        self.assertEqual(persistido.numero_processo, NUMERO)
        self.assertEqual(persistido.assunto, "Caso fictício de regressão")
        self.assertIsNotNone(permissao)
        self.assertEqual(permissao.nivel_acesso, "edicao")
        self.assertEqual(obter(self.sessao, processo.id).dados.numero, NUMERO)

    def test_lista_e_detalhe_aparecem_apenas_para_autorizado(self):
        processo = self._criar()
        visiveis = processos_router.listar_processos(
            None, False, self.usuarios[1], self.sessao
        )
        invisiveis = processos_router.listar_processos(
            None, False, self.usuarios[2], self.sessao
        )
        detalhe = processos_router.detalhar_processo(
            processo.id, self.usuarios[1], self.sessao
        )

        self.assertEqual([item.id for item in visiveis], [processo.id])
        self.assertEqual(invisiveis, [])
        self.assertEqual(detalhe.dados.numero, NUMERO)
        with self.assertRaises(HTTPException) as contexto:
            processos_router.detalhar_processo(
                processo.id, self.usuarios[2], self.sessao
            )
        self.assertEqual(contexto.exception.status_code, 404)

    def test_detalhe_inexistente_ou_id_invalido_retorna_404(self):
        for identificador in ("999", "id-invalido"):
            with self.subTest(identificador=identificador):
                with self.assertRaises(HTTPException) as contexto:
                    processos_router.detalhar_processo(
                        identificador, self.usuarios[1], self.sessao
                    )
                self.assertEqual(contexto.exception.status_code, 404)

    def test_atualizacao_de_status_persiste_e_registra_historico(self):
        processo = self._criar()
        with patch.object(processos_router, "_notificar") as notificar:
            atualizado = processos_router.alterar_status(
                processo.id,
                AlteracaoStatus(
                    status="em_acompanhamento",
                    observacao="Status ajustado no cenário fictício.",
                ),
                self.usuarios[1],
                self.sessao,
            )

        recuperado = obter(self.sessao, processo.id)
        self.assertEqual(atualizado.status, "em_acompanhamento")
        self.assertEqual(recuperado.status, "em_acompanhamento")
        self.assertEqual(len(recuperado.historico_status), 1)
        self.assertEqual(recuperado.historico_status[0].de, "novo")
        self.assertEqual(recuperado.historico_status[0].para, "em_acompanhamento")
        self.assertEqual(
            self.sessao.scalar(
                select(AuditoriaDB).where(
                    AuditoriaDB.id_processo == int(processo.id),
                    AuditoriaDB.tipo_operacao == "alteracao_status",
                )
            ).id_usuario,
            1,
        )
        notificar.assert_called_once()

    def test_status_inalterado_nao_duplica_historico_nem_notifica(self):
        processo = self._criar()
        with patch.object(processos_router, "_notificar") as notificar:
            retorno = processos_router.alterar_status(
                processo.id,
                AlteracaoStatus(status="novo"),
                self.usuarios[1],
                self.sessao,
            )
        self.assertEqual(retorno.status, "novo")
        self.assertEqual(obter(self.sessao, processo.id).historico_status, [])
        notificar.assert_not_called()

    def test_acesso_somente_leitura_impede_alteracao_de_status(self):
        processo = self._criar()
        permissao = self.sessao.scalar(
            select(PermissaoProcessoDB).where(
                PermissaoProcessoDB.id_processo == int(processo.id)
            )
        )
        permissao.nivel_acesso = "leitura"
        self.sessao.commit()
        with self.assertRaises(HTTPException) as contexto:
            processos_router.alterar_status(
                processo.id,
                AlteracaoStatus(status="suspenso"),
                self.usuarios[1],
                self.sessao,
            )
        self.assertEqual(contexto.exception.status_code, 403)
        self.assertEqual(obter(self.sessao, processo.id).status, "novo")

    def test_triagem_cadastra_job_pendente_e_restringe_consulta_ao_dono(self):
        resposta = processos_router.cadastrar_para_triagem(
            self._candidato(), self.usuarios[1], self.sessao
        )
        job = self.sessao.get(TriagemProcessoJobDB, resposta.id_triagem)
        self.assertEqual(resposta.status, "pendente")
        self.assertEqual(job.numero_processo, NUMERO)
        self.assertEqual(job.id_usuario, 1)
        self.assertEqual(
            processos_router.obter_status_triagem(
                resposta.id_triagem, self.usuarios[1], self.sessao
            ).status,
            "pendente",
        )
        with self.assertRaises(HTTPException) as contexto:
            processos_router.obter_status_triagem(
                resposta.id_triagem, self.usuarios[2], self.sessao
            )
        self.assertEqual(contexto.exception.status_code, 404)

    def test_triagem_rejeita_numero_sem_tribunal_suportado(self):
        candidato = self._candidato("0000001-00.2026.1.99.0001")
        with self.assertRaises(HTTPException) as contexto:
            processos_router.cadastrar_para_triagem(
                candidato, self.usuarios[1], self.sessao
            )
        self.assertEqual(contexto.exception.status_code, 422)
        self.assertEqual(self.sessao.query(TriagemProcessoJobDB).count(), 0)

    def test_numero_cnj_invalido_e_rejeitado_na_validacao(self):
        with self.assertRaises(ValidationError):
            self._candidato("1234")

    def test_numero_processual_duplicado_nao_substitui_original(self):
        original = self._criar()
        with self.assertRaises(IntegrityError):
            self._criar()
        self.sessao.rollback()
        self.assertEqual(self.sessao.query(ProcessoDB).count(), 1)
        self.assertEqual(obter(self.sessao, original.id).dados.numero, NUMERO)


if __name__ == "__main__":
    unittest.main()
