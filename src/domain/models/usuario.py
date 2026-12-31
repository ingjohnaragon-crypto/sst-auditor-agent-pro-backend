"""Entidad de dominio `Usuario` y enum de roles de SST — sin dependencias de framework."""

import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from uuid import UUID

from src.domain.exceptions.base import DomainException
from src.domain.models.perfil import PerfilAsignado

# Validación de formato de correo propia del dominio (intencionalmente simple:
# la validación estricta RFC la hace Pydantic en la capa de aplicación).
PATRON_CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class RolUsuario(StrEnum):
    """Roles heredados de acceso del dominio SST.

    Se conservan como dato de migración. La autorización vigente se basa en
    códigos de permiso, no en el nombre del rol.
    """

    ADMINISTRADOR = "ADMINISTRADOR"
    AUDITOR_SST = "AUDITOR_SST"
    CONSULTA = "CONSULTA"


@dataclass
class Usuario:
    """Usuario del sistema con credenciales cifradas (nunca contraseña en claro)."""

    id: UUID | None
    nombre_completo: str
    correo: str
    hash_contrasena: str
    rol: RolUsuario | None
    activo: bool = True
    fecha_creacion: datetime = field(default_factory=lambda: datetime.now(UTC))
    fecha_actualizacion: datetime = field(default_factory=lambda: datetime.now(UTC))
    perfiles: tuple[PerfilAsignado, ...] = ()
    permisos: frozenset[str] = field(default_factory=frozenset)

    @classmethod
    def crear(
        cls,
        nombre_completo: str,
        correo: str,
        hash_contrasena: str,
        rol: RolUsuario | None = None,
    ) -> "Usuario":
        """Factoría que valida invariantes y normaliza el correo a minúsculas."""
        nombre_limpio = nombre_completo.strip()
        if not nombre_limpio:
            raise DomainException("El nombre completo no puede estar vacío")
        correo_normalizado = correo.strip().lower()
        if not PATRON_CORREO.match(correo_normalizado):
            raise DomainException(f"El correo '{correo_normalizado}' no tiene un formato válido")
        if not hash_contrasena:
            raise DomainException("El hash de la contraseña es obligatorio")
        return cls(
            id=None,
            nombre_completo=nombre_limpio,
            correo=correo_normalizado,
            hash_contrasena=hash_contrasena,
            rol=rol,
        )

    def asignar_acceso(
        self,
        perfiles: tuple[PerfilAsignado, ...] | list[PerfilAsignado],
        permisos: tuple[str, ...] | list[str] | frozenset[str] | set[str],
    ) -> None:
        """Carga perfiles y la unión de permisos, sin duplicar códigos."""
        self.perfiles = tuple(perfiles)
        self.permisos = frozenset(permisos)

    def tiene_permiso(self, codigo: str) -> bool:
        """Indica si el acceso efectivo incluye el código dado."""
        return codigo in self.permisos

    def actualizar_datos(
        self,
        nombre_completo: str | None = None,
        correo: str | None = None,
    ) -> None:
        """Actualiza nombre y correo conservando las invariantes de alta."""
        if nombre_completo is not None:
            nombre_limpio = nombre_completo.strip()
            if not nombre_limpio:
                raise DomainException("El nombre completo no puede estar vacío")
            self.nombre_completo = nombre_limpio
        if correo is not None:
            correo_normalizado = correo.strip().lower()
            if not PATRON_CORREO.match(correo_normalizado):
                raise DomainException(
                    f"El correo '{correo_normalizado}' no tiene un formato válido"
                )
            self.correo = correo_normalizado

    def definir_activo(self, activo: bool) -> None:
        """Activa o desactiva al usuario. Los usuarios no se borran."""
        self.activo = activo

    def cambiar_hash(self, hash_contrasena: str) -> None:
        """Sustituye el hash almacenado. Nunca recibe la contraseña en claro."""
        if not hash_contrasena:
            raise DomainException("El hash de la contraseña es obligatorio")
        self.hash_contrasena = hash_contrasena
