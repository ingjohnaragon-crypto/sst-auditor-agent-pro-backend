"""DTO de salida con el perfil del usuario autenticado — sin credenciales."""

from uuid import UUID

from pydantic import BaseModel, Field


class RespuestaPerfilSesion(BaseModel):
    """Perfil asignado, visible en la sesión."""

    id: UUID
    codigo: str
    nombre: str


class RespuestaUsuario(BaseModel):
    """Perfil público del usuario; nunca incluye `hash_contrasena`."""

    id: UUID
    nombre_completo: str
    correo: str
    rol: str | None
    perfiles: list[RespuestaPerfilSesion] = Field(default_factory=list)
    permisos: list[str] = Field(default_factory=list)
