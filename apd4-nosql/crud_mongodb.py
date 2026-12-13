"""APD4: exemplo isolado de CRUD MongoDB sobre processos e linha do tempo.

Não altera o PostgreSQL, não consulta DataJud e usa somente dados fictícios.
"""
from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
from typing import Any

from pymongo import MongoClient
from pymongo.collection import Collection

COLECAO = "historico_processos"
PASTA = Path(__file__).resolve().parent

# Campos representados como strings ISO 8601 para facilitar a leitura do JSON.
VALIDADOR = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": ["_id", "numero_processo", "status", "movimentacoes"],
        "properties": {
            "_id": {"bsonType": "string"},
            "id_processo_relacional": {"bsonType": "int"},
            "numero_processo": {"bsonType": "string"},
            "tipo": {"bsonType": "string"},
            "assunto": {"bsonType": "string"},
            "status": {"bsonType": "string"},
            "arquivado": {"bsonType": "bool"},
            "data_abertura": {"bsonType": "string"},
            "movimentacoes": {
                "bsonType": "array",
                "items": {
                    "bsonType": "object",
                    "required": ["data_hora", "descricao", "tipo_evento", "origem"],
                    "properties": {
                        "id_evento_relacional": {"bsonType": "int"},
                        "data_hora": {"bsonType": "string"},
                        "descricao": {"bsonType": "string"},
                        "tipo_evento": {"bsonType": "string"},
                        "origem": {"enum": ["manual", "automatico"]},
                    },
                },
            },
        },
    }
}


def preparar_colecao(banco: Any) -> Collection:
    """Cria a colecao com validador e indice sem afetar outras bases."""
    if COLECAO not in banco.list_collection_names():
        banco.create_collection(COLECAO, validator=VALIDADOR)
    colecao = banco[COLECAO]
    colecao.create_index("numero_processo", unique=True, name="numero_processo_unico")
    return colecao


def carregar_exemplos() -> list[dict[str, Any]]:
    return json.loads((PASTA / "dados_exemplo.json").read_text(encoding="utf-8"))


def inserir(colecao: Collection, documento: dict[str, Any]) -> str:
    resultado = colecao.insert_one(copy.deepcopy(documento))
    return str(resultado.inserted_id)


def consultar(colecao: Collection, numero_processo: str) -> dict[str, Any] | None:
    return colecao.find_one({"numero_processo": numero_processo})


def buscar_movimentacao(colecao: Collection, tipo_evento: str) -> list[dict[str, Any]]:
    return list(colecao.find({"movimentacoes.tipo_evento": tipo_evento}))


def atualizar(
    colecao: Collection, numero_processo: str, novo_status: str, evento: dict[str, Any]
) -> int:
    resultado = colecao.update_one(
        {"numero_processo": numero_processo},
        {"$set": {"status": novo_status}, "$push": {"movimentacoes": copy.deepcopy(evento)}},
    )
    return resultado.modified_count


def excluir(colecao: Collection, numero_processo: str) -> int:
    return colecao.delete_one({"numero_processo": numero_processo}).deleted_count


def demonstrar(colecao: Collection) -> None:
    """CRUD sequencial apenas do documento APD4-DEMO-001.

    Se a chave de demonstracao ja existir, aborta sem excluir dados preexistentes.
    """
    documento = carregar_exemplos()[0]
    numero = documento["numero_processo"]
    if colecao.find_one({"_id": documento["_id"]}) or consultar(colecao, numero):
        raise RuntimeError("Documento de demonstracao ja existe. Nada foi sobrescrito.")

    print("CREATE:", inserir(colecao, documento))
    encontrado = consultar(colecao, numero)
    assert encontrado is not None
    print("READ:", json.dumps(encontrado, ensure_ascii=False, indent=2))
    resultados = buscar_movimentacao(colecao, "despacho")
    print("SEARCH: registros com movimentacao despacho =", len(resultados))

    novo_evento = {
        "data_hora": "2026-11-23T14:00:00Z",
        "descricao": "Atualizacao simulada na APD4",
        "tipo_evento": "atualizacao",
        "origem": "manual",
    }
    assert atualizar(colecao, numero, "em_acompanhamento", novo_evento) == 1
    atualizado = consultar(colecao, numero)
    assert atualizado is not None
    assert atualizado["status"] == "em_acompanhamento"
    assert len(atualizado["movimentacoes"]) == len(documento["movimentacoes"]) + 1
    print("UPDATE:", atualizado["status"], "movimentacoes =", len(atualizado["movimentacoes"]))

    assert excluir(colecao, numero) == 1
    assert consultar(colecao, numero) is None
    print("DELETE: documento removido e ausencia confirmada")
    print("CRUD APD4: SUCESSO")


def main() -> None:
    parser = argparse.ArgumentParser(description="CRUD academico MongoDB do SINDCOMB")
    parser.add_argument("acao", choices=["demo", "seed", "listar"])
    argumentos = parser.parse_args()

    uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
    nome_banco = os.getenv("MONGODB_DATABASE", "sindcomb_apd4")
    if nome_banco != "sindcomb_apd4":
        raise SystemExit("Seguranca: esta demonstracao usa exclusivamente sindcomb_apd4.")

    with MongoClient(uri, serverSelectionTimeoutMS=8000) as cliente:
        cliente.admin.command("ping")
        colecao = preparar_colecao(cliente[nome_banco])
        if argumentos.acao == "demo":
            demonstrar(colecao)
        elif argumentos.acao == "seed":
            for documento in carregar_exemplos():
                if colecao.find_one({"_id": documento["_id"]}) or consultar(
                    colecao, documento["numero_processo"]
                ):
                    print("JA EXISTE:", documento["_id"])
                else:
                    print("INSERIDO:", inserir(colecao, documento))
        else:
            for documento in colecao.find({}, {"_id": 1, "numero_processo": 1, "status": 1}):
                print(json.dumps(documento, ensure_ascii=False))


if __name__ == "__main__":
    main()
