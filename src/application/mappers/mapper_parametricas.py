"""Transformación de parámetros y vigencias a DTOs."""

from src.application.dto.parametricas import (
    RespuestaParametroNormativo,
    RespuestaVigenciaActiva,
    RespuestaVigenciaParametro,
)
from src.domain.exceptions.parametricas import (
    ParametroNoEncontradoError,
    VigenciaNoEncontradaError,
)
from src.domain.models.parametro_normativo import ParametroNormativo
from src.domain.models.vigencia_parametro import VigenciaParametro


class MapperParametricas:
    """Mapper estático dominio → DTO de paramétricas."""

    @staticmethod
    def vigencia_a_respuesta(
        parametro: ParametroNormativo, vigencia: VigenciaParametro
    ) -> RespuestaVigenciaParametro:
        if vigencia.id is None:
            raise VigenciaNoEncontradaError()
        if parametro.id is None:
            raise ParametroNoEncontradoError()
        return RespuestaVigenciaParametro(
            id=vigencia.id,
            parametro_id=parametro.id,
            codigo=parametro.codigo,
            vigencia_desde=vigencia.vigencia_desde,
            vigencia_hasta=vigencia.vigencia_hasta,
            valor=vigencia.valor,
            publicada_por=vigencia.publicada_por,
            publicada_en=vigencia.publicada_en,
            usada=vigencia.usada,
        )

    @staticmethod
    def parametro_a_respuesta(
        parametro: ParametroNormativo, vigencia: VigenciaParametro | None
    ) -> RespuestaParametroNormativo:
        if parametro.id is None:
            raise ParametroNoEncontradoError()
        activa = (
            MapperParametricas.vigencia_a_respuesta(parametro, vigencia)
            if vigencia is not None
            else None
        )
        return RespuestaParametroNormativo(
            id=parametro.id,
            codigo=parametro.codigo,
            norma_origen=parametro.norma_origen,
            nombre=parametro.nombre,
            vigencia_activa=activa,
        )

    @staticmethod
    def vigencia_activa_a_respuesta(
        parametro: ParametroNormativo, vigencia: VigenciaParametro
    ) -> RespuestaVigenciaActiva:
        if vigencia.id is None:
            raise VigenciaNoEncontradaError()
        return RespuestaVigenciaActiva(
            codigo=parametro.codigo,
            norma_origen=parametro.norma_origen,
            vigencia_id=vigencia.id,
            vigencia_desde=vigencia.vigencia_desde,
            vigencia_hasta=vigencia.vigencia_hasta,
            valor=vigencia.valor,
        )
