"""Integração de arquivamento e auditoria com PostgreSQL efêmero do CI.

Usa a conexão configurada em SINDCOMB_TEST_POSTGRES_URL (somente CI/testes).
Cada teste executa numa transação externa revertida no tearDown, inclusive
quando os serviços executam session.commit() internamente.
"""
import os
import unittest
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.modulos.processos import router as processos_router
from app.modulos.processos.auth import UsuarioAtual
from app.modulos.processos.models import (
    AuditoriaDB,
    JuridicoDB,
    PermissaoProcessoDB,
    ProcessoDB,
    UsuarioDB,
)
from app.modulos.processos.repository import listar


POSTGRES_URL = os.getenv("SINDCOMB_TEST_POSTGRES_URL")


@unittest.skipUnless(
    POSTGRES_URL, "Requer SINDCOMB_TEST_POSTGRES_URL com PostgreSQL efêmero do CI."
)
class TestAuditoriaArquivamentoPostgreSQL(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = create_engine(POSTGRES_URL)

    @classmethod
    def tearDownClass(cls):
        cls.engine.dispose()

    def setUp(self):
        self.connection = self.engine.connect()
        self.transacao = self.connection.begin()
        self.sessao = Session(
            bind=self.connection,
            join_transaction_mode="create_savepoint",
            expire_on_commit=False,
        )
        self.addCleanup(self._reverter)

        sufixo = uuid4().hex[:12]
        numero_cnj = f"{int(sufixo[:8], 16) % 10_000_000:07d}-00.2026.8.19.0001"
        usuario = UsuarioDB(
            nome="Advogado de teste integrado",
            username=f"issue26.{sufixo}",
            email=f"issue26.{sufixo}@example.test",
            senha="hash-ficticio-sem-login",
            ativo=True,
            primeiro_acesso=False,
            email_verificado=True,
        )
        self.sessao.add(usuario)
        self.sessao.flush()
        self.sessao.add(JuridicoDB(id_usuario=usuario.id_usuario, oab=f"T-{sufixo}"))
        self.processo = ProcessoDB(
            numero_processo=numero_cnj,
            tribunal="Tribunal de teste",
            status="encerrado",
            dados_json={
                "numero": numero_cnj,
                "tribunal": "Tribunal de teste",
                "partes": [],
                "advogados": [],
            },
            triagem_json={
                "relevancia": "revisar",
                "justificativa": "Teste de integração.",
                "confianca": 0.5,
                "evidencias": [],
            },
            criado_por=str(usuario.id_usuario),
        )
        self.sessao.add(self.processo)
        self.sessao.flush()
        self.sessao.add(
            PermissaoProcessoDB(
                id_usuario=usuario.id_usuario,
                id_processo=self.processo.id_processo,
                nivel_acesso="edicao",
            )
        )
        self.sessao.commit()
        self.usuario = UsuarioAtual(
            id=str(usuario.id_usuario),
            nome=usuario.nome,
            username=usuario.username,
            email=usuario.email,
            papel="advogado",
            primeiro_acesso=False,
        )

    def _reverter(self):
        self.sessao.close()
        self.transacao.rollback()
        self.connection.close()

    def _auditorias(self):
        return self.sessao.scalars(
            select(AuditoriaDB).where(
                AuditoriaDB.id_processo == self.processo.id_processo
            )
        ).all()

    def test_arquivamento_desarquivamento_e_trilha_persistida(self):
        identificador = self.processo.id_processo
        arquivado = processos_router.arquivar_processo(
            identificador, self.usuario, self.sessao
        )
        self.assertTrue(arquivado.arquivado)
        self.assertNotIn(
            str(identificador), [p.id for p in listar(self.sessao)]
        )
        self.assertIn(
            str(identificador),
            [p.id for p in listar(self.sessao, arquivado=True)],
        )
        self.assertEqual(
            [(e.tipo_operacao, e.id_usuario) for e in self._auditorias()],
            [("processo_arquivado", int(self.usuario.id))],
        )

        reativado = processos_router.desarquivar_processo(
            identificador, self.usuario, self.sessao
        )
        self.assertFalse(reativado.arquivado)
        self.assertEqual(
            [e.tipo_operacao for e in self._auditorias()],
            ["processo_arquivado", "processo_desarquivado"],
        )
        self.assertFalse(
            self.sessao.get(ProcessoDB, identificador).arquivado
        )

    def test_arquivado_bloqueia_edicao_sem_gerar_auditoria_extra(self):
        identificador = self.processo.id_processo
        processos_router.arquivar_processo(
            identificador, self.usuario, self.sessao
        )
        from app.modulos.processos.schemas import AlteracaoStatus
        with self.assertRaises(HTTPException) as erro:
            processos_router.alterar_status(
                str(identificador),
                AlteracaoStatus(status="suspenso"),
                self.usuario,
                self.sessao,
            )
        self.assertEqual(erro.exception.status_code, 409)
        self.assertEqual(
            [e.tipo_operacao for e in self._auditorias()],
            ["processo_arquivado"],
        )
        self.assertEqual(
            self.sessao.get(ProcessoDB, identificador).status,
            "encerrado",
        )


if __name__ == "__main__":
    unittest.main()
