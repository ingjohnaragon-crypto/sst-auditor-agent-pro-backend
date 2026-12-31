"""Rutas de sugerencias de valoración, controles y consulta normativa."""

from uuid import UUID

from fastapi import APIRouter, Depends

from src.application.dto.asistencia_riesgo import (
    RespuestaConsultaNormativa,
    RespuestaSugerenciaControles,
    RespuestaSugerenciaValoracion,
    SolicitudConsultaNormativa,
)
from src.application.dto.respuesta_error import RespuestaError
from src.application.services.servicio_asistencia_riesgo import ServicioAsistenciaRiesgo
from src.application.services.servicio_consulta_normativa import ServicioConsultaNormativa
from src.domain.models.codigos_permiso import (
    CONSULTA_NORMATIVA_VER,
    MATRIZ_RIESGOS_CREAR,
    MATRIZ_RIESGOS_EDITAR,
)
from src.domain.models.usuario import Usuario
from src.presentation.dependencies.asistencia_riesgo import (
    obtener_servicio_asistencia_riesgo,
    obtener_servicio_consulta_normativa,
)
from src.presentation.dependencies.autenticacion import requerir_permiso

RESPUESTAS_ERROR_COMUNES: dict[int | str, dict[str, object]] = {
    401: {"model": RespuestaError, "description": "Token inválido o ausente (TOKEN_INVALIDO)"},
    403: {"model": RespuestaError, "description": "Permiso insuficiente (ACCESO_DENEGADO)"},
    404: {"model": RespuestaError, "description": "Recurso no encontrado"},
    422: {"model": RespuestaError, "description": "Sugerencia inválida (SUGERENCIA_INVALIDA)"},
    503: {
        "model": RespuestaError,
        "description": "Proveedor del modelo no disponible (PROVEEDOR_MODELO_NO_DISPONIBLE)",
    },
}

router = APIRouter(tags=["Asistencia para valoración del riesgo"])


@router.post(
    "/peligros/{peligro_id}/sugerencias/valoracion",
    response_model=RespuestaSugerenciaValoracion,
    responses=RESPUESTAS_ERROR_COMUNES,
    summary="Sugiere ND, NE y NC sin persistir la evaluación",
)
async def sugerir_valoracion(
    peligro_id: UUID,
    escritor: Usuario = Depends(requerir_permiso(MATRIZ_RIESGOS_EDITAR)),
    servicio: ServicioAsistenciaRiesgo = Depends(obtener_servicio_asistencia_riesgo),
) -> RespuestaSugerenciaValoracion:
    return await servicio.sugerir_valoracion(escritor, peligro_id)


@router.post(
    "/evaluaciones-riesgo/{evaluacion_id}/sugerencias/controles",
    response_model=RespuestaSugerenciaControles,
    responses=RESPUESTAS_ERROR_COMUNES,
    summary="Sugiere controles y cita sin persistirlos",
)
async def sugerir_controles(
    evaluacion_id: UUID,
    escritor: Usuario = Depends(requerir_permiso(MATRIZ_RIESGOS_CREAR)),
    servicio: ServicioAsistenciaRiesgo = Depends(obtener_servicio_asistencia_riesgo),
) -> RespuestaSugerenciaControles:
    return await servicio.sugerir_controles(escritor, evaluacion_id)


@router.post(
    "/empresas/{empresa_id}/consultas-normativas",
    response_model=RespuestaConsultaNormativa,
    responses={
        401: RESPUESTAS_ERROR_COMUNES[401],
        404: RESPUESTAS_ERROR_COMUNES[404],
        422: RESPUESTAS_ERROR_COMUNES[422],
        503: RESPUESTAS_ERROR_COMUNES[503],
    },
    summary="Consulta normativa de apoyo; no escribe matriz ni diagnóstico",
)
async def consultar_normativa(
    empresa_id: UUID,
    solicitud: SolicitudConsultaNormativa,
    usuario: Usuario = Depends(requerir_permiso(CONSULTA_NORMATIVA_VER)),
    servicio: ServicioConsultaNormativa = Depends(obtener_servicio_consulta_normativa),
) -> RespuestaConsultaNormativa:
    return await servicio.consultar(usuario, empresa_id, solicitud)
