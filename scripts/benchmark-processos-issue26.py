"""Benchmark sintético reproduzível para a issue #26.

SQLite em memória, sem medir as rotas HTTP nem PostgreSQL do SINDCOMB.
Use os resultados apenas como referência local, não como liberação para produção.
"""
import argparse
import json
import sqlite3
import statistics
import time
from pathlib import Path


def medir(registros: int, consultas: int) -> dict:
    db = sqlite3.connect(":memory:")
    try:
        db.execute("CREATE TABLE exemplo (id INTEGER PRIMARY KEY, numero TEXT UNIQUE, status TEXT)")
        db.executemany(
            "INSERT INTO exemplo (numero, status) VALUES (?, ?)",
            ((f"FICTICIO-{i:08d}", "novo") for i in range(registros)),
        )
        db.commit()
        tempos = []
        for i in range(consultas):
            numero = f"FICTICIO-{i % registros:08d}"
            inicio = time.perf_counter()
            resultado = db.execute(
                "SELECT status FROM exemplo WHERE numero=?", (numero,)
            ).fetchone()
            tempos.append((time.perf_counter() - inicio) * 1000)
            if resultado != ("novo",):
                raise AssertionError("Resultado sintético incorreto")
        ordenados = sorted(tempos)
        return {
            "ambiente": "SQLite em memória (benchmark sintético)",
            "registros": registros,
            "consultas": consultas,
            "media_ms": round(statistics.fmean(tempos), 5),
            "p95_ms": round(ordenados[max(0, (consultas * 95 + 99) // 100 - 1)], 5),
            "max_ms": round(max(tempos), 5),
        }
    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registros", type=int, default=1000)
    parser.add_argument("--consultas", type=int, default=500)
    parser.add_argument("--saida", default=None)
    args = parser.parse_args()
    if args.registros < 1 or args.consultas < 1:
        parser.error("registros e consultas devem ser positivos")
    saida = json.dumps(medir(args.registros, args.consultas), indent=2, ensure_ascii=False)
    print(saida)
    if args.saida:
        Path(args.saida).write_text(saida + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
