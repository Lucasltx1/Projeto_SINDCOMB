from pathlib import Path

from alembic import command
from alembic.config import Config

from app.modulos.processos.email_outbox import proteger_outbox_legada
from app.nucleo.database import SessionLocal, criar_administrador_inicial
from app.nucleo.seguranca_config import validar_configuracao_seguranca


def provisionar() -> None:
    validar_configuracao_seguranca()
    config = Path(__file__).resolve().parents[2] / "alembic.ini"
    command.upgrade(Config(str(config)), "head")
    with SessionLocal() as sessao:
        proteger_outbox_legada(sessao)
    criar_administrador_inicial()


if __name__ == "__main__":
    provisionar()
