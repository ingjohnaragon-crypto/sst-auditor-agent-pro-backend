"""Dependencias FastAPI de los reportes PDF SG-SST."""

from fastapi import Depends

from src.application.services.servicio_acta_copasst import ServicioActaCopasst
from src.application.services.servicio_autoevaluaciones import ServicioAutoevaluaciones
from src.application.services.servicio_empresas import ServicioEmpresas
from src.application.services.servicio_matriz_riesgos import ServicioMatrizRiesgos
from src.application.services.servicio_reporte_ejecutivo import ServicioReporteEjecutivo
from src.application.services.servicio_reporte_evaluacion_inicial import (
    ServicioReporteEvaluacionInicial,
)
from src.presentation.dependencies.autoevaluacion import (
    obtener_servicio_autoevaluaciones,
    obtener_servicio_empresas,
)
from src.presentation.dependencies.matriz_riesgo import obtener_servicio_matriz_riesgos


def obtener_servicio_reporte_evaluacion_inicial(
    servicio_autoevaluaciones: ServicioAutoevaluaciones = Depends(
        obtener_servicio_autoevaluaciones
    ),
    servicio_empresas: ServicioEmpresas = Depends(obtener_servicio_empresas),
) -> ServicioReporteEvaluacionInicial:
    return ServicioReporteEvaluacionInicial(
        servicio_autoevaluaciones=servicio_autoevaluaciones,
        servicio_empresas=servicio_empresas,
    )


def obtener_servicio_reporte_ejecutivo(
    servicio_empresas: ServicioEmpresas = Depends(obtener_servicio_empresas),
    servicio_autoevaluaciones: ServicioAutoevaluaciones = Depends(
        obtener_servicio_autoevaluaciones
    ),
    servicio_matriz: ServicioMatrizRiesgos = Depends(obtener_servicio_matriz_riesgos),
) -> ServicioReporteEjecutivo:
    return ServicioReporteEjecutivo(
        servicio_empresas=servicio_empresas,
        servicio_autoevaluaciones=servicio_autoevaluaciones,
        servicio_matriz=servicio_matriz,
    )


def obtener_servicio_acta_copasst(
    servicio_empresas: ServicioEmpresas = Depends(obtener_servicio_empresas),
) -> ServicioActaCopasst:
    return ServicioActaCopasst(servicio_empresas=servicio_empresas)
