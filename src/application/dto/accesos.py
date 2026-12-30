"""DTOs de administración de usuarios, perfiles y catálogo de permisos."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr, field_validator

from src.application.dto.solicitud_login import LONGITUD_MINIMA_CONTRASENA

MAXIMO_BYTES_CONTRASENA = 72


def _validar_contrasena(valor: SecretStr) -> SecretStr:
    secreto = valor.get_secret_value()
    if len(secreto) < LONGITUD_MINIMA_CONTRASENA:
        raise ValueError("La contraseña debe tener al menos 8 caracteres")
    if len(secreto.encode("utf-8")) > MAXIMO_BYTES_CONTRASENA:
        raise ValueError("La contraseña no puede superar 72 bytes")
    return valor


class RespuestaPerfilAsignado(BaseModel):
    """Perfil resumido dentro de un usuario."""

    id: UUID
    codigo: str
    nombre: str


class RespuestaUsuarioAcceso(BaseModel):
    """Usuario administrable, sin contraseña ni hash."""

    id: UUID
    nombre_completo: str
    correo: str
    activo: bool
    perfiles: list[RespuestaPerfilAsignado]
    fecha_creacion: datetime


class RespuestaPerfilAcceso(BaseModel):
    """Perfil administrable con sus permisos y el total de usuarios."""

    id: UUID
    codigo: str
    nombre: str
    descripcion: str | None
    es_sistema: bool
    permisos: list[str]
    total_usuarios: int


class RespuestaPermisoCatalogo(BaseModel):
    """Permiso del catálogo para la matriz de administración."""

    codigo: str
    accion: str
    reservado: bool


class RespuestaFuncionalidadAcceso(BaseModel):
    """Funcionalidad con sus permisos."""

    codigo: str
    nombre: str
    permisos: list[RespuestaPermisoCatalogo]


class SolicitudCrearUsuarioAcceso(BaseModel):
    """Alta de usuario con contraseña inicial y al menos un perfil."""

    model_config = ConfigDict(extra="forbid")

    nombre_completo: str = Field(min_length=1)
    correo: EmailStr
    contrasena: SecretStr
    perfil_ids: list[UUID] = Field(min_length=1)

    @field_validator("correo", mode="after")
    @classmethod
    def normalizar_correo(cls, valor: str) -> str:
        return valor.lower()

    @field_validator("contrasena", mode="after")
    @classmethod
    def validar_contrasena(cls, valor: SecretStr) -> SecretStr:
        return _validar_contrasena(valor)


class SolicitudActualizarUsuarioAcceso(BaseModel):
    """Edición parcial de usuario; la contraseña es opcional."""

    model_config = ConfigDict(extra="forbid")

    nombre_completo: str | None = Field(default=None, min_length=1)
    correo: EmailStr | None = None
    activo: bool | None = None
    contrasena: SecretStr | None = None

    @field_validator("correo", mode="after")
    @classmethod
    def normalizar_correo(cls, valor: str | None) -> str | None:
        return valor.lower() if valor is not None else None

    @field_validator("contrasena", mode="after")
    @classmethod
    def validar_contrasena(cls, valor: SecretStr | None) -> SecretStr | None:
        return _validar_contrasena(valor) if valor is not None else None


class SolicitudReemplazarPerfilesUsuario(BaseModel):
    """Reemplazo completo de los perfiles de un usuario."""

    model_config = ConfigDict(extra="forbid")

    perfil_ids: list[UUID]


class SolicitudCrearPerfilAcceso(BaseModel):
    """Alta de perfil. El código se deriva del nombre."""

    model_config = ConfigDict(extra="forbid")

    nombre: str = Field(min_length=1)
    descripcion: str | None = None
    permisos: list[str] = Field(default_factory=list)


class SolicitudActualizarPerfilAcceso(BaseModel):
    """Renombra un perfil sin cambiar su código."""

    model_config = ConfigDict(extra="forbid")

    nombre: str | None = Field(default=None, min_length=1)
    descripcion: str | None = None


class SolicitudReemplazarPermisosPerfil(BaseModel):
    """Reemplazo completo de los permisos de un perfil."""

    model_config = ConfigDict(extra="forbid")

    permisos: list[str]
