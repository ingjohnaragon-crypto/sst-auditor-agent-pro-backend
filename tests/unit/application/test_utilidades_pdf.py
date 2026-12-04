"""Pruebas de utilidades PDF."""

from datetime import date

from src.application.services.utilidades_pdf import (
    construir_documento_pdf,
    nombre_archivo_reporte,
    sanitizar_nombre_descarga,
    slug_empresa,
)


def test_slug_empresa_normaliza_acentos_y_espacios() -> None:
    assert slug_empresa("Empresa Flujo S.A.") == "empresa-flujo-s-a"
    assert slug_empresa("  ") == "empresa"


def test_nombre_archivo_reporte_incluye_fecha() -> None:
    nombre = nombre_archivo_reporte(
        "evaluacion-inicial",
        "Acme SST",
        date(2026, 7, 1),
    )
    assert nombre == "evaluacion-inicial-acme-sst-20260701.pdf"


def test_sanitizar_nombre_descarga_quita_caracteres_peligrosos() -> None:
    assert sanitizar_nombre_descarga('a"b\rc\nd\\e.pdf') == "abcd_e.pdf"


def test_construir_documento_pdf_emite_magic_pdf() -> None:
    pdf = construir_documento_pdf(
        "Título de prueba",
        [
            "Párrafo uno",
            [["Col1", "Col2"], ["a", "b"]],
        ],
    )
    assert pdf.startswith(b"%PDF")
    assert len(pdf) > 100
