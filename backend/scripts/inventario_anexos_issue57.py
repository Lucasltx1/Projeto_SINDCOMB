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
        sessao.connection().exec_driver_sql("SET TRANSACTION READ ONLY")
        registros = [
            {
                "id_documento": identificador,
                "id_usuario": usuario_id,
                "local_armazenamento": caminho,
            }
            for identificador, usuario_id, caminho in sessao.execute(
                select(
                    DocumentoDB.id_documento,
                    DocumentoDB.id_usuario,
                    DocumentoDB.local_armazenamento,
                ).order_by(DocumentoDB.id_documento)
            )
        ]
        sessao.rollback()
    resultado = inventariar_anexos(storage, registros)
    print(json.dumps(resultado, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
