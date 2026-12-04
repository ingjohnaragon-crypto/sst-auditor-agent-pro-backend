"""Genera el PDF de evaluación inicial Res. 0312 (SP-269)."""

from uuid import UUID

from src.application.services.servicio_autoevaluaciones import ServicioAutoevaluaciones
from src.application.services.servicio_empresas import ServicioEmpresas
from src.application.services.utilidades_pdf import (
    ArchivoPdf,
    construir_documento_pdf,
    nombre_archivo_reporte,
)
from src.domain.exceptions.reporte_pdf import AutoevaluacionNoFinalizadaError


class ServicioReporteEvaluacionInicial:
    """Arma el PDF con puntaje y calificaciones persistidos. No recalcula el motor."""

    def __init__(
        self,
        servicio_autoevaluaciones: ServicioAutoevaluaciones,
        servicio_empresas: ServicioEmpresas,
    ) -> None:
        self._autoevaluaciones = servicio_autoevaluaciones
        self._empresas = servicio_empresas

    async def generar(self, autoevaluacion_id: UUID) -> ArchivoPdf:
        auto = await self._autoevaluaciones.obtener(autoevaluacion_id)
        if auto.puntaje_total is None:
            raise AutoevaluacionNoFinalizadaError()

        empresa = await self._empresas.obtener(auto.empresa_id)
        cumplimiento = await self._autoevaluaciones.obtener_cumplimiento_phva(autoevaluacion_id)
        catalogo = await self._autoevaluaciones.listar_estandares()
        nombres = {item.id: item for item in catalogo}

        valoracion = (
            "Requiere plan de mejora"
            if auto.requiere_plan_mejora
            else "Cumple umbral de plan de mejora"
        )
        bloques: list[str | list[list[str]]] = [
            f"Empresa: {empresa.razon_social}",
            f"NIT: {empresa.nit}",
            f"Actividad económica: {empresa.actividad_economica}",
            f"Fecha de evaluación: {auto.fecha.isoformat()}",
            f"Puntaje total: {auto.puntaje_total}",
            f"Valoración: {valoracion}",
            "",
            "Cumplimiento por fase PHVA",
            [
                ["Fase", "Peso máximo", "Puntaje", "% cumplimiento", "Brecha"],
                *[
                    [
                        fase.ciclo_phva,
                        str(fase.peso_maximo),
                        str(fase.puntaje_obtenido),
                        str(fase.porcentaje_cumplimiento),
                        str(fase.brecha),
                    ]
                    for fase in cumplimiento.fases
                ],
            ],
            "Estándares aplicables y estado",
            [
                ["Numeral", "Descripción", "Resultado", "Puntaje"],
                *[
                    [
                        nombres[cal.estandar_id].numeral
                        if cal.estandar_id in nombres
                        else str(cal.estandar_id),
                        (
                            nombres[cal.estandar_id].descripcion[:80]
                            if cal.estandar_id in nombres
                            else ""
                        ),
                        cal.resultado,
                        str(cal.puntaje),
                    ]
                    for cal in auto.calificaciones
                ],
            ],
        ]

        contenido = construir_documento_pdf(
            "Evaluación inicial SG-SST (Res. 0312)",
            bloques,
        )
        return ArchivoPdf(
            contenido=contenido,
            nombre_archivo=nombre_archivo_reporte(
                "evaluacion-inicial",
                empresa.razon_social,
                auto.fecha,
            ),
        )
