"""Orquesta el dominio de accidentalidad. No reimplementa las fórmulas."""

from decimal import Decimal
from uuid import UUID

from src.application.dto.respuesta_indicadores import (
    RespuestaIndicadores,
    RespuestaPeriodoIndicador,
)
from src.application.dto.solicitud_indicadores import (
    SolicitudCalcularIndicadores,
    SolicitudGuardarPeriodoIndicador,
)
from src.domain.exceptions.autoevaluacion import EmpresaNoEncontradaError
from src.domain.exceptions.indicadores_sst import PeriodoIndicadorDuplicadoError
from src.domain.models.periodo_indicador import PeriodoIndicador
from src.domain.repositories.repositorio_empresa import RepositorioEmpresa
from src.domain.repositories.repositorio_periodos_indicador import RepositorioPeriodosIndicador
from src.domain.services.calculos_estadisticos_sst import (
    ResultadoMetaAnual,
    calcular_tasa_frecuencia,
    calcular_tasa_severidad,
    comparar_meta_anual,
    proyectar_valor_anual,
)


class ServicioIndicadoresSst:
    def __init__(
        self,
        repositorio_empresa: RepositorioEmpresa,
        repositorio_periodos: RepositorioPeriodosIndicador,
    ) -> None:
        self._empresas = repositorio_empresa
        self._periodos = repositorio_periodos

    async def calcular(
        self,
        empresa_id: UUID,
        solicitud: SolicitudCalcularIndicadores,
    ) -> RespuestaIndicadores:
        await self._exigir_empresa(empresa_id)
        tasa_frecuencia, tasa_severidad, meta_frecuencia, meta_severidad = self._calcular(solicitud)
        return RespuestaIndicadores.desde_calculo(
            tasa_frecuencia=tasa_frecuencia,
            tasa_severidad=tasa_severidad,
            meta_frecuencia=meta_frecuencia,
            meta_severidad=meta_severidad,
        )

    async def guardar(
        self,
        empresa_id: UUID,
        solicitud: SolicitudGuardarPeriodoIndicador,
    ) -> RespuestaPeriodoIndicador:
        await self._exigir_empresa(empresa_id)
        if await self._periodos.existe(empresa_id, solicitud.anio, solicitud.mes):
            raise PeriodoIndicadorDuplicadoError()
        tasa_frecuencia, tasa_severidad, meta_frecuencia, meta_severidad = self._calcular(solicitud)
        periodo = PeriodoIndicador.crear(
            empresa_id=empresa_id,
            anio=solicitud.anio,
            mes=solicitud.mes,
            numero_accidentes=solicitud.numero_accidentes,
            dias_incapacidad=solicitud.dias_incapacidad,
            dias_cargados=solicitud.dias_cargados,
            horas_trabajadas=solicitud.horas_trabajadas,
            periodos_transcurridos=solicitud.periodos_transcurridos,
            periodos_totales=solicitud.periodos_totales,
            tasa_frecuencia=tasa_frecuencia,
            tasa_severidad=tasa_severidad,
            frecuencia_proyectada=meta_frecuencia.valor_proyectado,
            severidad_proyectada=meta_severidad.valor_proyectado,
            meta_frecuencia=meta_frecuencia,
            meta_severidad=meta_severidad,
        )
        guardado = await self._periodos.guardar(periodo)
        return RespuestaPeriodoIndicador.desde_periodo(guardado)

    async def listar(self, empresa_id: UUID) -> list[RespuestaPeriodoIndicador]:
        await self._exigir_empresa(empresa_id)
        periodos = await self._periodos.listar_por_empresa(empresa_id)
        return [RespuestaPeriodoIndicador.desde_periodo(periodo) for periodo in periodos]

    async def _exigir_empresa(self, empresa_id: UUID) -> None:
        if await self._empresas.buscar_por_id(empresa_id) is None:
            raise EmpresaNoEncontradaError()

    @staticmethod
    def _calcular(
        solicitud: SolicitudCalcularIndicadores,
    ) -> tuple[Decimal, Decimal, ResultadoMetaAnual, ResultadoMetaAnual]:
        tasa_frecuencia = calcular_tasa_frecuencia(
            solicitud.numero_accidentes,
            solicitud.horas_trabajadas,
        )
        tasa_severidad = calcular_tasa_severidad(
            solicitud.dias_incapacidad,
            solicitud.dias_cargados,
            solicitud.horas_trabajadas,
        )
        meta_frecuencia = comparar_meta_anual(
            proyectar_valor_anual(
                tasa_frecuencia,
                solicitud.periodos_transcurridos,
                solicitud.periodos_totales,
            ),
            solicitud.meta_frecuencia,
            solicitud.sentido_frecuencia,
        )
        meta_severidad = comparar_meta_anual(
            proyectar_valor_anual(
                tasa_severidad,
                solicitud.periodos_transcurridos,
                solicitud.periodos_totales,
            ),
            solicitud.meta_severidad,
            solicitud.sentido_severidad,
        )
        return tasa_frecuencia, tasa_severidad, meta_frecuencia, meta_severidad
