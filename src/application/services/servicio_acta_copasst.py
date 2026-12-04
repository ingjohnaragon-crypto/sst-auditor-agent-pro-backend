"""Genera la plantilla PDF de acta COPASST (SP-271)."""

from uuid import UUID

from src.application.services.servicio_empresas import ServicioEmpresas
from src.application.services.utilidades_pdf import (
    ArchivoPdf,
    construir_documento_pdf,
    nombre_archivo_reporte,
)

ORDEN_DEL_DIA: tuple[str, ...] = (
    "1. Verificación del quórum",
    "2. Lectura y aprobación del acta anterior",
    "3. Revisión de compromisos pendientes",
    "4. Temas de seguridad y salud en el trabajo",
    "5. Proposiciones y varios",
    "6. Cierre",
)


class ServicioActaCopasst:
    """Plantilla con datos de empresa y firmas en blanco. No inventa personas."""

    def __init__(self, servicio_empresas: ServicioEmpresas) -> None:
        self._empresas = servicio_empresas

    async def generar(self, empresa_id: UUID) -> ArchivoPdf:
        empresa = await self._empresas.obtener(empresa_id)
        bloques: list[str | list[list[str]]] = [
            f"Razón social: {empresa.razon_social}",
            f"NIT: {empresa.nit}",
            f"Actividad económica: {empresa.actividad_economica}",
            "",
            "Orden del día",
            *ORDEN_DEL_DIA,
            "",
            "Firmas",
            [
                ["Rol", "Nombre", "Firma"],
                ["Representante del empleador", "", ""],
                ["Representante de los trabajadores", "", ""],
            ],
        ]
        contenido = construir_documento_pdf("Acta COPASST / Vigía SST", bloques)
        return ArchivoPdf(
            contenido=contenido,
            nombre_archivo=nombre_archivo_reporte(
                "acta-copasst",
                empresa.razon_social,
            ),
        )
