"""DTOs de consulta y publicación de parámetros normativos."""

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, Field


class SolicitudPublicarVigencia(BaseModel):
    """Cuerpo para publicar una vigencia nueva."""

    vigencia_desde: date
    valor: object = Field(...)


class RespuestaVigenciaParametro(BaseModel):
    """Una vigencia de un parámetro normativo."""

    id: UUID
    parametro_id: UUID
    codigo: str
    vigencia_desde: date
    vigencia_hasta: date | None
    valor: object
    publicada_por: UUID | None
    publicada_en: datetime
    usada: bool


class RespuestaParametroNormativo(BaseModel):
    """Parámetro con su vigencia activa, si existe."""

    id: UUID
    codigo: str
    norma_origen: str
    nombre: str
    vigencia_activa: RespuestaVigenciaParametro | None


class RespuestaVigenciaActiva(BaseModel):
    """Vigencia activa para motores y pantallas de cálculo."""

    codigo: str
    norma_origen: str
    vigencia_id: UUID
    vigencia_desde: date
    vigencia_hasta: date | None
    valor: object


class RespuestaImpactoVigencia(BaseModel):
    """Conteos que conservarían la vigencia abierta actual."""

    codigo: str
    vigencia_id: UUID | None
    autoevaluaciones: int
    evaluaciones_riesgo: int
    periodos_indicador: int
