"""Cria contas e um processo fictícios para a suíte Playwright integrada."""

from sqlalchemy import select

from app.modulos.processos.models import (
    JuridicoDB,
    PermissaoProcessoDB,
    ProcessoDB,
    UsuarioDB,
)
from app.modulos.processos.repository import adicionar
from app.modulos.processos.schemas import ProcessoCandidato, ProcessoRegistro, ResultadoTriagem
from app.modulos.processos.security import hash_password
from app.nucleo.database import SessionLocal

SENHA_INICIAL = "SenhaE2E-Forte-2026!"
NUMERO_PROCESSO = "0000001-00.2026.8.19.0001"


def obter_ou_criar_usuario(
    sessao, *, nome: str, usuario: str, email: str, oab: str | None = None
) -> UsuarioDB:
    conta = sessao.scalar(select(UsuarioDB).where(UsuarioDB.username == usuario))
    if conta is None:
        conta = UsuarioDB(
            nome=nome,
            username=usuario,
            email=email,
            senha=hash_password(SENHA_INICIAL),
            primeiro_acesso=False,
            ativo=True,
            email_verificado=True,
        )
        sessao.add(conta)
        sessao.flush()
    else:
        conta.nome = nome
        conta.email = email
        conta.senha = hash_password(SENHA_INICIAL)
        conta.primeiro_acesso = False
        conta.ativo = True
        conta.email_verificado = True

    if oab is not None and sessao.get(JuridicoDB, conta.id_usuario) is None:
        sessao.add(JuridicoDB(id_usuario=conta.id_usuario, oab=oab))
    return conta


def preparar_dados() -> None:
    with SessionLocal() as sessao:
        advogado_a = obter_ou_criar_usuario(
            sessao,
            nome="Advogada Playwright A",
            usuario="e2e-advogado-a",
            email="e2e-advogado-a@example.test",
            oab="E2E-A",
        )
        obter_ou_criar_usuario(
            sessao,
            nome="Advogado Playwright B",
            usuario="e2e-advogado-b",
            email="e2e-advogado-b@example.test",
            oab="E2E-B",
        )
        obter_ou_criar_usuario(
            sessao,
            nome="Conta Recuperação Playwright",
            usuario="e2e-recuperacao",
            email="e2e-recuperacao@example.test",
        )
        sessao.flush()

        processo = sessao.scalar(
            select(ProcessoDB).where(ProcessoDB.numero_processo == NUMERO_PROCESSO)
        )
        if processo is None:
            registro = adicionar(
                sessao,
                ProcessoRegistro(
                    id="",
                    dados=ProcessoCandidato(
                        numero=NUMERO_PROCESSO,
                        tribunal="TJRJ",
                        assunto="Processo fictício para teste de regressão",
                    ),
                    triagem=ResultadoTriagem(
                        relevancia="revisar",
                        justificativa="Registro isolado criado pela suíte automatizada.",
                        confianca=1,
                    ),
                    criado_por=str(advogado_a.id_usuario),
                ),
                commit=False,
            )
            processo_id = int(registro.id)
        else:
            processo_id = processo.id_processo
            permissao = sessao.scalar(
                select(PermissaoProcessoDB).where(
                    PermissaoProcessoDB.id_usuario == advogado_a.id_usuario,
                    PermissaoProcessoDB.id_processo == processo_id,
                )
            )
            if permissao is None:
                sessao.add(
                    PermissaoProcessoDB(
                        id_usuario=advogado_a.id_usuario,
                        id_processo=processo_id,
                        nivel_acesso="edicao",
                    )
                )

        sessao.commit()
        print(f"Dados Playwright preparados para o processo {processo_id}.")


if __name__ == "__main__":
    preparar_dados()
