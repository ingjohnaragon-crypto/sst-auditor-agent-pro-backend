"""Casos de uso de sugerencia de valoración y controles. No persiste la matriz."""

from __future__ import annotations

import logging
from uuid import UUID

from src.application.dto.asistencia_riesgo import (
    RespuestaCitaNormativa,
    RespuestaControlSugerido,
    RespuestaSugerenciaControles,
    RespuestaSugerenciaValoracion,
)
from src.application.services.cargar_escalas_gtc45 import cargar_escalas_gtc45
from src.application.services.prompts_asistencia import (
    INSTRUCCION_CONTROLES,
    instruccion_valoracion,
)
from src.domain.exceptions.matriz_riesgo import (
    EvaluacionNoEncontradaError,
    PeligroNoEncontradoError,
    ProcesoNoEncontradoError,
)
from src.domain.models.solicitud_sugerencia import SolicitudSugerencia, TipoSolicitudSugerencia
from src.domain.models.usuario import Usuario
from src.domain.ports.proveedor_modelo import ProveedorModelo
from src.domain.repositories.repositorio_control_riesgo import RepositorioControlRiesgo
from src.domain.repositories.repositorio_evaluacion_riesgo import RepositorioEvaluacionRiesgo
from src.domain.repositories.repositorio_parametro_normativo import RepositorioParametroNormativo
from src.domain.repositories.repositorio_peligro import RepositorioPeligro
from src.domain.repositories.repositorio_proceso_actividad import RepositorioProcesoActividad
from src.domain.repositories.repositorio_solicitud_sugerencia import RepositorioSolicitudSugerencia
from src.domain.services.validacion_sugerencia import (
    extraer_objeto_json,
    validar_sugerencia_controles,
    validar_sugerencia_valoracion,
)

logger = logging.getLogger(__name__)


class ServicioAsistenciaRiesgo:
    """Propone ND/NE/NC o controles; el auditor confirma por el API de la matriz."""

    def __init__(
        self,
        repositorio_peligro: RepositorioPeligro,
        repositorio_proceso: RepositorioProcesoActividad,
        repositorio_evaluacion: RepositorioEvaluacionRiesgo,
        repositorio_control: RepositorioControlRiesgo,
        repositorio_solicitud: RepositorioSolicitudSugerencia,
        proveedor_modelo: ProveedorModelo,
        repositorio_parametro: RepositorioParametroNormativo | None = None,
    ) -> None:
        self._peligros = repositorio_peligro
        self._procesos = repositorio_proceso
        self._evaluaciones = repositorio_evaluacion
        self._controles = repositorio_control
        self._solicitudes = repositorio_solicitud
        self._proveedor = proveedor_modelo
        self._parametros = repositorio_parametro

    async def sugerir_valoracion(
        self,
        usuario: Usuario,
        peligro_id: UUID,
    ) -> RespuestaSugerenciaValoracion:
        peligro = await self._peligros.buscar_por_id(peligro_id)
        if peligro is None:
            raise PeligroNoEncontradoError()
        proceso = await self._procesos.buscar_por_id(peligro.proceso_actividad_id)
        if proceso is None:
            raise ProcesoNoEncontradoError()

        contexto = (
            f"clasificacion={peligro.clasificacion.value}; "
            f"descripcion={peligro.descripcion}; "
            f"efectos_posibles={peligro.efectos_posibles or ''}"
        )
        logger.info(
            "Solicitud de sugerencia usuario_id=%s peligro_id=%s tipo=VALORACION",
            usuario.id,
            peligro_id,
        )
        escalas = await cargar_escalas_gtc45(self._parametros)
        crudo = await self._proveedor.completar(instruccion_valoracion(escalas), contexto)
        nd, ne, nc, justificacion = validar_sugerencia_valoracion(
            extraer_objeto_json(crudo),
            escalas=escalas,
        )

        await self._solicitudes.guardar(
            SolicitudSugerencia.crear(
                usuario_id=_id_usuario(usuario),
                empresa_id=proceso.empresa_id,
                tipo=TipoSolicitudSugerencia.VALORACION,
                peligro_id=peligro_id,
            )
        )
        return RespuestaSugerenciaValoracion(
            nivel_deficiencia=nd,
            nivel_exposicion=ne,
            nivel_consecuencia=nc,
            justificacion=justificacion,
            requiere_confirmacion=True,
        )

    async def sugerir_controles(
        self,
        usuario: Usuario,
        evaluacion_id: UUID,
    ) -> RespuestaSugerenciaControles:
        evaluacion = await self._evaluaciones.buscar_por_id(evaluacion_id)
        if evaluacion is None:
            raise EvaluacionNoEncontradaError()
        peligro = await self._peligros.buscar_por_id(evaluacion.peligro_id)
        if peligro is None:
            raise PeligroNoEncontradoError()
        proceso = await self._procesos.buscar_por_id(peligro.proceso_actividad_id)
        if proceso is None:
            raise ProcesoNoEncontradoError()

        contexto = (
            f"clasificacion={peligro.clasificacion.value}; "
            f"descripcion={peligro.descripcion}; "
            f"efectos_posibles={peligro.efectos_posibles or ''}; "
            f"nivel_deficiencia={evaluacion.nivel_deficiencia}; "
            f"nivel_exposicion={evaluacion.nivel_exposicion}; "
            f"nivel_consecuencia={evaluacion.nivel_consecuencia}; "
            f"nivel_riesgo={evaluacion.nivel_riesgo}"
        )
        logger.info(
            "Solicitud de sugerencia usuario_id=%s evaluacion_id=%s tipo=CONTROLES",
            usuario.id,
            evaluacion_id,
        )
        crudo = await self._proveedor.completar(INSTRUCCION_CONTROLES, contexto)
        controles, cita = validar_sugerencia_controles(
            extraer_objeto_json(crudo),
            peligro.clasificacion,
        )

        await self._solicitudes.guardar(
            SolicitudSugerencia.crear(
                usuario_id=_id_usuario(usuario),
                empresa_id=proceso.empresa_id,
                tipo=TipoSolicitudSugerencia.CONTROLES,
                peligro_id=peligro.id,
                evaluacion_id=evaluacion_id,
            )
        )
        return RespuestaSugerenciaControles(
            controles=[
                RespuestaControlSugerido(tipo=tipo.value, descripcion=descripcion)
                for tipo, descripcion in controles
            ],
            cita=RespuestaCitaNormativa(
                norma=cita.norma,
                articulo=cita.articulo,
                texto=cita.texto,
            ),
            requiere_confirmacion=True,
        )


def _id_usuario(usuario: Usuario) -> UUID:
    if usuario.id is None:
        raise PeligroNoEncontradoError("El usuario autenticado no tiene identificador")
    return usuario.id
