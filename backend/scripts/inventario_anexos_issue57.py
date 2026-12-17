"""Executa inventário somente leitura com permissão operacional explícita.

Exemplo no diretório backend:
  python -m scripts.inventario_anexos_issue57 --autorizado
Não execute contra dados reais sem autorização do responsável pelo ambiente.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from sqlalchemy import select

from app.modulos.processos.inventario_anexos import inventariar_anexos
from app.modulos.processos.models import DocumentoDB
from app.nucleo.database import SessionLocal


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--autorizado", action="store_true", help="Confirma autorização para leitura de metadados e arquivos.")
    args = parser.parse_args()
    if not args.autorizado:
        parser.error("É necessária autorização explícita: --autorizado")
    storage = Path(os.getenv("SINDCOMB_STORAGE_DIR", "./storage"))
    # Proteção adicional: transação de banco estritamente read-only no PostgreSQL.
    with SessionLocal() as sessao:
        sessao.execute(select(DocumentoDB.id_documento).limit(0))
        registros = [
            {
                "id_documento": doc.id_documento,
                "id_usuario": doc.id_usuario,
                "local_armazenamento": doc.local_armazenamento,
            }
            for doc in sessao.scalars(select(DocumentoDB).order_by(DocumentoDB.id_documento))
        ]
        sessao.rollback()
    resultado = inventariar_anexos(storage, registros)
    print(json.dumps(resultado, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
