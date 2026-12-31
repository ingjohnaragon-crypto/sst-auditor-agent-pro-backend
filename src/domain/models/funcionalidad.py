"""Entidad de dominio `Funcionalidad` — módulo con código estable."""

import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import UUID

from src.domain.exceptions.accesos import DatosAccesoInvalidosError

PATRON_CODIGO_FUNCIONALIDAD = re.compile(r"^[a-z][a-z0-9_]*$")


@dataclass
class Funcionalidad:
    """Módulo del sistema al que se asocian permisos por acción."""

    id: UUID | None
    codigo: str
    nombre: str
    orden: int
    fecha_creacion: datetime = field(default_factory=lambda: datetime.now(UTC))
    fecha_actualizacion: datetime = field(default_factory=lambda: datetime.now(UTC))

    @classmethod
    def crear(cls, codigo: str, nombre: str, orden: int) -> "Funcionalidad":
        """Factoría que normaliza el código y valida invariantes."""
        codigo_limpio = codigo.strip().lower()
        if not PATRON_CODIGO_FUNCIONALIDAD.match(codigo_limpio):
            raise DatosAccesoInvalidosError(
                "El código de la funcionalidad debe estar en minúsculas y snake_case"
            )
        nombre_limpio = nombre.strip()
        if not nombre_limpio:
            raise DatosAccesoInvalidosError("El nombre de la funcionalidad no puede estar vacío")
        if orden < 0:
            raise DatosAccesoInvalidosError("El orden de la funcionalidad no puede ser negativo")
        return cls(id=None, codigo=codigo_limpio, nombre=nombre_limpio, orden=orden)
