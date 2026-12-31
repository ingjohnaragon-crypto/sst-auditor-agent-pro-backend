"""Rutas de consulta y publicación de parámetros normativos."""

from uuid import UUID

from fastapi import APIRouter, Depends
from fastapi import status as http_status

from src.application.dto.parametricas import (
    RespuestaImpactoVigencia,
    RespuestaParametroNormativo,
    RespuestaVigenciaActiva,
    RespuestaVigenciaParametro,
    SolicitudPublicarVigencia,
)
from src.application.dto.respuesta_error import RespuestaError
from src.application.services.servicio_parametricas import ServicioParametricas
from src.domain.models.codigos_permiso import PARAMETRICAS_PUBLICAR, PARAMETRICAS_VER
from src.domain.models.usuario import Usuario
from src.presentation.dependencies.autenticacion import requerir_permiso
from src.presentation.dependencies.parametricas import (
    obtener_servicio_parametricas,
    requerir_permiso_vigentes,
)

RESPUESTAS_ERROR: dict[int | str, dict[str, object]] = {
    401: {"model": RespuestaError, "description": "Token inválido o ausente"},
    403: {"model": RespuestaError, "description": "ACCESO_DENEGADO"},
    404: {"model": RespuestaError, "description": "Parámetro o vigencia no encontrados"},
    409: {"model": RespuestaError, "description": "Solape, vigencia abierta o en uso"},
    422: {"model": RespuestaError, "description": "Valor o fecha de vigencia inválidos"},
}

router = APIRouter(prefix="/parametricas", tags=["Paramétricas"])


@router.get(
    "/vigentes/{norma}",
    response_model=list[RespuestaVigenciaActiva],
    responses=RESPUESTAS_ERROR,
)
async def listar_vigentes(
    norma: str,
    _: Usuario = Depends(requerir_permiso_vigentes),
    servicio: ServicioParametricas = Depends(obtener_servicio_parametricas),
) -> list[RespuestaVigenciaActiva]:
    """Lista las vigencias activas de una norma. No exige parametricas.ver."""
    return await servicio.listar_vigentes(norma)


@router.get(
    "",
    response_model=list[RespuestaParametroNormativo],
    responses=RESPUESTAS_ERROR,
)
async def listar_parametricas(
    _: Usuario = Depends(requerir_permiso(PARAMETRICAS_VER)),
    servicio: ServicioParametricas = Depends(obtener_servicio_parametricas),
) -> list[RespuestaParametroNormativo]:
    """Lista parámetros con su vigencia activa."""
    return await servicio.listar()


@router.get(
    "/{codigo}",
    response_model=RespuestaParametroNormativo,
    responses=RESPUESTAS_ERROR,
)
async def obtener_parametrica(
    codigo: str,
    _: Usuario = Depends(requerir_permiso(PARAMETRICAS_VER)),
    servicio: ServicioParametricas = Depends(obtener_servicio_parametricas),
) -> RespuestaParametroNormativo:
    """Devuelve un parámetro y su vigencia activa."""
    return await servicio.obtener(codigo)


@router.get(
    "/{codigo}/vigencias",
    response_model=list[RespuestaVigenciaParametro],
    responses=RESPUESTAS_ERROR,
)
async def listar_historial(
    codigo: str,
    _: Usuario = Depends(requerir_permiso(PARAMETRICAS_VER)),
    servicio: ServicioParametricas = Depends(obtener_servicio_parametricas),
) -> list[RespuestaVigenciaParametro]:
    """Historial de vigencias del parámetro."""
    return await servicio.listar_historial(codigo)


@router.get(
    "/{codigo}/vigencias/{vigencia_id}",
    response_model=RespuestaVigenciaParametro,
    responses=RESPUESTAS_ERROR,
)
async def obtener_vigencia(
    codigo: str,
    vigencia_id: UUID,
    _: Usuario = Depends(requerir_permiso(PARAMETRICAS_VER)),
    servicio: ServicioParametricas = Depends(obtener_servicio_parametricas),
) -> RespuestaVigenciaParametro:
    """Devuelve una vigencia del parámetro."""
    return await servicio.obtener_vigencia(codigo, vigencia_id)


@router.get(
    "/{codigo}/impacto",
    response_model=RespuestaImpactoVigencia,
    responses=RESPUESTAS_ERROR,
)
async def obtener_impacto(
    codigo: str,
    _: Usuario = Depends(requerir_permiso(PARAMETRICAS_VER)),
    servicio: ServicioParametricas = Depends(obtener_servicio_parametricas),
) -> RespuestaImpactoVigencia:
    """Cuenta evaluaciones y períodos que conservarían la vigencia abierta."""
    return await servicio.impacto(codigo)


@router.post(
    "/{codigo}/vigencias",
    response_model=RespuestaVigenciaParametro,
    status_code=http_status.HTTP_201_CREATED,
    responses=RESPUESTAS_ERROR,
)
async def publicar_vigencia(
    codigo: str,
    solicitud: SolicitudPublicarVigencia,
    usuario: Usuario = Depends(requerir_permiso(PARAMETRICAS_PUBLICAR)),
    servicio: ServicioParametricas = Depends(obtener_servicio_parametricas),
) -> RespuestaVigenciaParametro:
    """Publica una vigencia nueva y cierra la abierta el día anterior."""
    return await servicio.publicar(codigo, solicitud, usuario.id)
