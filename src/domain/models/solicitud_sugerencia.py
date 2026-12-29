"""Registro de auditoría de una solicitud de sugerencia (sin prompt ni clave)."""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from uuid import UUID


class TipoSolicitudSugerencia(StrEnum):
    VALORACION = "VALORACION"
    CONTROLES = "CONTROLES"


@dataclass
class SolicitudSugerencia:
    """Quién pidió la sugerencia y sobre qué peligro o evaluación."""

    id: UUID | None
    usuario_id: UUID
    empresa_id: UUID
    tipo: TipoSolicitudSugerencia
    peligro_id: UUID | None = None
    evaluacion_id: UUID | None = None
    fecha_creacion: datetime = field(default_factory=lambda: datetime.now(UTC))

    @classmethod
    def crear(
        cls,
        *,
        usuario_id: UUID,
        empresa_id: UUID,
        tipo: TipoSolicitudSugerencia,
        peligro_id: UUID | None = None,
        evaluacion_id: UUID | None = None,
    ) -> "SolicitudSugerencia":
        return cls(
            id=None,
            usuario_id=usuario_id,
            empresa_id=empresa_id,
            tipo=tipo,
            peligro_id=peligro_id,
            evaluacion_id=evaluacion_id,
        )
