"""Execução persistente de consultas de triagem processual."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
import logging
import os

import httpx
from openai import APIConnectionError, APIError
from pydantic import ValidationError
from sqlalchemy import and_, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.nucleo.database import SessionLocal
from .consulta_processual_service import consultar_por_numero
from .models import PermissaoProcessoDB, TriagemProcessoJobDB
from .numero_cnj import alias_datajud_por_numero
from .recursos_acesso import registrar_auditoria
from .repository import (
    adicionar,
    conceder_acesso_edicao_se_ausente,
    obter_por_numero,
)
from .schemas import (
    HistoricoStatus,
    MovimentacaoPublica,
    MovimentacaoRegistro,
    ProcessoRegistro,
    ResultadoTriagem,
)
from .status_service import (
    classificar_interesse,
    interpretar_movimentacao_publica,
)

logger = logging.getLogger(__name__)

MENSAGEM_CONCLUIDA = (
    "Solicitação processada. Se o processo puder ser incluído no acompanhamento, "
    "ele aparecerá na sua lista."
)
MENSAGEM_PROCESSANDO = "A consulta do processo está em andamento."
MENSAGEM_FALHA = "Não foi possível concluir a consulta. Tente novamente mais tarde."


class ErroTriagem(RuntimeError):
    """Falha processual segura para exibição ao usuário."""


def _movimentacao_sem_ml(
    evento: MovimentacaoPublica, fonte_padrao: str
) -> MovimentacaoRegistro:
    fonte = evento.fonte_dados or fonte_padrao
    return MovimentacaoRegistro(
        texto=evento.texto,
        resumo=evento.texto,
        categoria="outro",
        requer_atencao=True,
        fonte_url=evento.fonte_url,
        fonte_dados=fonte,
        data_fonte=evento.data_fonte,
        registrada_por="DJEN/CNJ" if fonte == "djen" else "DataJud",
    )


async def executar_triagem(numero: str, usuario_id: int, sessao: Session) -> str:
    try:
        tribunal_alias = alias_datajud_por_numero(numero)
        consulta = await consultar_por_numero(numero, tribunal_alias)
    except RuntimeError as erro:
        raise ErroTriagem(str(erro)) from erro
    except httpx.HTTPStatusError as erro:
        logger.exception("Um provedor processual respondeu com erro ao consultar processo.")
        raise ErroTriagem(
            f"Um provedor de consulta não concluiu a busca (HTTP {erro.response.status_code})."
        ) from erro
    except httpx.HTTPError as erro:
        logger.exception("Falha de comunicação com os provedores processuais.")
        raise ErroTriagem("Não foi possível consultar os provedores agora.") from erro
    except ValueError as erro:
        logger.exception("Um provedor processual retornou dados inválidos.")
        raise ErroTriagem("Um provedor retornou dados processuais inválidos.") from erro

    if consulta.falhas_fontes:
        logger.warning(
            "Triagem processual concluída parcialmente; fontes indisponíveis: %s",
            ",".join(consulta.falhas_fontes),
        )
    if consulta.processo is None:
        return MENSAGEM_CONCLUIDA

    dados = consulta.processo
    ml_indisponivel = False
    try:
        triagem_modelo = await classificar_interesse(dados.model_dump(mode="json"))
        triagem = ResultadoTriagem.model_validate(triagem_modelo.model_dump())
    except APIConnectionError:
        logger.warning(
            "Serviço local de ML indisponível; processo será encaminhado para revisão."
        )
        ml_indisponivel = True
        triagem = ResultadoTriagem(
            relevancia="revisar",
            justificativa="Triagem automática indisponível; revisão humana necessária.",
            evidencias=[],
            confianca=0,
        )
    except (APIError, ValidationError, ValueError) as erro:
        raise ErroTriagem(
            "Não foi possível obter uma resposta estruturada do modelo local."
        ) from erro

    eventos_publicos = dados.movimentacoes_publicas
    if not eventos_publicos and dados.ultima_movimentacao:
        eventos_publicos = [
            MovimentacaoPublica(
                texto=dados.ultima_movimentacao,
                fonte_url=dados.fonte_url,
                fonte_dados=dados.origem_dados,
            )
        ]
    eventos_recentes = sorted(
        eventos_publicos,
        key=lambda evento: evento.data_fonte or datetime.min.replace(tzinfo=timezone.utc),
        reverse=True,
    )[:10]
    movimentos = []
    for evento in sorted(
        eventos_recentes,
        key=lambda evento: evento.data_fonte or datetime.min.replace(tzinfo=timezone.utc),
    ):
        if ml_indisponivel:
            movimentos.append(
                _movimentacao_sem_ml(evento, dados.origem_dados or "datajud")
            )
            continue
        try:
            movimentos.append(
                await interpretar_movimentacao_publica(evento, dados.origem_dados or "datajud")
            )
        except APIConnectionError:
            logger.warning(
                "Serviço local de ML indisponível ao interpretar movimentação; revisão necessária."
            )
            ml_indisponivel = True
            movimentos.append(
                _movimentacao_sem_ml(evento, dados.origem_dados or "datajud")
            )
        except (APIError, ValidationError, ValueError) as erro:
            raise ErroTriagem(
                "Não foi possível obter uma resposta estruturada do modelo local."
            ) from erro

    registro = ProcessoRegistro(
        id="0",
        dados=dados,
        triagem=triagem,
        criado_por=str(usuario_id),
        movimentacoes=movimentos,
        historico_status=[
            HistoricoStatus(
                de=None,
                para="novo",
                alterado_por=str(usuario_id),
                observacao="Cadastro inicial",
            )
        ],
    )
    processo_existente = obter_por_numero(sessao, dados.numero)
    if processo_existente is None:
        try:
            adicionar(sessao, registro)
        except IntegrityError as erro:
            sessao.rollback()
            restricao = getattr(getattr(erro.orig, "diag", None), "constraint_name", None)
            if restricao != "processo_numero_processo_key":
                raise
            logger.info("Cadastro concorrente de processo CNJ já inserido; resposta genérica mantida.")
    else:
        try:
            acesso_concedido = conceder_acesso_edicao_se_ausente(
                sessao,
                usuario_id=usuario_id,
                processo_id=int(processo_existente.id),
            )
            if acesso_concedido:
                registrar_auditoria(
                    sessao,
                    usuario_id=usuario_id,
                    processo_id=int(processo_existente.id),
                    operacao="acesso_processo_compartilhado",
                    descricao="Advogado vinculado a processo já cadastrado.",
                )
                sessao.commit()
        except IntegrityError as erro:
            restricao = getattr(getattr(erro.orig, "diag", None), "constraint_name", None)
            if restricao != "permissao_processo_id_usuario_id_processo_key":
                raise
            sessao.rollback()
            acesso_existente = sessao.scalar(
                select(PermissaoProcessoDB).where(
                    PermissaoProcessoDB.id_usuario == usuario_id,
                    PermissaoProcessoDB.id_processo == int(processo_existente.id),
                )
            )
            if acesso_existente is None:
                raise
    return MENSAGEM_CONCLUIDA


def _reservar_triagem_pendente() -> tuple[int, str, int] | None:
    with SessionLocal() as sessao:
        agora = datetime.now(timezone.utc)
        job = sessao.scalars(
            select(TriagemProcessoJobDB)
            .where(
                or_(
                    TriagemProcessoJobDB.status == "pendente",
                    and_(
                        TriagemProcessoJobDB.status == "processando",
                        TriagemProcessoJobDB.iniciado_em < agora - timedelta(hours=1),
                    ),
                )
            )
            .order_by(TriagemProcessoJobDB.criado_em, TriagemProcessoJobDB.id_triagem)
            .with_for_update(skip_locked=True)
            .limit(1)
        ).first()
        if job is None:
            return None

        if job.status == "processando":
            logger.warning("Reiniciando job de triagem interrompido: %s.", job.id_triagem)
            if job.tentativas >= 3:
                job.status = "falha"
                job.mensagem = MENSAGEM_FALHA
                job.iniciado_em = None
                sessao.commit()
                return None
        job.status = "processando"
        job.mensagem = MENSAGEM_PROCESSANDO
        job.iniciado_em = agora
        job.tentativas += 1
        sessao.commit()
        return job.id_triagem, job.numero_processo, job.id_usuario


def _finalizar_triagem(job_id: int, status: str, mensagem: str) -> None:
    with SessionLocal() as sessao:
        job = sessao.get(TriagemProcessoJobDB, job_id)
        if job is None or job.status != "processando":
            return
        job.status = status
        job.mensagem = mensagem
        job.iniciado_em = None
        sessao.commit()


async def processar_triagem_pendente() -> bool:
    reservado = _reservar_triagem_pendente()
    if reservado is None:
        return False
    job_id, numero, usuario_id = reservado

    try:
        with SessionLocal() as sessao:
            mensagem = await executar_triagem(numero, usuario_id, sessao)
            sessao.commit()
    except ErroTriagem as erro:
        logger.warning("Job de triagem %s falhou: %s", job_id, erro)
        _finalizar_triagem(job_id, "falha", str(erro))
        return True
    except Exception:
        logger.exception("Falha inesperada ao processar o job de triagem %s.", job_id)
        _finalizar_triagem(job_id, "falha", MENSAGEM_FALHA)
        return True

    _finalizar_triagem(job_id, "concluida", mensagem)
    return True


async def executar_fila_triagem() -> None:
    try:
        intervalo = min(max(int(os.getenv("SINDCOMB_TRIAGEM_POLL_SECONDS", "2")), 1), 30)
    except ValueError:
        intervalo = 2
    while True:
        try:
            await processar_triagem_pendente()
        except Exception:
            logger.exception("Falha ao verificar a fila de triagens.")
        await asyncio.sleep(intervalo)
