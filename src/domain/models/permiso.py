"""Entidad de dominio `Permiso` y acciones del catálogo de accesos."""

import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from uuid import UUID

from src.domain.exceptions.accesos import DatosAccesoInvalidosError

PATRON_CODIGO_PERMISO = re.compile(r"^[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*$")
CODIGO_ACCESOS_ADMINISTRAR = "accesos.administrar"


class AccionPermiso(StrEnum):
    """Acciones posibles sobre una funcionalidad."""

    VER = "ver"
    CREAR = "crear"
    EDITAR = "editar"
    ELIMINAR = "eliminar"
    FINALIZAR = "finalizar"
    DESCARGAR = "descargar"
    PUBLICAR = "publicar"
    ADMINISTRAR = "administrar"


def construir_codigo_permiso(funcionalidad: str, accion: str) -> str:
    """Arma el código `<funcionalidad>.<accion>` en minúsculas."""
    return f"{funcionalidad.strip().lower()}.{accion.strip().lower()}"


@dataclass
class Permiso:
    """Acción sobre una funcionalidad, identificada por un código estable."""

    id: UUID | None
    funcionalidad_id: UUID
    funcionalidad_codigo: str
    accion: str
    codigo: str
    reservado: bool = False
    fecha_creacion: datetime = field(default_factory=lambda: datetime.now(UTC))
    fecha_actualizacion: datetime = field(default_factory=lambda: datetime.now(UTC))

    @classmethod
    def crear(
        cls,
        funcionalidad_id: UUID,
        funcionalidad_codigo: str,
        accion: str,
        *,
        reservado: bool = False,
    ) -> "Permiso":
        """Factoría que deriva el código y valida la acción."""
        codigo_funcionalidad = funcionalidad_codigo.strip().lower()
        accion_limpia = accion.strip().lower()
        if accion_limpia not in {item.value for item in AccionPermiso}:
            raise DatosAccesoInvalidosError(f"La acción '{accion}' no es válida")
        codigo = construir_codigo_permiso(codigo_funcionalidad, accion_limpia)
        if not PATRON_CODIGO_PERMISO.match(codigo):
            raise DatosAccesoInvalidosError("El código del permiso no es válido")
        if reservado and codigo != CODIGO_ACCESOS_ADMINISTRAR:
            raise DatosAccesoInvalidosError(
                "Solo accesos.administrar puede marcarse como reservado"
            )
        return cls(
            id=None,
            funcionalidad_id=funcionalidad_id,
            funcionalidad_codigo=codigo_funcionalidad,
            accion=accion_limpia,
            codigo=codigo,
            reservado=reservado or codigo == CODIGO_ACCESOS_ADMINISTRAR,
        )
