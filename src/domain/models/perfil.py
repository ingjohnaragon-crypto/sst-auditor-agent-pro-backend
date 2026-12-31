"""Entidad de dominio `Perfil` — conjunto nombrado de permisos."""

import re
import unicodedata
from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import UUID

from src.domain.exceptions.accesos import (
    DatosAccesoInvalidosError,
    PerfilDeSistemaError,
    PermisoDesconocidoError,
    PermisoReservadoError,
    PermisoVerRequeridoError,
)
from src.domain.models.permiso import AccionPermiso, Permiso

CODIGO_PERFIL_SUPERADMIN = "SUPERADMIN"
PATRON_CODIGO_PERFIL = re.compile(r"^[A-Z][A-Z0-9_]*$")


def derivar_codigo_perfil(nombre: str) -> str:
    """Deriva un código estable a partir del nombre visible del perfil."""
    descompuesto = unicodedata.normalize("NFKD", nombre.strip())
    sin_tildes = "".join(
        caracter for caracter in descompuesto if not unicodedata.combining(caracter)
    )
    codigo = re.sub(r"[^A-Za-z0-9]+", "_", sin_tildes).strip("_").upper()
    if not PATRON_CODIGO_PERFIL.match(codigo):
        raise DatosAccesoInvalidosError("El nombre del perfil no permite derivar un código válido")
    return codigo


@dataclass(frozen=True)
class PerfilAsignado:
    """Vista de solo lectura de un perfil asignado a un usuario."""

    id: UUID
    codigo: str
    nombre: str


@dataclass
class Perfil:
    """Conjunto de permisos con nombre. El código no cambia al renombrar."""

    id: UUID | None
    codigo: str
    nombre: str
    descripcion: str | None = None
    es_sistema: bool = False
    permisos: list[Permiso] = field(default_factory=list)
    fecha_creacion: datetime = field(default_factory=lambda: datetime.now(UTC))
    fecha_actualizacion: datetime = field(default_factory=lambda: datetime.now(UTC))

    @classmethod
    def crear(
        cls,
        codigo: str,
        nombre: str,
        descripcion: str | None = None,
        *,
        es_sistema: bool = False,
    ) -> "Perfil":
        """Factoría que valida código y nombre."""
        codigo_limpio = codigo.strip()
        if not codigo_limpio:
            raise DatosAccesoInvalidosError("El código del perfil no puede estar vacío")
        nombre_limpio = nombre.strip()
        if not nombre_limpio:
            raise DatosAccesoInvalidosError("El nombre del perfil no puede estar vacío")
        descripcion_limpia = descripcion.strip() if descripcion else None
        return cls(
            id=None,
            codigo=codigo_limpio,
            nombre=nombre_limpio,
            descripcion=descripcion_limpia or None,
            es_sistema=es_sistema,
        )

    def renombrar(self, nombre: str, descripcion: str | None = None) -> None:
        """Cambia nombre y descripción. El código permanece inmutable."""
        self._exigir_editable()
        nombre_limpio = nombre.strip()
        if not nombre_limpio:
            raise DatosAccesoInvalidosError("El nombre del perfil no puede estar vacío")
        self.nombre = nombre_limpio
        if descripcion is not None:
            descripcion_limpia = descripcion.strip()
            self.descripcion = descripcion_limpia or None

    def reemplazar_permisos(self, permisos: list[Permiso], catalogo: list[Permiso]) -> None:
        """Sustituye el conjunto de permisos aplicando las reglas de negocio."""
        self._exigir_editable()
        por_codigo = {permiso.codigo: permiso for permiso in catalogo}
        seleccion: list[Permiso] = []
        vistos: set[str] = set()
        for permiso in permisos:
            if permiso.codigo in vistos:
                continue
            catalogado = por_codigo.get(permiso.codigo)
            if catalogado is None:
                raise PermisoDesconocidoError(f"El permiso '{permiso.codigo}' no existe")
            if catalogado.reservado and not self.es_sistema:
                raise PermisoReservadoError()
            seleccion.append(catalogado)
            vistos.add(catalogado.codigo)

        funcionalidades_con_ver = {
            permiso.funcionalidad_codigo
            for permiso in catalogo
            if permiso.accion == AccionPermiso.VER.value
        }
        acciones_por_funcionalidad: dict[str, set[str]] = {}
        for permiso in seleccion:
            acciones_por_funcionalidad.setdefault(permiso.funcionalidad_codigo, set()).add(
                permiso.accion
            )
        for funcionalidad, acciones in acciones_por_funcionalidad.items():
            if funcionalidad in funcionalidades_con_ver and AccionPermiso.VER.value not in acciones:
                raise PermisoVerRequeridoError()
        self.permisos = seleccion

    def exigir_eliminable(self) -> None:
        """Impide borrar un perfil de sistema."""
        if self.es_sistema:
            raise PerfilDeSistemaError()

    def codigos_permiso(self) -> tuple[str, ...]:
        """Códigos de permiso ordenados alfabéticamente."""
        return tuple(sorted(permiso.codigo for permiso in self.permisos))

    def a_asignado(self) -> PerfilAsignado:
        """Proyección de solo lectura para la sesión del usuario."""
        if self.id is None:
            raise DatosAccesoInvalidosError("El perfil aún no está persistido")
        return PerfilAsignado(id=self.id, codigo=self.codigo, nombre=self.nombre)

    def _exigir_editable(self) -> None:
        if self.es_sistema:
            raise PerfilDeSistemaError()
