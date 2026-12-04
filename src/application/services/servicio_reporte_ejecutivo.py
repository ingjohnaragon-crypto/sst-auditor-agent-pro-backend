"""Genera el PDF de reporte ejecutivo SST (SP-270)."""

from uuid import UUID

from src.application.dto.matriz_riesgo import RespuestaMatrizRiesgos
from src.application.services.servicio_autoevaluaciones import ServicioAutoevaluaciones
from src.application.services.servicio_empresas import ServicioEmpresas
from src.application.services.servicio_matriz_riesgos import ServicioMatrizRiesgos
from src.application.services.utilidades_pdf import (
    ArchivoPdf,
    construir_documento_pdf,
    nombre_archivo_reporte,
)


class ServicioReporteEjecutivo:
    """Compone empresa + puntaje 0312 + matriz persistida. No recalcula GTC 45."""

    def __init__(
        self,
        servicio_empresas: ServicioEmpresas,
        servicio_autoevaluaciones: ServicioAutoevaluaciones,
        servicio_matriz: ServicioMatrizRiesgos,
    ) -> None:
        self._empresas = servicio_empresas
        self._autoevaluaciones = servicio_autoevaluaciones
        self._matriz = servicio_matriz

    async def generar(self, empresa_id: UUID) -> ArchivoPdf:
        empresa = await self._empresas.obtener(empresa_id)
        matriz = await self._matriz.obtener_matriz(empresa_id)
        conteos = self._contar_niveles(matriz)

        historico = await self._autoevaluaciones.listar_por_empresa(empresa_id)
        finalizadas = [a for a in historico if a.puntaje_total is not None]
        requiere_plan = False
        puntaje_texto = "Sin evaluación finalizada"
        if finalizadas:
            elegida = max(finalizadas, key=lambda a: (a.fecha, a.fecha_creacion))
            # listar no trae puntaje en algunos caminos; obtener detalle
            detalle = await self._autoevaluaciones.obtener(elegida.id)
            if detalle.puntaje_total is not None:
                puntaje_texto = str(detalle.puntaje_total)
                requiere_plan = detalle.requiere_plan_mejora

        filas_peligros: list[list[str]] = [
            ["Proceso", "Peligro", "ND", "NE", "NC", "NP", "NR", "Nivel"],
        ]
        for proceso_nodo in matriz.procesos:
            nombre_proceso = proceso_nodo.proceso.nombre
            for peligro_nodo in proceso_nodo.peligros:
                evaluacion = peligro_nodo.evaluacion
                if evaluacion is None:
                    filas_peligros.append(
                        [
                            nombre_proceso,
                            peligro_nodo.peligro.descripcion[:60],
                            "-",
                            "-",
                            "-",
                            "-",
                            "-",
                            "-",
                        ]
                    )
                    continue
                filas_peligros.append(
                    [
                        nombre_proceso,
                        peligro_nodo.peligro.descripcion[:60],
                        str(evaluacion.nivel_deficiencia),
                        str(evaluacion.nivel_exposicion),
                        str(evaluacion.nivel_consecuencia),
                        str(evaluacion.nivel_probabilidad),
                        str(evaluacion.nivel_riesgo),
                        evaluacion.interpretacion_nr,
                    ]
                )

        bloques: list[str | list[list[str]]] = [
            f"Empresa: {empresa.razon_social}",
            f"NIT: {empresa.nit}",
            f"Actividad económica: {empresa.actividad_economica}",
            f"Puntaje 0312: {puntaje_texto}",
            f"Requiere plan de mejora: {'Sí' if requiere_plan else 'No'}",
            "",
            "Distribución de riesgos por nivel (GTC 45)",
            [
                ["Nivel I", "Nivel II", "Nivel III", "Nivel IV"],
                [
                    str(conteos["I"]),
                    str(conteos["II"]),
                    str(conteos["III"]),
                    str(conteos["IV"]),
                ],
            ],
            "Tabla de peligros",
            filas_peligros,
        ]

        contenido = construir_documento_pdf("Reporte ejecutivo SG-SST", bloques)
        return ArchivoPdf(
            contenido=contenido,
            nombre_archivo=nombre_archivo_reporte(
                "reporte-ejecutivo",
                empresa.razon_social,
            ),
        )

    @staticmethod
    def _contar_niveles(matriz: RespuestaMatrizRiesgos) -> dict[str, int]:
        """Cuenta interpretacion_nr ya persistida; no llama a interpretar_nr."""
        conteos = {"I": 0, "II": 0, "III": 0, "IV": 0}
        for proceso_nodo in matriz.procesos:
            for peligro_nodo in proceso_nodo.peligros:
                evaluacion = peligro_nodo.evaluacion
                if evaluacion is None:
                    continue
                nivel = evaluacion.interpretacion_nr
                if nivel in conteos:
                    conteos[nivel] += 1
        return conteos
