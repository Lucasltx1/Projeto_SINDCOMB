"""Cobertura complementar dos módulos do SINDCOMB (issue #26).

Exercita funções de rota e persistência isoladamente sobre SQLite em memória.
Não representa testes HTTP ponta a ponta com PostgreSQL ou entrega de e-mails.
"""
import unittest
from datetime import date, timedelta
from unittest.mock import patch

from fastapi import HTTPException
from sqlalchemy import BigInteger, create_engine, select
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.modulos.processos import (
    documentos_router,
    notificacoes_router,
    peticoes_router,
    prazos_router,
    router as processos_router,
)
from app.modulos.processos.auth import UsuarioAtual
from app.modulos.processos.models import (
    AuditoriaDB,
    Base,
    DocumentoDB,
    JuridicoDB,
    NotificacaoInternaDB,
    PermissaoProcessoDB,
    PeticaoDB,
    PrazoDB,
    ProcessoDB,
    UsuarioDB,
    VersaoPeticaoDB,
)
from app.modulos.processos.recursos_schemas import (
    PeticaoCriacao,
    PeticaoAtualizacao,
    PrazoCriacao,
    PrazoAtualizacao,
)
from app.modulos.processos.schemas import AlteracaoStatus


@compiles(BigInteger, "sqlite")
def _bigint_sqlite(_tipo, _compilador, **_kw):
    return "INTEGER"


class TestModulosMvpIssue26(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite+pysqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(self.engine)
        self.sessao = sessionmaker(
            bind=self.engine, autoflush=False, expire_on_commit=False
        )()
        self.usuarios = {}
        for uid in (1, 2):
            self.sessao.add(
                UsuarioDB(
                    id_usuario=uid,
                    nome=f"Advogado Teste {uid}",
                    username=f"advogado.mvp.{uid}",
                    email=f"mvp{uid}@example.test",
                    senha="senha-ficticia-nao-usada",
                    ativo=True,
                    primeiro_acesso=False,
                    email_verificado=True,
                )
            )
            self.sessao.add(JuridicoDB(id_usuario=uid, oab=f"OAB-TESTE-{uid}"))
            self.usuarios[uid] = UsuarioAtual(
                id=str(uid),
                nome=f"Advogado Teste {uid}",
                username=f"advogado.mvp.{uid}",
                email=f"mvp{uid}@example.test",
                papel="advogado",
                primeiro_acesso=False,
            )
        self.sessao.add(
            ProcessoDB(
                id_processo=10,
                numero_processo="0000001-00.2026.8.19.0001",
                tribunal="TJRJ",
                tribunal_alias="tjrj",
                status="novo",
                arquivado=False,
                dados_json={
                    "numero": "0000001-00.2026.8.19.0001",
                    "tribunal": "TJRJ",
                    "partes": [],
                    "advogados": [],
                },
                triagem_json={
                    "relevancia": "revisar",
                    "justificativa": "Exemplo fictício para testes.",
                    "confianca": 0.8,
                    "evidencias": [],
                },
                criado_por="1",
            )
        )
        self.sessao.add(
            PermissaoProcessoDB(
                id_usuario=1, id_processo=10, nivel_acesso="edicao"
            )
        )
        self.sessao.commit()

    def tearDown(self):
        self.sessao.close()
        Base.metadata.drop_all(self.engine)
        self.engine.dispose()

    def _auditorias(self, operacao):
        return self.sessao.scalars(
            select(AuditoriaDB).where(AuditoriaDB.tipo_operacao == operacao)
        ).all()

    def test_peticao_cria_rascunho_versao_e_auditoria(self):
        entrada = PeticaoCriacao(
            tipo="Manifestação",
            nome="Manifestação fictícia",
            conteudo="Texto de teste sem dados reais.",
        )
        resultado = peticoes_router.criar_peticao(
            10, entrada, self.usuarios[1], self.sessao
        )
        self.assertEqual(resultado.status, "rascunho")
        self.assertEqual(resultado.versao_atual, 1)
        versao = self.sessao.scalar(
            select(VersaoPeticaoDB).where(
                VersaoPeticaoDB.id_peticao == resultado.id_peticao
            )
        )
        self.assertEqual(versao.conteudo, "Texto de teste sem dados reais.")
        self.assertEqual(len(self._auditorias("criacao_peticao")), 1)

    def test_peticao_impede_criacao_sem_permissao(self):
        entrada = PeticaoCriacao(tipo="Manifestação", conteudo="Teste")
        with self.assertRaises(HTTPException) as erro:
            peticoes_router.criar_peticao(
                10, entrada, self.usuarios[2], self.sessao
            )
        self.assertEqual(erro.exception.status_code, 404)
        self.assertEqual(self.sessao.query(PeticaoDB).count(), 0)

    def test_peticao_atualizacao_preserva_historico_de_versoes(self):
        criada = peticoes_router.criar_peticao(
            10,
            PeticaoCriacao(tipo="Manifestação", conteudo="Versão inicial"),
            self.usuarios[1],
            self.sessao,
        )
        atualizada = peticoes_router.atualizar_peticao(
            criada.id_peticao,
            PeticaoAtualizacao(conteudo="Nova versão fictícia"),
            self.usuarios[1],
            self.sessao,
        )
        versoes = self.sessao.scalars(
            select(VersaoPeticaoDB)
            .where(VersaoPeticaoDB.id_peticao == criada.id_peticao)
            .order_by(VersaoPeticaoDB.numero_versao)
        ).all()
        self.assertEqual(atualizada.versao_atual, 2)
        self.assertEqual(
            [v.conteudo for v in versoes],
            ["Versão inicial", "Nova versão fictícia"],
        )

    def test_prazo_cria_atualiza_e_audita(self):
        inicio = date.today()
        criado = prazos_router.criar_prazo(
            10,
            PrazoCriacao(
                descricao="Prazo fictício",
                data_inicio=inicio,
                data_vencimento=inicio + timedelta(days=5),
            ),
            self.usuarios[1],
            self.sessao,
        )
        atualizado = prazos_router.atualizar_prazo(
            criado.id_prazo,
            PrazoAtualizacao(descricao="Prazo revisado", status="concluido"),
            self.usuarios[1],
            self.sessao,
        )
        self.assertEqual(criado.status, "pendente")
        self.assertEqual(atualizado.descricao, "Prazo revisado")
        self.assertEqual(atualizado.status, "concluido")
        self.assertEqual(
            self.sessao.get(PrazoDB, criado.id_prazo).status, "concluido"
        )
        self.assertEqual(len(self._auditorias("criacao_prazo")), 1)

    def test_prazo_nao_permite_criacao_sem_permissao(self):
        with self.assertRaises(HTTPException) as erro:
            prazos_router.criar_prazo(
                10,
                PrazoCriacao(
                    descricao="Não autorizado",
                    data_vencimento=date.today() + timedelta(days=1),
                ),
                self.usuarios[2],
                self.sessao,
            )
        self.assertEqual(erro.exception.status_code, 404)
        self.assertEqual(self.sessao.query(PrazoDB).count(), 0)

    def test_documentos_lista_somente_para_advogado_autorizado(self):
        self.sessao.add(
            DocumentoDB(
                id_documento=41,
                id_processo=10,
                id_usuario=1,
                nome="arquivo-ficticio.pdf",
                tipo="application/pdf",
                local_armazenamento="10/arquivo-ficticio.pdf",
                tamanho=12,
            )
        )
        self.sessao.commit()
        visiveis = documentos_router.listar_documentos(
            10, self.usuarios[1], self.sessao
        )
        self.assertEqual([doc.id_documento for doc in visiveis], [41])
        with self.assertRaises(HTTPException) as erro:
            documentos_router.listar_documentos(
                10, self.usuarios[2], self.sessao
            )
        self.assertEqual(erro.exception.status_code, 404)

    def test_documento_inexistente_nao_pode_ser_excluido(self):
        with self.assertRaises(HTTPException) as erro:
            documentos_router.excluir_documento(
                999, self.usuarios[1], self.sessao
            )
        self.assertEqual(erro.exception.status_code, 404)

    def test_notificacao_pode_ser_lida_sem_repetir_operacao(self):
        self.sessao.add(
            NotificacaoInternaDB(
                id_notificacao=31,
                id_usuario=1,
                id_processo=10,
                categoria="movimentacao_processual",
                titulo="Aviso fictício",
                mensagem="Mensagem fictícia.",
            )
        )
        self.sessao.commit()
        primeira = notificacoes_router.marcar_como_lida(
            31, self.usuarios[1], self.sessao
        )
        instante = primeira.lida_em
        segunda = notificacoes_router.marcar_como_lida(
            31, self.usuarios[1], self.sessao
        )
        self.assertIsNotNone(instante)
        self.assertEqual(segunda.lida_em, instante)

    def test_notificacao_de_outro_usuario_nao_pode_ser_lida(self):
        self.sessao.add(
            NotificacaoInternaDB(
                id_notificacao=32,
                id_usuario=1,
                id_processo=10,
                categoria="prazo",
                titulo="Aviso restrito",
                mensagem="Exemplo.",
            )
        )
        self.sessao.commit()
        with self.assertRaises(HTTPException) as erro:
            notificacoes_router.marcar_como_lida(
                32, self.usuarios[2], self.sessao
            )
        self.assertEqual(erro.exception.status_code, 404)
        self.assertIsNone(
            self.sessao.get(NotificacaoInternaDB, 32).lida_em
        )

    def test_arquivamento_gera_auditoria_e_restringe_edicao(self):
        with patch.object(processos_router, "_notificar"):
            processos_router.alterar_status(
                "10",
                AlteracaoStatus(status="encerrado"),
                self.usuarios[1],
                self.sessao,
            )
        arquivado = processos_router.arquivar_processo(
            10, self.usuarios[1], self.sessao
        )
        self.assertTrue(arquivado.arquivado)
        self.assertEqual(len(self._auditorias("processo_arquivado")), 1)
        with self.assertRaises(HTTPException) as erro:
            processos_router.alterar_status(
                "10",
                AlteracaoStatus(status="suspenso"),
                self.usuarios[1],
                self.sessao,
            )
        self.assertEqual(erro.exception.status_code, 409)


if __name__ == "__main__":
    unittest.main()
