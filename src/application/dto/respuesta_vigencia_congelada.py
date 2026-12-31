"""DTO de una vigencia congelada en una evaluación."""

from datetime import date
from uuid import UUID

from pydantic import BaseModel


class RespuestaVigenciaCongelada(BaseModel):
    """Código, identificador y fechas de la vigencia usada al calcular."""

    codigo: str
    vigencia_id: UUID
    vigencia_desde: date
    vigencia_hasta: date | None
