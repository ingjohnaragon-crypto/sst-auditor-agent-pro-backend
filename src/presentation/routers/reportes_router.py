"""Endpoints de descarga de reportes PDF del SG-SST (SP-246)."""

from uuid import UUID

from fastapi import APIRouter, Depends
from fastapi import status as http_status
from fastapi.responses import Response

from src.application.dto.respuesta_error import RespuestaError
from src.application.services.servicio_acta_copasst import ServicioActaCopasst
from src.application.services.servicio_reporte_ejecutivo import ServicioReporteEjecutivo
from src.application.services.servicio_reporte_evaluacion_inicial import (
    ServicioReporteEvaluacionInicial,
)
from src.application.services.utilidades_pdf import sanitizar_nombre_descarga
from src.domain.models.codigos_permiso import (
    DIAGNOSTICO_DESCARGAR,
    DOCUMENTOS_DESCARGAR,
    INICIO_DESCARGAR,
)
from src.domain.models.usuario import Usuario
from src.presentation.dependencies.autenticacion import requerir_permiso
from src.presentation.dependencies.reporte_pdf import (
    obtener_servicio_acta_copasst,
    obtener_servicio_reporte_ejecutivo,
    obtener_servicio_reporte_evaluacion_inicial,
)

RESPUESTAS_COMUNES: dict[int | str, dict[str, object]] = {
    401: {
        "model": RespuestaError,
        "description": "Token inválido o ausente (TOKEN_INVALIDO)",
    },
    404: {
        "model": RespuestaError,
        "description": "Recurso no encontrado",
    },
}

router_autoevaluaciones = APIRouter(prefix="/autoevaluaciones", tags=["Reportes"])
router_empresas = APIRouter(prefix="/empresas", tags=["Reportes"])


def _respuesta_pdf(contenido: bytes, nombre_archivo: str) -> Response:
    nombre_seguro = sanitizar_nombre_descarga(nombre_archivo)
    return Response(
        content=contenido,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{nombre_seguro}"'},
    )


@router_autoevaluaciones.get(
    "/{autoevaluacion_id}/reporte-evaluacion-inicial",
    status_code=http_status.HTTP_200_OK,
    responses={
        **RESPUESTAS_COMUNES,
        409: {
            "model": RespuestaError,
            "description": "Autoevaluación no finalizada (AUTOEVALUACION_NO_FINALIZADA)",
        },
    },
    summary="PDF de evaluación inicial Res. 0312",
    response_class=Response,
)
async def descargar_reporte_evaluacion_inicial(
    autoevaluacion_id: UUID,
    _usuario: Usuario = Depends(requerir_permiso(DIAGNOSTICO_DESCARGAR)),
    servicio: ServicioReporteEvaluacionInicial = Depends(
        obtener_servicio_reporte_evaluacion_inicial
    ),
) -> Response:
    """Cualquier rol autenticado, incluido CONSULTA. No recalcula el motor."""
    archivo = await servicio.generar(autoevaluacion_id)
    return _respuesta_pdf(archivo.contenido, archivo.nombre_archivo)


@router_empresas.get(
    "/{empresa_id}/reporte-ejecutivo",
    status_code=http_status.HTTP_200_OK,
    responses=RESPUESTAS_COMUNES,
    summary="PDF de reporte ejecutivo SST",
    response_class=Response,
)
async def descargar_reporte_ejecutivo(
    empresa_id: UUID,
    _usuario: Usuario = Depends(requerir_permiso(INICIO_DESCARGAR)),
    servicio: ServicioReporteEjecutivo = Depends(obtener_servicio_reporte_ejecutivo),
) -> Response:
    """Incluye puntaje 0312 vigente y tabla GTC 45 persistida."""
    archivo = await servicio.generar(empresa_id)
    return _respuesta_pdf(archivo.contenido, archivo.nombre_archivo)


@router_empresas.get(
    "/{empresa_id}/acta-copasst",
    status_code=http_status.HTTP_200_OK,
    responses=RESPUESTAS_COMUNES,
    summary="Plantilla PDF de acta COPASST",
    response_class=Response,
)
async def descargar_acta_copasst(
    empresa_id: UUID,
    _usuario: Usuario = Depends(requerir_permiso(DOCUMENTOS_DESCARGAR)),
    servicio: ServicioActaCopasst = Depends(obtener_servicio_acta_copasst),
) -> Response:
    """Datos de empresa y firmas en blanco; no inventa nombres."""
    archivo = await servicio.generar(empresa_id)
    return _respuesta_pdf(archivo.contenido, archivo.nombre_archivo)
