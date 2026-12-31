"""Dependencias FastAPI de administración de usuarios y perfiles."""

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.services.servicio_gestion_usuarios import ServicioGestionUsuarios
from src.application.services.servicio_perfiles import ServicioPerfiles
from src.domain.repositories.repositorio_perfil import RepositorioPerfil
from src.domain.repositories.repositorio_permiso import RepositorioPermiso
from src.domain.repositories.repositorio_usuario import RepositorioUsuario
from src.domain.repositories.servicio_hash_contrasena import ServicioHashContrasena
from src.infrastructure.database.sesion import obtener_sesion
from src.infrastructure.repositories.repositorio_perfil_sqlalchemy import (
    RepositorioPerfilSQLAlchemy,
)
from src.infrastructure.repositories.repositorio_permiso_sqlalchemy import (
    RepositorioPermisoSQLAlchemy,
)
from src.infrastructure.security.hash_bcrypt import HashBcrypt
from src.presentation.dependencies.autenticacion import obtener_repositorio_usuario


def obtener_repositorio_perfil(
    sesion: AsyncSession = Depends(obtener_sesion),
) -> RepositorioPerfil:
    """Ensambla el repositorio de perfiles."""
    return RepositorioPerfilSQLAlchemy(sesion)


def obtener_repositorio_permiso(
    sesion: AsyncSession = Depends(obtener_sesion),
) -> RepositorioPermiso:
    """Ensambla el repositorio del catálogo de permisos."""
    return RepositorioPermisoSQLAlchemy(sesion)


def obtener_servicio_hash_accesos() -> ServicioHashContrasena:
    """Reutiliza el hasher bcrypt de autenticación."""
    return HashBcrypt()


def obtener_servicio_gestion_usuarios(
    repositorio_usuario: RepositorioUsuario = Depends(obtener_repositorio_usuario),
    repositorio_perfil: RepositorioPerfil = Depends(obtener_repositorio_perfil),
    servicio_hash: ServicioHashContrasena = Depends(obtener_servicio_hash_accesos),
) -> ServicioGestionUsuarios:
    """Ensambla el servicio de gestión de usuarios."""
    return ServicioGestionUsuarios(
        repositorio_usuario=repositorio_usuario,
        repositorio_perfil=repositorio_perfil,
        servicio_hash=servicio_hash,
    )


def obtener_servicio_perfiles(
    repositorio_perfil: RepositorioPerfil = Depends(obtener_repositorio_perfil),
    repositorio_permiso: RepositorioPermiso = Depends(obtener_repositorio_permiso),
) -> ServicioPerfiles:
    """Ensambla el servicio de perfiles."""
    return ServicioPerfiles(
        repositorio_perfil=repositorio_perfil,
        repositorio_permiso=repositorio_permiso,
    )
