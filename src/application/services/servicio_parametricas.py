"""Consulta y publicación de parámetros normativos con vigencia."""

import logging
from datetime import UTC, date, datetime
from uuid import UUID

from src.application.dto.parametricas import (
    RespuestaImpactoVigencia,
    RespuestaParametroNormativo,
    RespuestaVigenciaActiva,
    RespuestaVigenciaParametro,
    SolicitudPublicarVigencia,
)
from src.application.mappers.mapper_parametricas import MapperParametricas
from src.domain.exceptions.parametricas import (
    DatosParametroInvalidosError,
    ParametroNoEncontradoError,
    VigenciaNoEncontradaError,
)
from src.domain.models.parametro_normativo import NORMAS_ORIGEN, ParametroNormativo
from src.domain.models.vigencia_parametro import VigenciaParametro
from src.domain.repositories.repositorio_parametro_normativo import RepositorioParametroNormativo
from src.domain.services.validacion_valor_parametro import validar_valor_parametro

logger = logging.getLogger(__name__)


class ServicioParametricas:
    """Casos de uso de listado, historial, impacto y publicación."""

    def __init__(self, repositorio: RepositorioParametroNormativo) -> None:
        self._repositorio = repositorio

    async def listar(self) -> list[RespuestaParametroNormativo]:
        hoy = datetime.now(UTC).date()
        resultado: list[RespuestaParametroNormativo] = []
        for parametro in await self._repositorio.listar():
            resultado.append(await self._con_vigencia_activa(parametro, hoy))
        return resultado

    async def obtener(self, codigo: str) -> RespuestaParametroNormativo:
        parametro = await self._exigir_parametro(codigo)
        return await self._con_vigencia_activa(parametro, datetime.now(UTC).date())

    async def listar_historial(self, codigo: str) -> list[RespuestaVigenciaParametro]:
        parametro = await self._exigir_parametro(codigo)
        if parametro.id is None:
            raise ParametroNoEncontradoError()
        historial = await self._repositorio.listar_historial(parametro.id)
        return [MapperParametricas.vigencia_a_respuesta(parametro, item) for item in historial]

    async def obtener_vigencia(self, codigo: str, vigencia_id: UUID) -> RespuestaVigenciaParametro:
        parametro = await self._exigir_parametro(codigo)
        vigencia = await self._repositorio.buscar_vigencia_por_id(vigencia_id)
        if vigencia is None or vigencia.parametro_id != parametro.id:
            raise VigenciaNoEncontradaError()
        return MapperParametricas.vigencia_a_respuesta(parametro, vigencia)

    async def listar_vigentes(self, norma: str) -> list[RespuestaVigenciaActiva]:
        norma_limpia = norma.strip().upper()
        if norma_limpia not in NORMAS_ORIGEN:
            raise DatosParametroInvalidosError(
                f"La norma de origen debe ser una de {', '.join(sorted(NORMAS_ORIGEN))}"
            )
        hoy = datetime.now(UTC).date()
        resultado: list[RespuestaVigenciaActiva] = []
        for parametro in await self._repositorio.listar_por_norma(norma_limpia):
            if parametro.id is None:
                continue
            vigencia = await self._repositorio.obtener_vigencia_activa(parametro.id, hoy)
            if vigencia is None:
                continue
            resultado.append(MapperParametricas.vigencia_activa_a_respuesta(parametro, vigencia))
        return resultado

    async def impacto(self, codigo: str) -> RespuestaImpactoVigencia:
        parametro = await self._exigir_parametro(codigo)
        if parametro.id is None:
            raise ParametroNoEncontradoError()
        historial = await self._repositorio.listar_historial(parametro.id)
        abierta = next((item for item in historial if item.esta_abierta), None)
        if abierta is None or abierta.id is None:
            return RespuestaImpactoVigencia(
                codigo=parametro.codigo,
                vigencia_id=None,
                autoevaluaciones=0,
                evaluaciones_riesgo=0,
                periodos_indicador=0,
            )
        autoevaluaciones, evaluaciones, periodos = await self._repositorio.contar_impacto(
            parametro.codigo, abierta.id
        )
        return RespuestaImpactoVigencia(
            codigo=parametro.codigo,
            vigencia_id=abierta.id,
            autoevaluaciones=autoevaluaciones,
            evaluaciones_riesgo=evaluaciones,
            periodos_indicador=periodos,
        )

    async def publicar(
        self,
        codigo: str,
        solicitud: SolicitudPublicarVigencia,
        publicada_por: UUID | None,
    ) -> RespuestaVigenciaParametro:
        parametro = await self._exigir_parametro(codigo)
        if parametro.id is None:
            raise ParametroNoEncontradoError()
        valor = validar_valor_parametro(parametro.codigo, solicitud.valor)
        vigencia = VigenciaParametro.crear(
            parametro_id=parametro.id,
            vigencia_desde=solicitud.vigencia_desde,
            valor=valor,
            publicada_por=publicada_por,
        )
        publicada = await self._repositorio.publicar(parametro.id, vigencia)
        logger.info(
            "Vigencia publicada usuario=%s codigo=%s vigencia_id=%s",
            publicada_por,
            parametro.codigo,
            publicada.id,
        )
        return MapperParametricas.vigencia_a_respuesta(parametro, publicada)

    async def _exigir_parametro(self, codigo: str) -> ParametroNormativo:
        parametro = await self._repositorio.buscar_por_codigo(codigo)
        if parametro is None:
            raise ParametroNoEncontradoError()
        return parametro

    async def _con_vigencia_activa(
        self, parametro: ParametroNormativo, fecha: date
    ) -> RespuestaParametroNormativo:
        vigencia = None
        if parametro.id is not None:
            vigencia = await self._repositorio.obtener_vigencia_activa(parametro.id, fecha)
        return MapperParametricas.parametro_a_respuesta(parametro, vigencia)
