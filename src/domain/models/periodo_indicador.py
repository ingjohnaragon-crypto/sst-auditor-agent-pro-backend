"""Período de indicadores de accidentalidad persistido por empresa."""

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from src.domain.exceptions.estadisticas_sst import ValorEstadisticoInvalidoError
from src.domain.services.calculos_estadisticos_sst import ResultadoMetaAnual


@dataclass
class PeriodoIndicador:
    """Entradas y resultados ya calculados de un mes. No recalcula tasas."""

    id: UUID | None
    empresa_id: UUID
    anio: int
    mes: int
    numero_accidentes: int
    dias_incapacidad: int
    dias_cargados: int
    horas_trabajadas: Decimal
    periodos_transcurridos: int
    periodos_totales: int
    tasa_frecuencia: Decimal
    tasa_severidad: Decimal
    frecuencia_proyectada: Decimal
    severidad_proyectada: Decimal
    meta_frecuencia: ResultadoMetaAnual
    meta_severidad: ResultadoMetaAnual
    fecha_creacion: datetime
    fecha_actualizacion: datetime
    vigencias_indicadores: dict[str, UUID] | None = None

    @classmethod
    def crear(
        cls,
        *,
        empresa_id: UUID,
        anio: int,
        mes: int,
        numero_accidentes: int,
        dias_incapacidad: int,
        dias_cargados: int,
        horas_trabajadas: Decimal,
        periodos_transcurridos: int,
        periodos_totales: int,
        tasa_frecuencia: Decimal,
        tasa_severidad: Decimal,
        frecuencia_proyectada: Decimal,
        severidad_proyectada: Decimal,
        meta_frecuencia: ResultadoMetaAnual,
        meta_severidad: ResultadoMetaAnual,
        vigencias_indicadores: dict[str, UUID] | None = None,
    ) -> "PeriodoIndicador":
        if mes < 1 or mes > 12:
            raise ValorEstadisticoInvalidoError("El campo mes debe estar entre 1 y 12")
        if anio < 1900:
            raise ValorEstadisticoInvalidoError("El campo anio no es válido")
        ahora = datetime.now(UTC)
        return cls(
            id=None,
            empresa_id=empresa_id,
            anio=anio,
            mes=mes,
            numero_accidentes=numero_accidentes,
            dias_incapacidad=dias_incapacidad,
            dias_cargados=dias_cargados,
            horas_trabajadas=horas_trabajadas,
            periodos_transcurridos=periodos_transcurridos,
            periodos_totales=periodos_totales,
            tasa_frecuencia=tasa_frecuencia,
            tasa_severidad=tasa_severidad,
            frecuencia_proyectada=frecuencia_proyectada,
            severidad_proyectada=severidad_proyectada,
            meta_frecuencia=meta_frecuencia,
            meta_severidad=meta_severidad,
            fecha_creacion=ahora,
            fecha_actualizacion=ahora,
            vigencias_indicadores=dict(vigencias_indicadores) if vigencias_indicadores else None,
        )
