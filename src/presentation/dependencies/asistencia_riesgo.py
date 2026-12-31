"""Dependencias de asistencia para valoración del riesgo y consulta normativa."""

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.services.servicio_asistencia_riesgo import ServicioAsistenciaRiesgo
from src.application.services.servicio_consulta_normativa import ServicioConsultaNormativa
from src.domain.ports.proveedor_modelo import ProveedorModelo
from src.domain.repositories.repositorio_consulta_normativa import RepositorioConsultaNormativa
from src.domain.repositories.repositorio_control_riesgo import RepositorioControlRiesgo
from src.domain.repositories.repositorio_empresa import RepositorioEmpresa
from src.domain.repositories.repositorio_evaluacion_riesgo import RepositorioEvaluacionRiesgo
from src.domain.repositories.repositorio_parametro_normativo import RepositorioParametroNormativo
from src.domain.repositories.repositorio_peligro import RepositorioPeligro
from src.domain.repositories.repositorio_proceso_actividad import RepositorioProcesoActividad
from src.domain.repositories.repositorio_solicitud_sugerencia import (
    RepositorioSolicitudSugerencia,
)
from src.infrastructure.config.settings import get_settings
from src.infrastructure.database.sesion import obtener_sesion
from src.infrastructure.modelo.proveedor_modelo_http import (
    ProveedorModeloHttp,
    ProveedorModeloNoConfigurado,
)
from src.infrastructure.repositories.repositorio_consulta_normativa_sqlalchemy import (
    RepositorioConsultaNormativaSQLAlchemy,
)
from src.infrastructure.repositories.repositorio_solicitud_sugerencia_sqlalchemy import (
    RepositorioSolicitudSugerenciaSQLAlchemy,
)
from src.presentation.dependencies.autoevaluacion import obtener_repositorio_empresa
from src.presentation.dependencies.matriz_riesgo import (
    obtener_repositorio_control,
    obtener_repositorio_evaluacion,
    obtener_repositorio_parametro,
    obtener_repositorio_peligro,
    obtener_repositorio_proceso,
)


def obtener_proveedor_modelo() -> ProveedorModelo:
    """HTTP si hay variables; si faltan, el doble corta con 503 sin red."""
    settings = get_settings()
    if not settings.modelo_configurado:
        return ProveedorModeloNoConfigurado()
    return ProveedorModeloHttp(settings)


def obtener_repositorio_solicitud_sugerencia(
    sesion: AsyncSession = Depends(obtener_sesion),
) -> RepositorioSolicitudSugerencia:
    return RepositorioSolicitudSugerenciaSQLAlchemy(sesion)


def obtener_repositorio_consulta_normativa(
    sesion: AsyncSession = Depends(obtener_sesion),
) -> RepositorioConsultaNormativa:
    return RepositorioConsultaNormativaSQLAlchemy(sesion)


def obtener_servicio_asistencia_riesgo(
    repositorio_peligro: RepositorioPeligro = Depends(obtener_repositorio_peligro),
    repositorio_proceso: RepositorioProcesoActividad = Depends(obtener_repositorio_proceso),
    repositorio_evaluacion: RepositorioEvaluacionRiesgo = Depends(obtener_repositorio_evaluacion),
    repositorio_control: RepositorioControlRiesgo = Depends(obtener_repositorio_control),
    repositorio_solicitud: RepositorioSolicitudSugerencia = Depends(
        obtener_repositorio_solicitud_sugerencia
    ),
    proveedor_modelo: ProveedorModelo = Depends(obtener_proveedor_modelo),
    repositorio_parametro: RepositorioParametroNormativo = Depends(obtener_repositorio_parametro),
) -> ServicioAsistenciaRiesgo:
    return ServicioAsistenciaRiesgo(
        repositorio_peligro=repositorio_peligro,
        repositorio_proceso=repositorio_proceso,
        repositorio_evaluacion=repositorio_evaluacion,
        repositorio_control=repositorio_control,
        repositorio_solicitud=repositorio_solicitud,
        proveedor_modelo=proveedor_modelo,
        repositorio_parametro=repositorio_parametro,
    )


def obtener_servicio_consulta_normativa(
    repositorio_empresa: RepositorioEmpresa = Depends(obtener_repositorio_empresa),
    repositorio_consulta: RepositorioConsultaNormativa = Depends(
        obtener_repositorio_consulta_normativa
    ),
    proveedor_modelo: ProveedorModelo = Depends(obtener_proveedor_modelo),
) -> ServicioConsultaNormativa:
    return ServicioConsultaNormativa(
        repositorio_empresa=repositorio_empresa,
        repositorio_consulta=repositorio_consulta,
        proveedor_modelo=proveedor_modelo,
    )
