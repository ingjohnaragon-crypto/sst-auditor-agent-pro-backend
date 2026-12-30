"""Rutas de indicadores de accidentalidad por empresa."""

from uuid import UUID

from fastapi import APIRouter, Depends
from fastapi import status as http_status

from src.application.dto.respuesta_error import RespuestaError
from src.application.dto.respuesta_indicadores import (
    RespuestaIndicadores,
    RespuestaPeriodoIndicador,
)
from src.application.dto.solicitud_indicadores import (
    SolicitudCalcularIndicadores,
    SolicitudGuardarPeriodoIndicador,
)
from src.application.services.servicio_indicadores_sst import ServicioIndicadoresSst
from src.domain.models.codigos_permiso import INDICADORES_CREAR, INDICADORES_VER
from src.domain.models.usuario import Usuario
from src.presentation.dependencies.autenticacion import requerir_permiso
from src.presentation.dependencies.indicadores import obtener_servicio_indicadores

RESPUESTAS_ERROR_COMUNES: dict[int | str, dict[str, object]] = {
    401: {"model": RespuestaError, "description": "Token inválido o ausente"},
    404: {"model": RespuestaError, "description": "Empresa no encontrada"},
    422: {"model": RespuestaError, "description": "Datos o valor estadístico inválido"},
}

router = APIRouter(prefix="/empresas/{empresa_id}/indicadores", tags=["Indicadores SST"])


@router.post(
    "/calcular",
    response_model=RespuestaIndicadores,
    responses={
        **RESPUESTAS_ERROR_COMUNES,
        403: {"model": RespuestaError, "description": "Rol sin permiso de escritura"},
    },
)
async def calcular_indicadores(
    empresa_id: UUID,
    solicitud: SolicitudCalcularIndicadores,
    _: Usuario = Depends(requerir_permiso(INDICADORES_CREAR)),
    servicio: ServicioIndicadoresSst = Depends(obtener_servicio_indicadores),
) -> RespuestaIndicadores:
    """Calcula frecuencia, severidad, proyección y meta. No persiste."""
    return await servicio.calcular(empresa_id, solicitud)


@router.post(
    "",
    status_code=http_status.HTTP_201_CREATED,
    response_model=RespuestaPeriodoIndicador,
    responses={
        **RESPUESTAS_ERROR_COMUNES,
        403: {"model": RespuestaError, "description": "Rol sin permiso de escritura"},
        409: {"model": RespuestaError, "description": "Período duplicado"},
    },
)
async def guardar_periodo(
    empresa_id: UUID,
    solicitud: SolicitudGuardarPeriodoIndicador,
    _: Usuario = Depends(requerir_permiso(INDICADORES_CREAR)),
    servicio: ServicioIndicadoresSst = Depends(obtener_servicio_indicadores),
) -> RespuestaPeriodoIndicador:
    """Guarda el período con el resultado calculado en el servidor."""
    return await servicio.guardar(empresa_id, solicitud)


@router.get(
    "",
    response_model=list[RespuestaPeriodoIndicador],
    responses=RESPUESTAS_ERROR_COMUNES,
)
async def listar_periodos(
    empresa_id: UUID,
    _: Usuario = Depends(requerir_permiso(INDICADORES_VER)),
    servicio: ServicioIndicadoresSst = Depends(obtener_servicio_indicadores),
) -> list[RespuestaPeriodoIndicador]:
    """Histórico de la empresa en orden cronológico."""
    return await servicio.listar(empresa_id)
