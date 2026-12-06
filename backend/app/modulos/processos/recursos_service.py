from __future__ import annotations

from hashlib import sha256
from io import BytesIO
import mimetypes
import os
from pathlib import Path
import re
from urllib.parse import urlparse
import uuid
import zipfile

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    ListFlowable,
    ListItem,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
)
from xml.sax.saxutils import escape


_TIPOS_PERMITIDOS = {
    ".pdf",
    ".docx",
    ".doc",
    ".txt",
    ".png",
    ".jpg",
    ".jpeg",
}
_MIMETYPES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".doc": "application/msword",
    ".txt": "text/plain; charset=utf-8",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
}
_VARIAVEL_TEMPLATE = re.compile(r"\{\{\s*([a-zA-Z0-9_]+)\s*\}\}")


def limite_upload_bytes() -> int:
    try:
        limite_mb = int(os.getenv("SINDCOMB_MAX_UPLOAD_MB", "20"))
    except ValueError:
        limite_mb = 20
    return min(max(limite_mb, 1), 100) * 1024 * 1024


def validar_arquivo(nome_original: str, conteudo: bytes) -> tuple[str, str]:
    nome = (nome_original or "").replace("\\", "/").split("/")[-1]
    nome = re.sub(r"[\x00-\x1f\x7f]", "", nome).strip()
    extensao = Path(nome).suffix.lower()
    if not nome or len(nome) > 255:
        raise ValueError("Nome de arquivo inválido ou longo demais.")
    if extensao not in _TIPOS_PERMITIDOS:
        raise ValueError("Tipo de arquivo não permitido. Use PDF, DOC, DOCX, TXT, PNG ou JPEG.")
    if not conteudo:
        raise ValueError("O arquivo está vazio.")

    if extensao == ".pdf" and not conteudo.startswith(b"%PDF-"):
        raise ValueError("O conteúdo enviado não corresponde a um arquivo PDF.")
    if extensao == ".png" and not conteudo.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("O conteúdo enviado não corresponde a uma imagem PNG.")
    if extensao in {".jpg", ".jpeg"} and not conteudo.startswith(b"\xff\xd8\xff"):
        raise ValueError("O conteúdo enviado não corresponde a uma imagem JPEG.")
    if extensao == ".doc" and not conteudo.startswith(bytes.fromhex("D0CF11E0A1B11AE1")):
        raise ValueError("O conteúdo enviado não corresponde a um documento DOC.")
    if extensao == ".docx":
        try:
            with zipfile.ZipFile(BytesIO(conteudo)) as arquivo_zip:
                if "word/document.xml" not in arquivo_zip.namelist():
                    raise ValueError("O conteúdo enviado não corresponde a um documento DOCX.")
        except zipfile.BadZipFile as erro:
            raise ValueError("O documento DOCX está inválido.") from erro
    if extensao == ".txt":
        try:
            conteudo.decode("utf-8-sig")
        except UnicodeDecodeError as erro:
            raise ValueError("Arquivos TXT devem estar codificados em UTF-8.") from erro

    return nome, _MIMETYPES.get(extensao) or mimetypes.guess_type(nome)[0] or "application/octet-stream"


def salvar_arquivo(processo_id: int, nome: str, conteudo: bytes) -> tuple[str, str]:
    raiz = Path(os.getenv("SINDCOMB_STORAGE_DIR", "./storage")).expanduser().resolve()
    extensao = Path(nome).suffix.lower()
    relativo = Path("processos") / str(processo_id) / f"{uuid.uuid4().hex}{extensao}"
    destino = (raiz / relativo).resolve()
    if not destino.is_relative_to(raiz):
        raise ValueError("Caminho de armazenamento inválido.")
    destino.parent.mkdir(parents=True, exist_ok=True)
    temporario = destino.with_name(f".{destino.name}.tmp")
    try:
        temporario.write_bytes(conteudo)
        os.replace(temporario, destino)
    finally:
        temporario.unlink(missing_ok=True)
    return relativo.as_posix(), sha256(conteudo).hexdigest()


def caminho_arquivo(local_armazenamento: str) -> Path:
    raiz = Path(os.getenv("SINDCOMB_STORAGE_DIR", "./storage")).expanduser().resolve()
    caminho = (raiz / local_armazenamento).resolve()
    if not caminho.is_relative_to(raiz):
        raise ValueError("Caminho de arquivo inválido no banco de dados.")
    return caminho


def renderizar_modelo(conteudo: str, variaveis: dict[str, str]) -> str:
    """Substitui apenas variáveis conhecidas e mantém intactas as desconhecidas."""
    return _VARIAVEL_TEMPLATE.sub(lambda achado: variaveis.get(achado.group(1), achado.group(0)), conteudo)


def gerar_docx(conteudo: str) -> bytes:
    documento = Document()
    documento.core_properties.title = "Petição — SINDCOMB"
    for linha in conteudo.splitlines() or [""]:
        documento.add_paragraph(linha)
    saida = BytesIO()
    documento.save(saida)
    return saida.getvalue()


def gerar_pdf(conteudo: str) -> bytes:
    saida = BytesIO()
    documento = SimpleDocTemplate(
        saida,
        pagesize=A4,
        rightMargin=2.5 * cm,
        leftMargin=3.0 * cm,
        topMargin=2.5 * cm,
        bottomMargin=2.5 * cm,
        title="Petição — SINDCOMB",
    )
    estilos = getSampleStyleSheet()
    corpo = ParagraphStyle(
        "CorpoPeticao",
        parent=estilos["BodyText"],
        fontName="Times-Roman",
        fontSize=12,
        leading=18,
        alignment=TA_JUSTIFY,
        textColor=colors.black,
        spaceAfter=8,
    )
    elementos = []
    for linha in conteudo.splitlines() or [""]:
        if not linha.strip():
            elementos.append(Spacer(1, 8))
        else:
            elementos.append(Paragraph(escape(linha), corpo))
    documento.build(elementos)
    return saida.getvalue()


def _marcas_tiptap(no: dict[str, object]) -> set[str]:
    marcas = no.get("marks")
    if not isinstance(marcas, list):
        return set()
    return {
        str(marca.get("type"))
        for marca in marcas
        if isinstance(marca, dict) and isinstance(marca.get("type"), str)
    }


def _url_segura(valor: object) -> str | None:
    if not isinstance(valor, str):
        return None
    try:
        esquema = urlparse(valor.strip()).scheme.lower()
    except ValueError:
        return None
    return valor.strip() if esquema in {"http", "https", "mailto"} else None


def _filhos_tiptap(no: dict[str, object]) -> list[dict[str, object]]:
    filhos = no.get("content")
    if not isinstance(filhos, list):
        return []
    return [filho for filho in filhos if isinstance(filho, dict)]


def _docx_hyperlink(
    paragraph: object, text: str, url: str, marks: set[str]
) -> None:
    relationship_id = paragraph.part.relate_to(
        url,
        "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
        is_external=True,
    )
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), relationship_id)
    run = OxmlElement("w:r")
    properties = OxmlElement("w:rPr")
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "0000EE")
    properties.append(color)
    if "bold" in marks:
        properties.append(OxmlElement("w:b"))
    if "italic" in marks:
        properties.append(OxmlElement("w:i"))
    if "strike" in marks:
        properties.append(OxmlElement("w:strike"))
    underline = OxmlElement("w:u")
    underline.set(qn("w:val"), "single" if "underline" in marks or "link" in marks else "none")
    properties.append(underline)
    if "code" in marks:
        fonts = OxmlElement("w:rFonts")
        fonts.set(qn("w:ascii"), "Courier New")
        fonts.set(qn("w:hAnsi"), "Courier New")
        properties.append(fonts)
    run.append(properties)
    content = OxmlElement("w:t")
    content.text = text
    run.append(content)
    hyperlink.append(run)
    paragraph._p.append(hyperlink)


def _docx_inline(paragraph: object, no: dict[str, object]) -> None:
    if no.get("type") == "text":
        texto = no.get("text")
        if not isinstance(texto, str):
            return
        marcas = _marcas_tiptap(no)
        link = next(
            (
                marca.get("attrs", {}).get("href")
                for marca in (no.get("marks") or [])
                if isinstance(marca, dict)
                and marca.get("type") == "link"
                and isinstance(marca.get("attrs"), dict)
            ),
            None,
        )
        url = _url_segura(link)
        if url:
            _docx_hyperlink(paragraph, texto, url, marcas)
            return
        run = paragraph.add_run(texto)
        run.bold = "bold" in marcas
        run.italic = "italic" in marcas
        run.underline = "underline" in marcas
        run.font.strike = "strike" in marcas
        if "code" in marcas:
            run.font.name = "Courier New"
        if "link" in marcas:
            run.underline = True
        return
    if no.get("type") == "hardBreak":
        paragraph.add_run().add_break()
        return
    for child in _filhos_tiptap(no):
        _docx_inline(paragraph, child)


def _docx_paragraph(document: object, no: dict[str, object], *, style: str | None = None) -> object:
    paragraph = document.add_paragraph(style=style)
    attrs = no.get("attrs")
    attrs = attrs if isinstance(attrs, dict) else {}
    alignments = {
        "left": WD_ALIGN_PARAGRAPH.LEFT,
        "center": WD_ALIGN_PARAGRAPH.CENTER,
        "right": WD_ALIGN_PARAGRAPH.RIGHT,
        "justify": WD_ALIGN_PARAGRAPH.JUSTIFY,
    }
    alignment = attrs.get("textAlign")
    if alignment in alignments:
        paragraph.alignment = alignments[alignment]
    for child in _filhos_tiptap(no):
        _docx_inline(paragraph, child)
    return paragraph


def _docx_blocos(document: object, nodes: list[dict[str, object]]) -> None:
    for no in nodes:
        tipo = no.get("type")
        filhos = _filhos_tiptap(no)
        attrs = no.get("attrs")
        attrs = attrs if isinstance(attrs, dict) else {}
        if tipo in {"paragraph", "heading"}:
            if tipo == "heading":
                nivel = attrs.get("level")
                nivel = nivel if isinstance(nivel, int) and 1 <= nivel <= 3 else 1
                paragraph = document.add_paragraph(style=f"Heading {nivel}")
                align = attrs.get("textAlign")
                paragraph.alignment = {
                    "left": WD_ALIGN_PARAGRAPH.LEFT,
                    "center": WD_ALIGN_PARAGRAPH.CENTER,
                    "right": WD_ALIGN_PARAGRAPH.RIGHT,
                    "justify": WD_ALIGN_PARAGRAPH.JUSTIFY,
                }.get(align)
                for child in filhos:
                    _docx_inline(paragraph, child)
            else:
                _docx_paragraph(document, no)
        elif tipo in {"bulletList", "orderedList"}:
            estilo = "List Bullet" if tipo == "bulletList" else "List Number"
            for item in filhos:
                if item.get("type") == "listItem":
                    for child in _filhos_tiptap(item):
                        if child.get("type") in {"paragraph", "heading"}:
                            _docx_paragraph(document, child, style=estilo)
                        else:
                            _docx_blocos(document, [child])
        elif tipo == "blockquote":
            for child in filhos:
                if child.get("type") in {"paragraph", "heading"}:
                    paragraph = _docx_paragraph(document, child)
                    paragraph.paragraph_format.left_indent = Inches(0.5)
                else:
                    _docx_blocos(document, [child])
        elif tipo == "codeBlock":
            paragraph = document.add_paragraph()
            paragraph.paragraph_format.left_indent = Inches(0.25)
            for child in filhos:
                if child.get("type") == "text":
                    run = paragraph.add_run(str(child.get("text", "")))
                    run.font.name = "Courier New"
        elif tipo == "horizontalRule":
            paragraph = document.add_paragraph()
            paragraph.paragraph_format.space_after = Inches(0.1)
            borders = OxmlElement("w:pBdr")
            bottom = OxmlElement("w:bottom")
            bottom.set(qn("w:val"), "single")
            bottom.set(qn("w:sz"), "4")
            borders.append(bottom)
            paragraph._p.get_or_add_pPr().append(borders)
        else:
            _docx_blocos(document, filhos)


def gerar_docx_tiptap(conteudo: dict[str, object]) -> bytes:
    documento = Document()
    documento.core_properties.title = "Petição — SINDCOMB"
    documento.styles["Normal"].font.name = "Times New Roman"
    documento.styles["Normal"].font.size = Pt(12)
    for nivel in range(1, 4):
        documento.styles[f"Heading {nivel}"].font.name = "Times New Roman"
    _docx_blocos(documento, _filhos_tiptap(conteudo))
    if not documento.paragraphs:
        documento.add_paragraph("")
    saida = BytesIO()
    documento.save(saida)
    return saida.getvalue()


def _pdf_inline(no: dict[str, object]) -> str:
    if no.get("type") == "text":
        texto = escape(str(no.get("text", "")))
        marcas = _marcas_tiptap(no)
        if "code" in marcas:
            texto = f'<font name="Courier">{texto}</font>'
        for marca, tag in (
            ("bold", "b"),
            ("italic", "i"),
            ("underline", "u"),
            ("strike", "strike"),
        ):
            if marca in marcas:
                texto = f"<{tag}>{texto}</{tag}>"
        if "link" in marcas:
            link = next(
                (
                    marca_json.get("attrs", {}).get("href")
                    for marca_json in (no.get("marks") or [])
                    if isinstance(marca_json, dict)
                    and marca_json.get("type") == "link"
                    and isinstance(marca_json.get("attrs"), dict)
                ),
                None,
            )
            url = _url_segura(link)
            if url:
                texto = f'<link href="{escape(url, {chr(34): "&quot;"})}" color="blue">{texto}</link>'
        return texto
    if no.get("type") == "hardBreak":
        return "<br/>"
    return "".join(_pdf_inline(child) for child in _filhos_tiptap(no))


def _pdf_blocks(
    nodes: list[dict[str, object]],
    styles: dict[str, ParagraphStyle],
    *,
    dentro_citacao: bool = False,
) -> list[object]:
    elementos: list[object] = []
    for no in nodes:
        tipo = no.get("type")
        filhos = _filhos_tiptap(no)
        attrs = no.get("attrs")
        attrs = attrs if isinstance(attrs, dict) else {}
        if tipo in {"paragraph", "heading"}:
            alinhamento = attrs.get("textAlign")
            estilo_nome = {
                "left": "left",
                "center": "center",
                "right": "right",
                "justify": "justify",
            }.get(alinhamento, "quote" if dentro_citacao else (
                "heading" if tipo == "heading" else "body"
            ))
            if tipo == "heading":
                nivel = attrs.get("level")
                base_titulo = f"h{nivel}" if nivel in {1, 2, 3} else "h1"
                if alinhamento in {"left", "center", "right", "justify"}:
                    estilo_nome = f"{base_titulo}_{alinhamento}"
                    if estilo_nome not in styles:
                        styles[estilo_nome] = ParagraphStyle(
                            estilo_nome,
                            parent=styles[base_titulo],
                            alignment={
                                "left": TA_LEFT,
                                "center": TA_CENTER,
                                "right": TA_RIGHT,
                                "justify": TA_JUSTIFY,
                            }[alinhamento],
                        )
                else:
                    estilo_nome = base_titulo
            elementos.append(Paragraph("".join(_pdf_inline(child) for child in filhos) or "&#160;", styles[estilo_nome]))
        elif tipo in {"bulletList", "orderedList"}:
            items = []
            for item in filhos:
                item_blocks = _pdf_blocks(_filhos_tiptap(item), styles, dentro_citacao=dentro_citacao)
                if not item_blocks:
                    item_blocks = [Paragraph("&#160;", styles["body"])]
                items.append(ListItem(item_blocks, leftIndent=12))
            if items:
                elementos.append(
                    ListFlowable(
                        items,
                        bulletType="bullet" if tipo == "bulletList" else "1",
                        start=str(attrs.get("start", 1)),
                        leftIndent=24,
                        bulletFontName="Times-Roman",
                        bulletFontSize=12,
                    )
                )
                elementos.append(Spacer(1, 4))
        elif tipo == "blockquote":
            elementos.extend(_pdf_blocks(filhos, styles, dentro_citacao=True))
        elif tipo == "codeBlock":
            texto = "".join(
                str(child.get("text", "")) if child.get("type") == "text" else ""
                for child in filhos
            )
            elementos.append(Preformatted(texto, styles["code"]))
        elif tipo == "horizontalRule":
            elementos.append(Paragraph("―" * 50, styles["body"]))
        else:
            elementos.extend(_pdf_blocks(filhos, styles, dentro_citacao=dentro_citacao))
    return elementos


def gerar_pdf_tiptap(conteudo: dict[str, object]) -> bytes:
    saida = BytesIO()
    documento = SimpleDocTemplate(
        saida,
        pagesize=A4,
        rightMargin=2.5 * cm,
        leftMargin=3.0 * cm,
        topMargin=2.5 * cm,
        bottomMargin=2.5 * cm,
        title="Petição — SINDCOMB",
    )
    estilos_base = getSampleStyleSheet()
    estilos: dict[str, ParagraphStyle] = {
        "body": ParagraphStyle(
            "CorpoPeticao",
            parent=estilos_base["BodyText"],
            fontName="Times-Roman",
            fontSize=12,
            leading=18,
            alignment=TA_JUSTIFY,
            textColor=colors.black,
            spaceAfter=8,
        ),
        "quote": ParagraphStyle(
            "CitacaoPeticao",
            parent=estilos_base["BodyText"],
            fontName="Times-Italic",
            fontSize=12,
            leading=18,
            leftIndent=18,
            rightIndent=18,
            textColor=colors.black,
            spaceAfter=8,
        ),
        "center": ParagraphStyle("Centralizado", parent=estilos_base["BodyText"], alignment=TA_CENTER),
        "left": ParagraphStyle("Esquerda", parent=estilos_base["BodyText"], alignment=TA_LEFT),
        "right": ParagraphStyle("Direita", parent=estilos_base["BodyText"], alignment=TA_RIGHT),
        "justify": ParagraphStyle("Justificado", parent=estilos_base["BodyText"], alignment=TA_JUSTIFY),
        "h1": ParagraphStyle("Titulo1Peticao", parent=estilos_base["Heading1"], fontName="Times-Bold"),
        "h2": ParagraphStyle("Titulo2Peticao", parent=estilos_base["Heading2"], fontName="Times-Bold"),
        "h3": ParagraphStyle("Titulo3Peticao", parent=estilos_base["Heading3"], fontName="Times-Bold"),
        "code": ParagraphStyle(
            "CodigoPeticao",
            parent=estilos_base["Code"],
            fontName="Courier",
            fontSize=10,
            leading=13,
            leftIndent=12,
            spaceAfter=8,
        ),
    }
    elementos = _pdf_blocks(_filhos_tiptap(conteudo), estilos)
    documento.build(elementos or [Spacer(1, 8)])
    return saida.getvalue()
