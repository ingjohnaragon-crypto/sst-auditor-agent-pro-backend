"""Salida del cálculo y del período persistido."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel

from src.domain.models.periodo_indicador import PeriodoIndicador
from src.domain.services.calculos_estadisticos_sst import ResultadoMetaAnual, SentidoMeta


class ComparacionMeta(BaseModel):
    meta: Decimal
    sentido: SentidoMeta
    cumplida: bool
    desviacion_absoluta: Decimal
    desviacion_porcentual: Decimal | None


class RespuestaIndicadores(BaseModel):
    tasa_frecuencia: Decimal
    tasa_severidad: Decimal
    frecuencia_proyectada: Decimal
    severidad_proyectada: Decimal
    frecuencia: ComparacionMeta
    severidad: ComparacionMeta

    @classmethod
    def desde_calculo(
        cls,
        *,
        tasa_frecuencia: Decimal,
        tasa_severidad: Decimal,
        meta_frecuencia: ResultadoMetaAnual,
        meta_severidad: ResultadoMetaAnual,
    ) -> "RespuestaIndicadores":
        return cls(
            tasa_frecuencia=tasa_frecuencia,
            tasa_severidad=tasa_severidad,
            frecuencia_proyectada=meta_frecuencia.valor_proyectado,
            severidad_proyectada=meta_severidad.valor_proyectado,
            frecuencia=ComparacionMeta(
                meta=meta_frecuencia.meta,
                sentido=meta_frecuencia.sentido,
                cumplida=meta_frecuencia.cumplida,
                desviacion_absoluta=meta_frecuencia.desviacion_absoluta,
                desviacion_porcentual=meta_frecuencia.desviacion_porcentual,
            ),
            severidad=ComparacionMeta(
                meta=meta_severidad.meta,
                sentido=meta_severidad.sentido,
                cumplida=meta_severidad.cumplida,
                desviacion_absoluta=meta_severidad.desviacion_absoluta,
                desviacion_porcentual=meta_severidad.desviacion_porcentual,
            ),
        )


class RespuestaPeriodoIndicador(RespuestaIndicadores):
    id: UUID
    empresa_id: UUID
    anio: int
    mes: int
    numero_accidentes: int
    dias_incapacidad: int
    dias_cargados: int
    horas_trabajadas: Decimal
    periodos_transcurridos: int
    periodos_totales: int
    vigencias_indicadores: dict[str, UUID] | None = None
    fecha_creacion: datetime
    fecha_actualizacion: datetime

    @classmethod
    def desde_periodo(cls, periodo: PeriodoIndicador) -> "RespuestaPeriodoIndicador":
        if periodo.id is None:
            raise ValueError("El período persistido debe tener id")
        base = RespuestaIndicadores.desde_calculo(
            tasa_frecuencia=periodo.tasa_frecuencia,
            tasa_severidad=periodo.tasa_severidad,
            meta_frecuencia=periodo.meta_frecuencia,
            meta_severidad=periodo.meta_severidad,
        )
        return cls(
            **base.model_dump(),
            id=periodo.id,
            empresa_id=periodo.empresa_id,
            anio=periodo.anio,
            mes=periodo.mes,
            numero_accidentes=periodo.numero_accidentes,
            dias_incapacidad=periodo.dias_incapacidad,
            dias_cargados=periodo.dias_cargados,
            horas_trabajadas=periodo.horas_trabajadas,
            periodos_transcurridos=periodo.periodos_transcurridos,
            periodos_totales=periodo.periodos_totales,
            vigencias_indicadores=periodo.vigencias_indicadores,
            fecha_creacion=periodo.fecha_creacion,
            fecha_actualizacion=periodo.fecha_actualizacion,
        )
