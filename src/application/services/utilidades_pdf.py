"""Utilidades compartidas para armar PDF en memoria (reportlab)."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from datetime import date, datetime
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


@dataclass(frozen=True)
class ArchivoPdf:
    """Binario PDF y nombre sugerido para Content-Disposition."""

    contenido: bytes
    nombre_archivo: str


def slug_empresa(razon_social: str) -> str:
    """Normaliza la razón social a un fragmento ASCII seguro para el filename."""
    normalizado = unicodedata.normalize("NFKD", razon_social)
    ascii_texto = normalizado.encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^A-Za-z0-9]+", "-", ascii_texto).strip("-").lower()
    return slug or "empresa"


def nombre_archivo_reporte(prefijo: str, razon_social: str, fecha: date | None = None) -> str:
    """Arma `prefijo-slug-YYYYMMDD.pdf`."""
    dia = fecha or date.today()
    return f"{prefijo}-{slug_empresa(razon_social)}-{dia.strftime('%Y%m%d')}.pdf"


def sanitizar_nombre_descarga(nombre: str) -> str:
    """Quita caracteres que rompen el header Content-Disposition."""
    return nombre.replace("\\", "_").replace('"', "").replace("\r", "").replace("\n", "")


def construir_documento_pdf(
    titulo: str,
    bloques: list[str | list[list[str]]],
) -> bytes:
    """Genera un PDF A4 con título, párrafos y tablas simples."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=1.5 * cm,
        rightMargin=1.5 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
        title=titulo,
    )
    estilos = getSampleStyleSheet()
    estilo_titulo = ParagraphStyle(
        "TituloReporte",
        parent=estilos["Heading1"],
        fontSize=14,
        spaceAfter=12,
    )
    estilo_normal = ParagraphStyle(
        "CuerpoReporte",
        parent=estilos["Normal"],
        fontSize=9,
        leading=12,
        spaceAfter=6,
    )
    estilo_celda = ParagraphStyle(
        "CeldaReporte",
        parent=estilos["Normal"],
        fontSize=8,
        leading=10,
    )

    story: list[object] = [Paragraph(_escapar(titulo), estilo_titulo)]
    for bloque in bloques:
        if isinstance(bloque, str):
            if not bloque.strip():
                story.append(Spacer(1, 0.3 * cm))
                continue
            story.append(Paragraph(_escapar(bloque), estilo_normal))
            continue

        if not bloque:
            continue
        datos = [[Paragraph(_escapar(celda), estilo_celda) for celda in fila] for fila in bloque]
        tabla = Table(datos, repeatRows=1)
        tabla.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.Color(0.85, 0.85, 0.85)),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 4),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                    ("TOPPADDING", (0, 0), (-1, -1), 3),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ]
            )
        )
        story.append(tabla)
        story.append(Spacer(1, 0.4 * cm))

    story.append(Spacer(1, 0.5 * cm))
    story.append(
        Paragraph(
            _escapar(f"Generado: {datetime.now().strftime('%Y-%m-%d %H:%M')}"),
            estilo_normal,
        )
    )
    doc.build(story)
    return buffer.getvalue()


def _escapar(texto: str) -> str:
    return texto.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
