"""Conversación de consulta normativa persistida por usuario y empresa."""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import UUID

from src.domain.exceptions.asistencia_riesgo import PreguntaConsultaInvalidaError

AVISO_CONSULTA_NORMATIVA = (
    "Esta respuesta es un apoyo de consulta y no reemplaza la calificación "
    "ni la valoración del riesgo."
)


@dataclass
class ConsultaNormativa:
    """Pregunta y respuesta asociadas a un usuario y una empresa."""

    id: UUID | None
    usuario_id: UUID
    empresa_id: UUID
    pregunta: str
    respuesta: str
    fecha_creacion: datetime = field(default_factory=lambda: datetime.now(UTC))

    @classmethod
    def crear(
        cls,
        *,
        usuario_id: UUID,
        empresa_id: UUID,
        pregunta: str,
        respuesta: str,
    ) -> "ConsultaNormativa":
        pregunta_limpia = pregunta.strip()
        if not pregunta_limpia:
            raise PreguntaConsultaInvalidaError()
        respuesta_limpia = respuesta.strip()
        if not respuesta_limpia:
            raise PreguntaConsultaInvalidaError("La respuesta de consulta no puede estar vacía")
        return cls(
            id=None,
            usuario_id=usuario_id,
            empresa_id=empresa_id,
            pregunta=pregunta_limpia,
            respuesta=respuesta_limpia,
        )
