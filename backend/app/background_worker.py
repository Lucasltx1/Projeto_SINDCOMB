"""Workers leves de sincronização periódica e envio da fila de e-mails."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
import logging
import os
import time

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.modulos.processos.email_outbox import processar_email_outbox
from app.modulos.processos.models import ConfiguracaoSistemaDB, EmailOutboxDB
from app.modulos.processos.prazos_service import processar_lembretes_prazo
from app.modulos.processos.sincronizacao_service import sincronizar_processos
from app.modulos.processos.triagem_service import executar_fila_triagem
from app.modulos.processos.worker_locks import lock_distribuido
from app.nucleo.database import SessionLocal

logger = logging.getLogger(__name__)


def _inteiro_ambiente(nome: str, padrao: int, minimo: int, maximo: int) -> int:
    try:
        valor = int(os.getenv(nome, str(padrao)))
    except ValueError:
        valor = padrao
    return min(max(valor, minimo), maximo)


def _registrar_sucesso(sessao: Session, chave: str) -> None:
    comando = insert(ConfiguracaoSistemaDB).values(
        chave=chave, valor=datetime.now(timezone.utc).isoformat()
    )
    sessao.execute(comando.on_conflict_do_update(
        index_elements=[ConfiguracaoSistemaDB.chave],
        set_={"valor": comando.excluded.valor},
    ))
    sessao.commit()


def _verificar_atrasos(
    inicio: datetime,
    limite_email: int,
    limites_tarefas: dict[str, int],
) -> None:
    agora = datetime.now(timezone.utc)
    with SessionLocal() as sessao:
        pendente_mais_antigo = sessao.scalar(
            select(func.min(EmailOutboxDB.criado_em)).where(
                EmailOutboxDB.status == "pendente",
            )
        )
        if pendente_mais_antigo is not None:
            idade = int((agora - pendente_mais_antigo).total_seconds())
            if idade >= limite_email:
                logger.warning("outbox_atrasada idade_segundos=%s", idade)

        for tarefa, limite in limites_tarefas.items():
            registro = sessao.get(ConfiguracaoSistemaDB, tarefa)
            ultimo = datetime.fromisoformat(registro.valor) if registro else inicio
            idade = int((agora - ultimo).total_seconds())
            if idade >= limite:
                logger.warning(
                    "worker_atrasado tarefa=%s idade_segundos=%s tem_sucesso=%s",
                    tarefa, idade, registro is not None,
                )


async def _executar_sincronizacao_automatica() -> bool:
    async with lock_distribuido("sincronizacao-processual") as adquirido:
        if not adquirido:
            return False
        with SessionLocal() as sessao:
            resultado = await sincronizar_processos(sessao)
            if not resultado.falhas:
                _registrar_sucesso(sessao, "sincronizacao_processual_ultimo_sucesso")
    if resultado.falhas:
        logger.warning(
            "Sincronização processual concluiu com %s falha(s); %s processo(s) tiveram movimentação nova.",
            len(resultado.falhas),
            resultado.processos_com_movimentacao_nova,
        )
        return True
    logger.info(
        "Sincronização processual: %s processo(s) consultado(s), %s movimentação(ões) nova(s).",
        resultado.processos_consultados,
        resultado.processos_com_movimentacao_nova,
    )
    return False


async def executar_workers() -> None:
    """Inicia filas persistentes e tarefas periódicas da API."""
    trabalhador_triagem = asyncio.create_task(
        executar_fila_triagem(),
        name="sindcomb-triagem-jobs",
    )
    intervalo_sync = _inteiro_ambiente("SINDCOMB_SYNC_INTERVAL_MINUTES", 60, 5, 1440) * 60
    intervalo_falha = _inteiro_ambiente("SINDCOMB_SYNC_FAILURE_RETRY_MINUTES", 5, 1, 60) * 60
    atraso_inicio = _inteiro_ambiente("SINDCOMB_SYNC_INITIAL_DELAY_SECONDS", 30, 0, 3600)
    intervalo_worker = _inteiro_ambiente("SINDCOMB_WORKER_POLL_SECONDS", 15, 5, 300)
    proxima_sync = time.monotonic() + atraso_inicio
    proxima_verificacao_prazos = time.monotonic() + atraso_inicio
    intervalo_lembretes = _inteiro_ambiente(
        "SINDCOMB_DEADLINE_REMINDER_INTERVAL_SECONDS", 300, 60, 3600
    )

    inicio = datetime.now(timezone.utc)
    proxima_verificacao_alertas = time.monotonic() + atraso_inicio
    limite_email = _inteiro_ambiente("SINDCOMB_EMAIL_QUEUE_ALERT_SECONDS", 900, 60, 86400)
    limites_tarefas = {
        "lembretes_prazo_ultimo_sucesso": atraso_inicio + 2 * intervalo_lembretes
    }
    if os.getenv("DATAJUD_API_KEY", "").strip():
        limites_tarefas["sincronizacao_processual_ultimo_sucesso"] = atraso_inicio + 2 * intervalo_sync

    try:
        while True:
            try:
                enviados, falhas = await processar_email_outbox()
                if enviados or falhas:
                    logger.info("Fila de e-mails: %s enviado(s), %s tentativa(s) falha(s).", enviados, falhas)
            except Exception:
                logger.exception("Falha ao processar a fila persistente de e-mails.")

            agora = time.monotonic()
            if agora >= proxima_verificacao_prazos:
                try:
                    async with lock_distribuido("lembretes-prazo", timeout=300) as adquirido:
                        if adquirido:
                            with SessionLocal() as sessao:
                                quantidade = processar_lembretes_prazo(sessao)
                                _registrar_sucesso(sessao, "lembretes_prazo_ultimo_sucesso")
                            if quantidade:
                                logger.info("Lembretes de prazo registrados: %s.", quantidade)
                except Exception:
                    logger.exception("Falha ao processar lembretes de prazo.")
                proxima_verificacao_prazos = time.monotonic() + intervalo_lembretes

            if agora >= proxima_sync:
                if not os.getenv("DATAJUD_API_KEY", "").strip():
                    logger.warning("Sincronização automática suspensa: DATAJUD_API_KEY não configurada.")
                    proxima_sync = agora + intervalo_sync
                else:
                    try:
                        teve_falha = await _executar_sincronizacao_automatica()
                        proxima_sync = time.monotonic() + (intervalo_falha if teve_falha else intervalo_sync)
                    except Exception:
                        logger.exception("Falha inesperada na sincronização processual automática.")
                        proxima_sync = time.monotonic() + intervalo_falha

            if time.monotonic() >= proxima_verificacao_alertas:
                try:
                    _verificar_atrasos(inicio, limite_email, limites_tarefas)
                except Exception:
                    logger.exception("Falha ao verificar atrasos dos workers.")
                proxima_verificacao_alertas = time.monotonic() + 300
            await asyncio.sleep(intervalo_worker)
    finally:
        trabalhador_triagem.cancel()
        try:
            await trabalhador_triagem
        except asyncio.CancelledError:
            logger.info("Worker de jobs de triagem encerrado.")
