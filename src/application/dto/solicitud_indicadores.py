"""Entrada del cálculo y del guardado de indicadores SST."""

from decimal import Decimal

from pydantic import BaseModel, Field

from src.domain.services.calculos_estadisticos_sst import SentidoMeta


class SolicitudCalcularIndicadores(BaseModel):
    """Datos de un período. Las tasas las calcula el servidor."""

    numero_accidentes: int = Field(ge=0)
    dias_incapacidad: int = Field(ge=0)
    dias_cargados: int = Field(ge=0)
    horas_trabajadas: Decimal = Field(gt=0)
    periodos_transcurridos: int = Field(gt=0)
    periodos_totales: int = Field(default=12, gt=0)
    meta_frecuencia: Decimal = Field(ge=0)
    sentido_frecuencia: SentidoMeta
    meta_severidad: Decimal = Field(ge=0)
    sentido_severidad: SentidoMeta


class SolicitudGuardarPeriodoIndicador(SolicitudCalcularIndicadores):
    """El guardado identifica el mes. No acepta tasas calculadas."""

    anio: int = Field(ge=1900)
    mes: int = Field(ge=1, le=12)
