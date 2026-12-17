"""Inventário de anexos sem escrita em banco ou armazenamento (Issue #57)."""
from __future__ import annotations

from collections import Counter
from pathlib import Path, PurePosixPath
from typing import Iterable, Mapping


def _relativo_seguro(valor: str) -> str | None:
    """Aceita apenas caminhos POSIX relativos canônicos dentro do storage."""
    if not isinstance(valor, str) or not valor or "\\" in valor or "\x00" in valor:
        return None
    caminho = PurePosixPath(valor)
    partes = valor.split("/")
    if caminho.is_absolute() or any(p in ("", ".", "..") for p in partes):
        return None
    if ":" in partes[0]:
        return None
    return caminho.as_posix()


def inventariar_anexos(
    storage: Path, registros: Iterable[Mapping[str, object]]
) -> dict[str, object]:
    """Produz somente contagens e IDs; não acessa o conteúdo dos documentos.

    Não percorre links simbólicos; não executa exclusão, hash ou reparação.
    O resultado evita divulgar nomes/caminhos de documentos nos logs.
    """
    raiz = Path(storage)
    if not raiz.is_dir() or raiz.is_symlink():
        raise ValueError("Diretório de armazenamento inexistente ou simbólico.")
    raiz = raiz.resolve(strict=True)
    referencias: Counter[str] = Counter()
    ausentes: list[int] = []
    inseguros: list[int] = []
    sem_autor = 0
    total = 0
    for registro in registros:
        total += 1
        identificador = int(registro["id_documento"])
        if registro.get("id_usuario") is None:
            sem_autor += 1
        relativo = _relativo_seguro(str(registro.get("local_armazenamento") or ""))
        if relativo is None:
            inseguros.append(identificador)
            continue
        referencias[relativo] += 1
        atual = raiz
        valido = True
        for parte in relativo.split("/"):
            atual = atual / parte
            if atual.is_symlink():
                valido = False
                break
        if not valido or not atual.resolve(strict=False).is_relative_to(raiz):
            inseguros.append(identificador)
        elif not atual.is_file():
            ausentes.append(identificador)

    presentes: set[str] = set()
    links_ignorados = 0
    erros_varredura = 0
    # pathlib.Path.rglob poderia seguir links em determinadas versões;
    # varredura explícita impede atravessar diretórios simbólicos.
    pilha = [raiz]
    while pilha:
        pasta = pilha.pop()
        try:
            itens = list(pasta.iterdir())
        except OSError:
            erros_varredura += 1
            continue
        for item in itens:
            try:
                if item.is_symlink():
                    links_ignorados += 1
                elif item.is_dir():
                    pilha.append(item)
                elif item.is_file():
                    presentes.add(item.relative_to(raiz).as_posix())
            except OSError:
                erros_varredura += 1

    return {
        "registros_documento": total,
        "arquivos_regulares_encontrados": len(presentes),
        "referencias_ausentes_ids": sorted(ausentes),
        "caminhos_inseguros_ids": sorted(inseguros),
        "referencias_duplicadas": sum(q - 1 for q in referencias.values() if q > 1),
        "arquivos_orfaos_quantidade": len(presentes - set(referencias)),
        "registros_sem_autoria_quantidade": sem_autor,
        "links_simbolicos_ignorados": links_ignorados,
        "erros_de_varredura": erros_varredura,
        "somente_leitura": True,
        "limitacoes": [
            "Não inspeciona conteúdo, integridade SHA-256 ou cópias de backup.",
            "Autoria ausente não implica permissão de descarte.",
            "Nenhuma política de retenção ou exclusão é aplicada.",
        ],
    }
