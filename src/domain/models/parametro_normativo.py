"""Entidad de dominio `ParametroNormativo` — código estable con norma de origen."""

import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import UUID

from src.domain.exceptions.parametricas import DatosParametroInvalidosError

PATRON_CODIGO_PARAMETRO = re.compile(r"^[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*$")
NORMAS_ORIGEN: frozenset[str] = frozenset({"GTC45", "RES312", "INDICADORES"})


@dataclass
class ParametroNormativo:
    """Parámetro de medición versionado por vigencias."""

    id: UUID | None
    codigo: str
    norma_origen: str
    nombre: str
    fecha_creacion: datetime = field(default_factory=lambda: datetime.now(UTC))
    fecha_actualizacion: datetime = field(default_factory=lambda: datetime.now(UTC))

    @classmethod
    def crear(cls, codigo: str, norma_origen: str, nombre: str) -> "ParametroNormativo":
        """Factoría que normaliza código y norma, y valida invariantes."""
        codigo_limpio = codigo.strip().lower()
        if not PATRON_CODIGO_PARAMETRO.match(codigo_limpio):
            raise DatosParametroInvalidosError(
                "El código del parámetro debe tener la forma norma.clave en minúsculas"
            )
        norma_limpia = norma_origen.strip().upper()
        if norma_limpia not in NORMAS_ORIGEN:
            raise DatosParametroInvalidosError(
                f"La norma de origen debe ser una de {', '.join(sorted(NORMAS_ORIGEN))}"
            )
        nombre_limpio = nombre.strip()
        if not nombre_limpio:
            raise DatosParametroInvalidosError("El nombre del parámetro no puede estar vacío")
        return cls(
            id=None,
            codigo=codigo_limpio,
            norma_origen=norma_limpia,
            nombre=nombre_limpio,
        )
